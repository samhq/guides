"""Run the CDS Hooks guide's own commands, as its pages give them, and check the key lines.

    python3 check.py

The pages' printed outputs are compared in full by scripts/check-outputs.py; this script covers
what those cannot: the steps with no printed output (the capstone's clinic morning, Part 6's
log lines), the token Part 10 pastes by hand, and the files the pages save in /tmp/cds, which it
writes from Part 5 so that the checked outputs can use them. It needs the FHIR server running and
port 3300 free (it starts the service itself, in the mode each page uses). Run it after
`client/run.py` and before `scripts/check-outputs.py --guide cds-hooks`, as CI does. It loads the
example data again (seed.py), so it leaves the patients as the capstone's morning leaves them, and
it deletes the feedback log the morning wrote, so the next page to load the data starts with none.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
CDS = HERE.parent
CLIENT, SERVICE = CDS / "client", CDS / "service"
PAGES = CDS.parent.parent / "src" / "content" / "docs" / "cds-hooks"
TMP = Path("/tmp/cds")
# The FHIR server, as ehr.py names it. The pages use the default; another is for trying this out.
FHIR = os.environ.get("FHIR_BASE", "http://localhost:8080/fhir")
LOG = TMP / "check-service.log"

passed = failed = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global passed, failed
    passed, failed = passed + ok, failed + (not ok)
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"\n        {detail[-1500:]}"), flush=True)


def sh(command: str, cwd: Path = CLIENT, env: dict | None = None) -> str:
    """Run one of the pages' commands with bash, and return what it prints (stderr included)."""
    done = subprocess.run(["bash", "-c", command], cwd=cwd, env={**os.environ, **(env or {})},
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    return done.stdout


def log_lines() -> list[str]:
    time.sleep(0.3)   # let the service write its line
    return LOG.read_text().splitlines()


@contextmanager
def service(**settings: str):
    """The service, started as the pages start it (`REQUIRE_AUTH=false node server.mjs` and so on)."""
    LOG.write_text("")
    process = subprocess.Popen(["node", "server.mjs"], cwd=SERVICE, env={**os.environ, **settings},
                               stdout=LOG.open("w"), stderr=subprocess.STDOUT)
    try:
        for _ in range(900):   # up to three minutes: it compiles its CQL first
            if "CDS service at" in LOG.read_text():
                break
            if process.poll() is not None:
                sys.exit("The service stopped:\n" + LOG.read_text())
            time.sleep(0.2)
        else:
            sys.exit("The service did not start:\n" + LOG.read_text())
        yield
    finally:
        process.terminate()
        process.wait()


def request_files() -> None:
    """Save /tmp/cds/asha.json and /tmp/cds/chen.json, exactly as Part 5 prints them."""
    text = (PAGES / "hooks-and-context.md").read_text()
    for name, after in (("asha.json", "The request is in `asha.json`"), ("chen.json", "Save this as `/tmp/cds/chen.json`")):
        block = re.search(re.escape(after) + r".*?```json\n(.*?)\n```", text, re.S).group(1)
        json.loads(block)   # the page's JSON must be valid
        TMP.mkdir(exist_ok=True)
        (TMP / name).write_text(block.replace("http://localhost:8080/fhir", FHIR) + "\n")
    check("Part 5's two request files are valid JSON, saved in /tmp/cds", True)


CURL = 'curl -s -X POST http://localhost:3300/cds-services/{service} -H "Content-Type: application/json"'


def protocol_parts() -> None:
    print("\nParts 5 to 8, with the service accepting calls without a token")
    with service(REQUIRE_AUTH="false"):
        out = sh(CURL.format(service="bp-follow-up") + " -d @/tmp/cds/asha.json")
        check("Part 5: Asha's request gives one warning card", [c["indicator"] for c in json.loads(out)["cards"]] == ["warning"], out)
        check("Part 5: the service fetched all three keys",
              log_lines()[-1].startswith("bp-follow-up hookInstance=d1577c69-dfbe-44ad-ba6d-3e05e953b2ea cards=1 fetched=[patient,bloodPressure,medications]"),
              "\n".join(log_lines()[-3:]))
        out = sh("sed 's/cds-asha/cds-ben/' /tmp/cds/asha.json | " + CURL.format(service="bp-follow-up") + " -d @-")
        check("Part 5: Ben gets no card", json.loads(out) == {"cards": []}, out)
        for patient, wanted in (("cds-chen", ["critical"]), ("cds-dara", ["warning"]), ("cds-eli", [])):
            out = sh(f"sed 's/cds-chen/{patient}/g' /tmp/cds/chen.json | " + CURL.format(service="nsaid-kidney") + " -d @-")
            check(f"Part 5: {patient} for naproxen gives {wanted or 'no card'}", [c["indicator"] for c in json.loads(out)["cards"]] == wanted, out)
        out = sh(CURL.format(service="nsaid-kidney") + " -d @/tmp/cds/asha.json -w '\\n%{http_code}\\n'")
        check("Part 5: the wrong hook is refused with 400", out.strip().endswith("400") and "answers order-sign, not patient-view" in out, out)

        out = sh("python3 ehr.py view cds-asha")
        check("Part 6: with the client filling the prefetch, the service fetched nothing",
              "Blood pressure at or above 140/90" in out and "cards=1 fetched=[]" in log_lines()[-1], out + "\n".join(log_lines()[-2:]))
        sh("python3 ehr.py view cds-asha --no-prefetch")
        check("Part 6: with --no-prefetch, it fetched all three", "fetched=[patient,bloodPressure,medications]" in log_lines()[-1], "\n".join(log_lines()[-2:]))
        out = sh("""sed '/"fhirServer"/d' /tmp/cds/asha.json | """ + CURL.format(service="bp-follow-up") + " -d @- -w '\\n%{http_code}\\n'")
        check("Part 6: no prefetch and no FHIR server gives 412", out.strip().endswith("412") and "No prefetch for" in out, out)
        asha = json.loads((TMP / "asha.json").read_text())
        patient = json.loads(sh(f'curl -s -H "Cache-Control: no-cache" {FHIR}/Patient/cds-asha'))
        (TMP / "asha-patient-only.json").write_text(json.dumps({**asha, "prefetch": {"patient": patient}}))
        out = sh(CURL.format(service="bp-follow-up") + " -d @/tmp/cds/asha-patient-only.json")
        check("Part 6, exercise 1: with only the patient sent, it fetched the other two",
              "fetched=[bloodPressure,medications]" in log_lines()[-1], out + "\n".join(log_lines()[-2:]))

        card = json.loads(sh(CURL.format(service="bp-follow-up") + " -d @/tmp/cds/asha.json"))["cards"][0]
        resources = [a["resource"] for s in card["suggestions"] for a in s["actions"]]
        check("Part 7: both suggestions create drafts", [(r["resourceType"], r["status"]) for r in resources]
              == [("ServiceRequest", "draft"), ("MedicationRequest", "draft")], json.dumps(resources))
        response = json.loads(sh(CURL.format(service="nsaid-kidney") + " -d @/tmp/cds/chen.json"))
        issue = [a["resource"] for a in response.get("systemActions", [])]
        check("Part 8: Chen's system action records a DetectedIssue that names the eGFR result",
              [(r["resourceType"], r.get("implicated")) for r in issue] == [("DetectedIssue", [{"reference": "Observation/cds-chen-egfr"}])],
              json.dumps(issue))
        out = sh("python3 ehr.py order cds-chen naproxen --accept 1 --sign")
        check("Part 8: Chen's naproxen is replaced by paracetamol and signed",
              "system action: created DetectedIssue/" in out and "removed draft" in out and "Signed: MedicationRequest" in out, out)
        out = sh(f'curl -s -H "Cache-Control: no-cache" "{FHIR}/MedicationRequest?subject=Patient/cds-chen" '
                 "| python3 -c \"import json,sys; [print(e['resource']['status'], e['resource']['medicationCodeableConcept']['text']) "
                 "for e in json.load(sys.stdin).get('entry', [])]\"")
        check("Part 8: only the paracetamol reached the FHIR server", out.strip() == "active acetaminophen 500 MG Oral Tablet", out)


def security_part() -> None:
    print("\nPart 10, with the service requiring a token")
    with service():
        out = sh('curl -s -o /dev/null -w "%{http_code}\\n" -X POST http://localhost:3300/cds-services/bp-follow-up '
                 '-H "Content-Type: application/json" -d @/tmp/cds/asha.json')
        check("no token: 401", out.strip() == "401", out)
        token = subprocess.Popen(["python3", "ehr.py", "token", "bp-follow-up"], cwd=CLIENT, stdout=subprocess.PIPE, text=True)
        try:
            lines = []
            for line in token.stdout:
                lines.append(line)
                if line.startswith("Publishing"):
                    break
            out = sh("""for s in bp-follow-up bp-follow-up nsaid-kidney; do
  curl -s -o /dev/null -w "$s %{http_code}\\n" -X POST http://localhost:3300/cds-services/$s \\
    -H "Content-Type: application/json" -H "Authorization: Bearer $T" -d @/tmp/cds/asha.json
done""", env={"T": lines[0].strip()})
            check("one token sent three times: 200, then 401 twice",
                  out.split() == ["bp-follow-up", "200", "bp-follow-up", "401", "nsaid-kidney", "401"], out)
            log = log_lines()
            check("the log says why each was refused",
                  "401 /cds-services/bp-follow-up: Token was already used" in log
                  and any(l.startswith("401 /cds-services/nsaid-kidney: Token is for http://localhost:3300/cds-services/bp-follow-up") for l in log),
                  "\n".join(log[-4:]))
        finally:
            token.terminate()
            token.wait()
        out = sh("python3 ehr.py view cds-asha")
        check("with ehr.py token stopped, ehr.py view works and signs its own calls", "Blood pressure at or above 140/90" in out, out)


def capstone() -> None:
    print("\nPart 16: the clinic morning")
    out = sh(f"python3 seed.py --fhir {FHIR}")
    check("the data is loaded again", "Loaded 28 resources" in out, out)
    with service(PLANDEFINITION="on"):
        steps = [
            ("python3 ehr.py view cds-asha", ["Blood pressure at or above 140/90"] * 2, "Asha: two cards, one from each blood pressure service"),
            ("python3 ehr.py view cds-asha --accept 1 --sign", ["drafted ServiceRequest/", "No cards.", "Signed: ServiceRequest"],
             "Asha: the review is drafted, and signed with no card"),
            ("python3 ehr.py view cds-ben", ["No cards."], "Ben: no cards"),
            ("python3 ehr.py order cds-chen naproxen", ["[!!] Avoid naproxen", "system action: created DetectedIssue/"],
             "Chen: a critical card, and a DetectedIssue"),
            ("python3 ehr.py order cds-chen naproxen --accept 1 --sign", ["removed draft", "drafted MedicationRequest/", "Signed: MedicationRequest"],
             "Chen: the paracetamol replaces the naproxen, and is signed"),
            ("python3 ehr.py order cds-dara naproxen --dismiss short-course --sign",
             ["[! ] Caution with naproxen", "Dismissed: Short course", "Feedback sent: 200", "Signed: MedicationRequest"],
             "Dara: a warning, dismissed with a reason, then signed"),
            ("python3 ehr.py view cds-eli", ["No cards."], "Eli: no card when his chart opens"),
            ("python3 ehr.py order cds-eli naproxen --sign", ["No cards.", "Signed: MedicationRequest"], "Eli: no card for naproxen"),
        ]
        for command, wanted, name in steps:
            out = sh(command)
            found = all(out.count(w) >= wanted.count(w) for w in wanted) and "did not answer" not in out
            check(name, found, out)
        feedback = [json.loads(line) for line in (SERVICE / "feedback.jsonl").read_text().splitlines()]
        check("the feedback log has three lines: two accepted, one overridden, and no patient ids",
              [(f["service"], f["outcome"]) for f in feedback]
              == [("bp-follow-up", "accepted"), ("nsaid-kidney", "accepted"), ("nsaid-kidney", "overridden")]
              and not any("cds-" in json.dumps(f) for f in feedback), json.dumps(feedback))
        out = sh(f'curl -s -H "Cache-Control: no-cache" "{FHIR}/DetectedIssue?patient=Patient/cds-chen&_summary=count"')
        check("Chen has two DetectedIssues, one from each try", json.loads(out).get("total") == 2, out)


def main() -> None:
    print("Request files")
    request_files()
    out = sh(f"python3 seed.py --fhir {FHIR}")
    check("the example data is loaded", "Loaded 28 resources" in out, out)
    protocol_parts()
    security_part()
    capstone()
    (SERVICE / "feedback.jsonl").unlink(missing_ok=True)
    print(f"\n{passed} passed, {failed} failed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
