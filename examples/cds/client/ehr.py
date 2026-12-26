"""A make-believe EHR on the command line, to try the CDS services by hand.

    python3 ehr.py view cds-asha                      # open a chart: fires patient-view
    python3 ehr.py view cds-asha --accept 1           # ...and accept suggestion 1 on the first card
    python3 ehr.py view cds-asha --dismiss home-readings-normal
    python3 ehr.py order cds-chen naproxen             # draft an order and try to sign it: fires order-sign
    python3 ehr.py order cds-chen naproxen --accept 1 --sign
    python3 ehr.py view cds-asha --no-prefetch        # make the service fetch the data itself
    python3 ehr.py view cds-asha --accept 1 --sign    # accept, then sign the drafted order: fires order-sign
    python3 ehr.py token bp-follow-up                  # print a token for a service, and what is inside it

Settings (environment variables):
  CDS_BASE     the CDS service, default http://localhost:3300
  FHIR_BASE    the FHIR server, default http://localhost:8080/fhir
  CLIENT_PORT  where this client publishes its public key, default 8093
"""
from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

from cds_client import CdsClient, Chart, ClientKey, Refused, serve_jwks, show

HERE = Path(__file__).resolve().parent
CDS_BASE = os.environ.get("CDS_BASE", "http://localhost:3300")
FHIR_BASE = os.environ.get("FHIR_BASE", "http://localhost:8080/fhir")
CLIENT_PORT = int(os.environ.get("CLIENT_PORT", "8093"))
USER = "Practitioner/cds-dr-lee"

ORDERABLE = {
    "naproxen": ("198014", "naproxen 500 MG Oral Tablet", "500 mg by mouth twice a day with food"),
    "amlodipine": ("197361", "amlodipine 5 MG Oral Tablet", "5 mg by mouth once a day"),
    "paracetamol": ("198440", "acetaminophen 500 MG Oral Tablet", "1 g by mouth up to four times a day"),
}


def make_client() -> CdsClient:
    key = ClientKey.load_or_create(HERE / ".keys" / "client-key.pem")
    serve_jwks(key, CLIENT_PORT)
    client = CdsClient(CDS_BASE, fhir_server=FHIR_BASE, key=key, iss=f"http://localhost:{CLIENT_PORT}")
    client.discover()
    return client


def medication_request(patient_id: str, name: str) -> dict:
    code, display, dose = ORDERABLE[name]
    return {
        "resourceType": "MedicationRequest", "status": "draft", "intent": "order",
        "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                                                  "code": code, "display": display}], "text": display},
        "subject": {"reference": f"Patient/{patient_id}"}, "requester": {"reference": USER},
        "dosageInstruction": [{"text": dose}],
    }


def respond(client: CdsClient, chart: Chart, results, accept: int | None, dismiss: str | None) -> None:
    """Act on the first card: accept a suggestion, or dismiss it with a reason. Send feedback either way."""
    for service, response in results:
        for action in response.get("systemActions", []):
            try:
                print(f"  system action: {chart.apply(action, system=True)}")
            except Refused as refusal:
                print(f"  system action refused: {refusal}")
    cards = [(s, c) for s, r in results for c in r.get("cards", [])]
    if not cards or (accept is None and dismiss is None):
        return
    service, card = cards[0]
    if accept is not None:
        chosen = card["suggestions"][accept - 1]
        print(f"\n  Accepted: {chosen['label']}")
        try:
            done = chart.accept(chosen)
        except Refused as refusal:
            print(f"    refused, so nothing was done: {refusal}")
            return
        for line in done:
            print(f"    {line}")
        r = client.feedback(service, card, accepted=[chosen])
    else:
        reason = next((x for x in card.get("overrideReasons", []) if x["code"] == dismiss), None)
        if reason is None:
            raise SystemExit(f"{dismiss} is not one of this card's reasons")
        print(f"\n  Dismissed: {reason['display']}")
        r = client.feedback(service, card, override=reason)
    print(f"  Feedback sent: {r.status_code}")


def print_token(client: CdsClient, service_id: str) -> None:
    """Print a fresh token for one service, then its header and claims, decoded."""
    import base64
    import json
    audience = f"{CDS_BASE}/cds-services/{service_id}"
    token = client.token(audience)
    print(token)
    header, claims, _ = token.split(".")
    decode = lambda part: json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    print("\nheader: " + json.dumps(decode(header), indent=2))
    print("claims: " + json.dumps(decode(claims), indent=2))
    # The service fetches the public key from this client to check the signature, so keep
    # publishing it while the token is tried from another terminal.
    print(f"\nPublishing the public key at http://localhost:{CLIENT_PORT}/.well-known/jwks.json. Press Ctrl-C when done.", flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Try the CDS services from a make-believe EHR.")
    sub = parser.add_subparsers(dest="command", required=True)
    token = sub.add_parser("token", help="print a signed token for a service, and decode it")
    token.add_argument("service", help="the service id, such as bp-follow-up")
    view = sub.add_parser("view", help="open a patient's chart (patient-view)")
    view.add_argument("patient")
    order = sub.add_parser("order", help="draft an order and sign it (order-sign)")
    order.add_argument("patient")
    order.add_argument("medicine", choices=sorted(ORDERABLE))
    for p in (view, order):
        p.add_argument("--sign", action="store_true", help="sign the drafts once the cards are dealt with")
        p.add_argument("--accept", type=int, metavar="N", help="accept suggestion N on the first card")
        p.add_argument("--dismiss", metavar="CODE", help="dismiss the first card with this reason code")
        p.add_argument("--no-prefetch", action="store_true", help="send no prefetch")
    args = parser.parse_args()

    client = make_client()
    if args.command == "token":
        print_token(client, args.service)
        return
    chart = Chart(client, args.patient, USER)
    if args.command == "view":
        hook = "patient-view"
        print(f"Opening the chart of {args.patient} ...")
    else:
        hook = "order-sign"
        chart.draft(medication_request(args.patient, args.medicine))
        print(f"Signing an order for {args.medicine} for {args.patient} ...")

    results = client.fire(hook, chart.context(hook), prefetch=not args.no_prefetch)
    for service, response in results:
        show(service, response)
    if not any(r.get("cards") for _, r in results):
        print("\n  No cards.")
    respond(client, chart, results, args.accept, args.dismiss)

    if args.sign and args.command == "view" and chart.drafts:
        # Signing an order drafted from a card is an order-sign like any other.
        print(f"\nSigning {len(chart.drafts)} draft order(s) ...")
        results = client.fire("order-sign", chart.context("order-sign"), prefetch=not args.no_prefetch)
        for service, response in results:
            show(service, response)
        if not any(r.get("cards") for _, r in results):
            print("\n  No cards.")
    if args.sign:
        signed = chart.sign()
        print(f"\n  Signed: {', '.join(signed) if signed else 'nothing left to sign'}")


if __name__ == "__main__":
    main()
