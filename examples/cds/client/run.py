"""Check the whole CDS Hooks example end to end, against a running FHIR server.

    python3 run.py [--fhir http://localhost:8080/fhir]

It loads the example data, starts the CDS service (node ../service/server.mjs) on port 3300,
publishes this client's key, and then works through discovery, both hooks, prefetch and
fetching, suggestions, system actions, feedback, the PlanDefinition service and the security
checks. It prints one line per check and exits non-zero if any fails.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests

from cds_client import CdsClient, Chart, ClientKey, Refused, serve_jwks
from seed import seed

HERE = Path(__file__).resolve().parent
SERVICE_DIR = HERE.parent / "service"
CDS = "http://localhost:3300"
CLIENT_PORT, PROXY_PORT, OTHER_CLIENT_PORT = 8093, 8094, 8095
USER = "Practitioner/cds-dr-lee"

passed = failed = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global passed, failed
    if ok:
        passed += 1
        print(f"  ok    {name}")
    else:
        failed += 1
        print(f"  FAIL  {name} {detail}")


def fhir_proxy(fhir: str) -> tuple[ThreadingHTTPServer, list]:
    """A pass-through to the FHIR server that notes the Authorization header of each request."""
    seen: list = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("Authorization"))
            upstream = requests.get(fhir.rsplit("/fhir", 1)[0] + self.path, headers={"Accept": "application/fhir+json", "Cache-Control": "no-cache"}, timeout=30)
            body = upstream.content.replace(fhir.encode(), f"http://localhost:{PROXY_PORT}/fhir".encode())
            self.send_response(upstream.status_code)
            self.send_header("Content-Type", "application/fhir+json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("0.0.0.0", PROXY_PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, seen


def start_service(fhir: str, workdir: Path) -> subprocess.Popen:
    trusted = workdir / "trusted-clients.json"
    trusted.write_text(json.dumps([{
        "iss": f"http://localhost:{CLIENT_PORT}",
        "jku": f"http://localhost:{CLIENT_PORT}/.well-known/jwks.json",
        "fhirServers": [fhir, f"http://localhost:{PROXY_PORT}/fhir"],
    }, {
        # A second trusted client, with no list of FHIR servers: the service must refuse to read for it.
        "iss": f"http://localhost:{OTHER_CLIENT_PORT}",
        "jku": f"http://localhost:{OTHER_CLIENT_PORT}/.well-known/jwks.json",
    }]))
    env = {**os.environ, "PORT": "3300", "PLANDEFINITION": "on", "KNOWLEDGE_SERVER": fhir,
           "TRUSTED_CLIENTS": str(trusted), "FEEDBACK_LOG": str(workdir / "feedback.jsonl")}
    try:
        requests.get(f"{CDS}/cds-services", timeout=2)
        sys.exit("Something is already listening on port 3300. Stop it, then run this again.")
    except requests.ConnectionError:
        pass
    process = subprocess.Popen(["node", "server.mjs"], cwd=SERVICE_DIR, env=env,
                               stdout=open(workdir / "service.log", "w"), stderr=subprocess.STDOUT)
    for _ in range(120):
        try:
            requests.get(f"{CDS}/cds-services", timeout=2)
            return process
        except requests.ConnectionError:
            if process.poll() is not None:
                sys.exit("The service stopped:\n" + (workdir / "service.log").read_text())
            time.sleep(0.5)
    sys.exit("The service did not start")


def cards_of(results, service_id):
    return next((r.get("cards", []) for s, r in results if s["id"] == service_id), None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fhir", default="http://localhost:8080/fhir")
    fhir = parser.parse_args().fhir.rstrip("/")

    print("Loading the example data")
    seed(fhir)
    workdir = Path(tempfile.mkdtemp(prefix="cds-run-"))
    key = ClientKey.load_or_create(workdir / "client-key.pem")
    serve_jwks(key, CLIENT_PORT)
    proxy, proxy_seen = fhir_proxy(fhir)
    service = start_service(fhir, workdir)
    client = CdsClient(CDS, fhir_server=fhir, key=key, iss=f"http://localhost:{CLIENT_PORT}")
    try:
        run_checks(client, fhir, workdir, proxy_seen)
    finally:
        service.terminate()
        proxy.shutdown()
    print(f"\n{passed} passed, {failed} failed")
    if failed:
        print("\nService log:\n" + (workdir / "service.log").read_text()[-3000:])
        sys.exit(1)


def run_checks(client: CdsClient, fhir: str, workdir: Path, proxy_seen: list) -> None:
    print("\nDiscovery")
    services = {s["id"]: s for s in client.discover()}
    check("three services are listed", set(services) == {"bp-follow-up", "nsaid-kidney", "bp-follow-up-plandefinition"})
    check("each has hook, id, description and prefetch", all({"hook", "id", "description", "prefetch"} <= set(s) for s in services.values()))
    check("hooks are as expected", services["bp-follow-up"]["hook"] == "patient-view" and services["nsaid-kidney"]["hook"] == "order-sign")

    def view(pid, **options):
        return client.fire("patient-view", Chart(client, pid, USER).context("patient-view"), **options)

    print("\npatient-view")
    asha = view("cds-asha")
    cards = cards_of(asha, "bp-follow-up")
    check("Asha gets one warning card", len(cards) == 1 and cards[0]["indicator"] == "warning")
    card = cards[0]
    check("the summary is under 140 characters", len(card["summary"]) < 140)
    check("two suggestions, at most one to pick, the first recommended",
          len(card["suggestions"]) == 2 and card["selectionBehavior"] == "at-most-one" and card["suggestions"][0].get("isRecommended") is True)
    check("an absolute and a smart link", [l["type"] for l in card["links"]] == ["absolute", "smart"])
    check("three override reasons", len(card["overrideReasons"]) == 3)
    check("both patient-view services saw the same hookInstance", len({i for _, i in client.sent[-2:]}) == 1, str(client.sent[-2:]))
    check("Ben (treated) gets no card", cards_of(view("cds-ben"), "bp-follow-up") == [])
    fay = view("cds-fay")
    check("Fay (treated, her medicine by reference) gets no card from either service",
          cards_of(fay, "bp-follow-up") == [] and cards_of(fay, "bp-follow-up-plandefinition") == [])
    asha_chart = Chart(client, "cds-asha", USER)
    done = asha_chart.accept(card["suggestions"][0])
    check("accepting the review drafts a ServiceRequest, held for signing",
          len(done) == 1 and done[0].startswith("drafted ServiceRequest/") and len(asha_chart.drafts) == 1, str(done))
    check("signing it fires order-sign with no card, and saves an active order",
          client.fire("order-sign", asha_chart.context("order-sign"))[0][1]["cards"] == [] and asha_chart.sign() == ["ServiceRequest"])
    reviews = requests.get(f"{fhir}/ServiceRequest", params={"subject": "Patient/cds-asha"}, headers={"Cache-Control": "no-cache"}).json()
    check("the review order is on the FHIR server, active", [e["resource"]["status"] for e in reviews.get("entry", [])] == ["active"])
    check("Eli (one raised reading) gets no card", cards_of(view("cds-eli"), "bp-follow-up") == [])

    print("\nPrefetch and fetching")
    bp_service = services["bp-follow-up"]
    context = Chart(client, "cds-asha", USER).context("patient-view")
    check("with no prefetch, the service fetches and gives the same card",
          [c["summary"] for c in client.call(bp_service, context, prefetch=False)["cards"]] == [card["summary"]])
    partial = client.request_body(bp_service, context)
    partial["prefetch"] = {"patient": partial["prefetch"]["patient"]}
    r = client.post("/cds-services/bp-follow-up", partial)
    check("with part of the prefetch, the service fetches the rest", r.status_code == 200 and len(r.json()["cards"]) == 1)
    r = client.post("/cds-services/bp-follow-up", client.request_body(bp_service, context, prefetch=False, send_fhir_server=False))
    check("with no prefetch and no FHIR server, the service answers 412", r.status_code == 412)
    via_proxy = CdsClient(CDS, fhir_server=f"http://localhost:{PROXY_PORT}/fhir", key=client.key, iss=client.iss,
                          fhir_authorization={"access_token": "example-token", "token_type": "Bearer", "expires_in": 300,
                                              "scope": "patient/Patient.read patient/Observation.read patient/MedicationRequest.read",
                                              "subject": "cds-service", "patient": "cds-asha"})
    proxy_seen.clear()
    via_proxy.call(bp_service, context, prefetch=False)
    check("the service sends the client's token to the FHIR server", proxy_seen and all(a == "Bearer example-token" for a in proxy_seen),
          str(proxy_seen))

    print("\norder-sign")
    chen = Chart(client, "cds-chen", USER)
    naproxen = chen.draft({"resourceType": "MedicationRequest", "intent": "order", "subject": {"reference": "Patient/cds-chen"},
                           "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                                                                     "code": "198014", "display": "naproxen 500 MG Oral Tablet"}]}})
    results = client.fire("order-sign", chen.context("order-sign"))
    response = results[0][1]
    critical = response["cards"][0]
    check("Chen (eGFR 24) gets a critical card", critical["indicator"] == "critical")
    check("one system action, recording a DetectedIssue",
          [a["resource"]["resourceType"] for a in response.get("systemActions", [])] == ["DetectedIssue"])
    replace = critical["suggestions"][0]
    check("the recommended suggestion removes the draft and drafts paracetamol",
          [a["type"] for a in replace["actions"]] == ["delete", "create"] and replace["actions"][0]["resourceId"] == f"MedicationRequest/{naproxen['id']}")
    done = chen.accept(replace)
    check("accepting it changes the drafts", list(chen.drafts.values())[0]["medicationCodeableConcept"]["coding"][0]["code"] == "198440", str(done))
    check("signing again gives no card", client.fire("order-sign", chen.context("order-sign"))[0][1]["cards"] == [])
    chen.sign()
    meds = requests.get(f"{fhir}/MedicationRequest", params={"subject": "Patient/cds-chen"}, headers={"Cache-Control": "no-cache"}).json()
    check("the signed order is on the FHIR server", [e["resource"]["medicationCodeableConcept"]["coding"][0]["code"] for e in meds.get("entry", [])] == ["198440"])
    r = client.feedback(results[0][0], critical, accepted=[replace])
    check("feedback for the accepted suggestion is taken", r.status_code == 200)

    dara = Chart(client, "cds-dara", USER)
    dara.draft(dict(naproxen, id=None, subject={"reference": "Patient/cds-dara"}))
    dara_results = client.fire("order-sign", dara.context("order-sign"))
    warning = dara_results[0][1]["cards"][0]
    check("Dara (eGFR 45) gets a warning, with no system action",
          warning["indicator"] == "warning" and "systemActions" not in dara_results[0][1])
    r = client.feedback(dara_results[0][0], warning, override=warning["overrideReasons"][1], comment="Three days only")
    check("feedback for a dismissed card, with a reason, is taken", r.status_code == 200)
    r = client.feedback(dara_results[0][0], warning, override={"system": "http://example.org", "code": "made-up", "display": "Made up"})
    check("a reason the card did not offer is refused", r.status_code == 400)
    r = client.feedback(dara_results[0][0], {"uuid": str(uuid.uuid4())}, accepted=[{"uuid": str(uuid.uuid4())}])
    check("feedback for a card the service never sent is refused", r.status_code == 400)
    other = CdsClient(CDS, fhir_server=fhir, key=ClientKey.load_or_create(workdir / "other.pem"), iss=f"http://localhost:{OTHER_CLIENT_PORT}")
    serve_jwks(other.key, OTHER_CLIENT_PORT)
    r = other.feedback(dara_results[0][0], warning, override=warning["overrideReasons"][0])
    check("feedback from another trusted client, for a card it was not sent, is refused", r.status_code == 400)
    log = [json.loads(line) for line in (workdir / "feedback.jsonl").read_text().splitlines()]
    check("the feedback log has both outcomes, and no patient data",
          [x["outcome"] for x in log] == ["accepted", "overridden"] and not any("cds-" in json.dumps(x) for x in log))

    print("\nThe PlanDefinition service")
    check("Asha gets the same card from the PlanDefinition",
          [c["summary"] for c in cards_of(asha, "bp-follow-up-plandefinition")] == [card["summary"]])
    check("Ben gets none from it either", cards_of(view("cds-ben"), "bp-follow-up-plandefinition") == [])

    print("\nActions the client refuses")
    def refused(action) -> bool:
        try:
            action()
        except Refused:
            return True
        return False
    eli = Chart(client, "cds-eli", USER)
    active = {"type": "create", "description": "Order naproxen", "resource": {
        "resourceType": "MedicationRequest", "status": "active", "intent": "order", "subject": {"reference": "Patient/cds-eli"},
        "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "198014"}]}}}
    done = eli.accept({"label": "Order naproxen", "actions": [active]})
    eli_orders = requests.get(f"{fhir}/MedicationRequest", params={"subject": "Patient/cds-eli"}, headers={"Cache-Control": "no-cache"}).json()
    check("an active order in a suggestion is held as a draft, and nothing is written",
          done[0].startswith("drafted MedicationRequest/") and [d["status"] for d in eli.drafts.values()] == ["draft"]
          and not eli_orders.get("entry"), str(done))
    ben = Chart(client, "cds-ben", USER)
    check("a delete or update of a record that is not a draft is refused",
          refused(lambda: ben.accept({"label": "Stop", "actions": [{"type": "delete", "description": "Stop amlodipine",
                                                                      "resourceId": "MedicationRequest/cds-ben-amlodipine"}]}))
          and refused(lambda: ben.accept({"label": "Change", "actions": [{"type": "update", "description": "Stop amlodipine",
                                                                         "resource": {"resourceType": "MedicationRequest", "id": "cds-ben-amlodipine", "status": "stopped"}}]}))
          and requests.get(f"{fhir}/MedicationRequest/cds-ben-amlodipine", headers={"Cache-Control": "no-cache"}).json().get("status") == "active")
    check("a system action may only create a DetectedIssue",
          refused(lambda: eli.apply(active, system=True))
          and refused(lambda: ben.apply({"type": "delete", "description": "x", "resourceId": "MedicationRequest/cds-ben-amlodipine"}, system=True)))
    draft_id = next(iter(eli.drafts))
    before = dict(eli.drafts)
    check("a suggestion with one refused action changes nothing",
          refused(lambda: eli.accept({"label": "Remove, then change", "actions": [
              {"type": "delete", "description": "Remove it", "resourceId": f"MedicationRequest/{draft_id}"},
              {"type": "update", "description": "Change it", "resource": {**before[draft_id], "status": "draft"}}]}))
          and eli.drafts == before, str(eli.drafts))
    check("a resourceType that is not a FHIR resource type is refused, so it never reaches a URL",
          refused(lambda: eli.accept({"label": "x", "actions": [{"type": "create", "description": "x", "resource": {
              "resourceType": "Patient/cds-ben/$everything?x=", "status": "active"}}]})))

    print("\nRequests the service refuses")
    url = f"{CDS}/cds-services/bp-follow-up"
    body = client.request_body(bp_service, context)
    plain = {"Content-Type": "application/json"}
    check("no token: 401", requests.post(url, json=body, headers=plain).status_code == 401)
    wrong_aud = client.token(f"{CDS}/cds-services/nsaid-kidney")
    check("a token for another service: 401", client.post("/cds-services/bp-follow-up", body, token=wrong_aud).status_code == 401)
    once = client.token(url)
    client.post("/cds-services/bp-follow-up", body, token=once)
    check("the same token twice: 401", client.post("/cds-services/bp-follow-up", body, token=once).status_code == 401)
    stranger = CdsClient(CDS, fhir_server=fhir, key=ClientKey.load_or_create(workdir / "stranger.pem"), iss="http://localhost:9999")
    check("an issuer the service does not trust: 401", stranger.post("/cds-services/bp-follow-up", body).status_code == 401)
    check("the wrong hook: 400", client.post("/cds-services/nsaid-kidney", body).status_code == 400)
    check("order-sign without draftOrders: 400",
          client.post("/cds-services/nsaid-kidney", {**body, "hook": "order-sign"}).status_code == 400)
    check("fhirAuthorization without fhirServer: 400",
          client.post("/cds-services/bp-follow-up", {k: v for k, v in {**body, "fhirAuthorization": {"access_token": "x"}}.items() if k != "fhirServer"}).status_code == 400)
    check("a FHIR server the service does not read from: 400",
          client.post("/cds-services/bp-follow-up", {**body, "fhirServer": "http://elsewhere.example/fhir"}).status_code == 400)
    check("a trusted client with no list of FHIR servers: 400", other.post("/cds-services/bp-follow-up", body).status_code == 400)
    check("a service that does not exist: 404", client.post("/cds-services/nope", body).status_code == 404)


if __name__ == "__main__":
    main()
