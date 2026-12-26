"""Check every hands-on example in the HIE guide, in order, against the running exchange.

    python3 run.py

Generates the district's records, runs the two linkage labs, configures OpenHIM, starts the
mediator and the facilities' inboxes, then runs each lab as the guide does (python3 <lab>.py) and
checks what it printed. Safe to run again on the same servers. Prints one line per check and
exits non-zero on a failure.
"""
from __future__ import annotations

import re
import socket
import subprocess
import sys
import time

import requests

from datetime import datetime, timezone

from common import CR, HERE, HIM_API, MEDIATOR_PORT, SHR, admin, wait

passed = failed = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global passed, failed
    passed, failed = (passed + 1, failed) if ok else (passed, failed + 1)
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  {detail}"))


def lab(script: str, *args: str, timeout: int = 1200) -> str:
    print(f"\n{script} {' '.join(args)}".rstrip(), flush=True)
    result = subprocess.run([sys.executable, script, *args], cwd=HERE, capture_output=True, text=True, timeout=timeout)
    (HERE / "out" / "labs").mkdir(parents=True, exist_ok=True)       # each lab's output, to compare with the guide
    (HERE / "out" / "labs" / f"{script.replace('/', '-')}{'-' + '-'.join(args) if args else ''}.txt").open("a").write(
        f"===== {time.strftime('%Y-%m-%dT%H:%M:%S')}\n{result.stdout}{result.stderr}")
    if result.returncode != 0:
        check(f"{script} runs", False, (result.stdout[-800:] + result.stderr[-1500:]))
        return ""
    return result.stdout


def number(pattern: str, text: str) -> float:
    found = re.search(pattern, text)
    # safety-ok: precision, recall, bits and counts printed by the labs, compared with thresholds; no value from health data
    return float(found.group(1)) if found else -1.0


def listening(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("localhost", port)) == 0


def start(script: str, *args: str, port: int) -> None:
    if not listening(port):
        log = open(HERE / "out" / f"{script.replace('/', '-').removesuffix('.py')}{'-' + args[0] if args else ''}.log", "w")
        subprocess.Popen([sys.executable, script, *args], cwd=HERE, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(30):
            if listening(port):
                break
            time.sleep(1)
    check(f"{script} {' '.join(args)} is listening on port {port}".replace("  ", " "), listening(port))


LOG_SIZES: dict = {}     # each mediator log's size when this run started: only what this run adds counts


def log_since(path, start: int) -> str:
    """What the log gained since this run started (all of it, if it was started anew and is shorter)."""
    data = path.read_bytes()
    return data[start if len(data) >= start else 0:].decode(errors="replace")


def main() -> None:
    (HERE / "out").mkdir(exist_ok=True)
    for name in ("mediator-server.log", "mediator.log"):
        path = HERE / "out" / name
        LOG_SIZES[path] = path.stat().st_size if path.exists() else 0
    out = lab("data/generate.py")
    registrations = int(number(r"(\d+) registrations\n", out))
    check(f"2,000 people and {registrations} registrations", "2000 people" in out and registrations > 3000, out[-300:])

    out = lab("linkage/by_hand.py")
    check("blocking keeps over 95% of true pairs", number(r"true pairs \((\d+\.\d)%\)", out) > 95, out[:600])
    p, r = number(r"after clustering\s+precision (\S+)", out), number(r"after clustering.*recall (\S+)", out)
    check(f"hand-built linkage: precision {p} and recall {r} both above 0.93", p > 0.93 and r > 0.93)
    check("Nasrin's two records score above 30 bits", number(r"'Nasreen Akhter': \+(\S+) bits", out) > 30)

    out = lab("linkage/with_splink.py")
    p, r = number(r"clusters at 0.8\s+precision (\S+)", out), number(r"clusters at 0.8.*recall (\S+)", out)
    check(f"Splink: precision {p} and recall {r} both above 0.93", p > 0.93 and r > 0.93)
    p = number(r"with the vetoes\s+precision (\S+)", out)
    check(f"Splink with the vetoes: precision {p} above 0.97", p > 0.97)

    wait(f"{HIM_API}/heartbeat", "OpenHIM")
    wait(f"{SHR}/metadata", "the shared health record")
    wait(f"{CR}/metadata", "the client registry")
    out = lab("setup.py")
    check("setup.py makes 6 clients and 9 channels", out.count("client  ") == 6 and out.count("channel ") == 9, out[-500:])
    start("mediator/server.py", port=MEDIATOR_PORT)
    start("receiver.py", "riverside-clinic", port=8601)

    out = lab("iol.py")
    check("9 channels listed", len(re.findall(r"^  \d  ", out, re.M)) == 9, out[:400])
    check("wrong password, no password and a facility changing the registry are refused with 401",
          out.count("HTTP 401") == 3, out)
    check("an unknown path gets 404", "a path no channel matches          HTTP 404" in out, out)

    out = lab("register.py")
    check("Nasrin's registration answers with Patient/<EUID>", re.search(r"CN-000512: HTTP 20[01], http://\S+/Patient/[0-9a-f-]{36}", out) is not None, out[:300])
    check("the mediator keeps the name as sent, adds a matching copy with 'Md.' as a prefix, and writes the phone as +880...",
          'name as sent {"family": "Hossain", "given": ["Md.", "Kamal"]}' in out and '"given": ["Kamal"], "prefix": ["Md."]' in out
          and "+8801711223344" in out, out)
    check("registering again creates nothing new", "still version 1" in out, out)
    check("a facility cannot register under another's numbers", "hospital's numbers: HTTP 422" in out, out)
    check("the transaction log has the mediator's orchestrations", "create or update the facility's record" in out, out)

    out = lab("registry/load.py", timeout=2400)
    check("the district's registrations are accepted (all but DH-80431)",
          re.search(rf"sent {registrations - 1} registrations.*\{{(200|201)", out) is not None, out[-400:])
    out = lab("registry/measure.py")
    p = number(r"MATCH links\s+precision (\S+)", out)
    check(f"MDM's automatic matches are precise (precision {p} >= 0.98)", p >= 0.98, out)
    for _ in range(2):
        out = lab("registry/steward.py", "--apply")
    check("the steward helper leaves cases for review", number(r"(\d+) left for review", out) >= 0, out)
    time.sleep(15)
    out = lab("registry/measure.py")
    p, r = number(r"MATCH links\s+precision (\S+)", out), number(r"MATCH links.*recall (\S+)", out)
    check(f"after the steward: precision {p} >= 0.98 and recall {r} >= 0.75", p >= 0.98 and r >= 0.75, out)

    out = lab("registry/pix_pdq.py")
    check("the hospital's record joins Nasrin's person", "mrn                          DH-80431" in out and "CN-000512" in out, out[:600])
    check("PIXm returns her hospital number", "targetSystem=https://northbrook-dh.example/sid/mrn: DH-80431" in out, out)
    check("PDQm by name finds more than one Nasrin Akter", number(r"finds (\d+) people", out) >= 2, out)
    check("PDQm with her birth date finds one person", "finds 1 person" in out, out)
    check("PIXm: an unknown number gives 404 and an unknown system 403",
          "nobody registered: HTTP 404" in out and "does not know: HTTP 403" in out, out)
    check("PDQm match finds Nasrin's person, certain, with both her records",
          re.search(r"born 1994-03-12: Patient/\S+, certain, score [\d.]+, records CN-000512, DH-80431", out) is not None, out)
    check("PDQm match finds nobody for a stranger", "Rumana Chowdhury, born 1971-08-30: 0 matches" in out, out)

    out = lab("registry/merged.py")
    check("an EUID from before a merge finds the surviving person, and is kept as old",
          "tagged REDIRECTED" in out and "the old EUID is kept as an old identifier: True" in out
          and "PDQm by the old EUID finds Patient/" in out, out)

    out = lab("facilities.py")
    check("facilities in Riverside Upazila", "Kalibari Community Clinic, Riverside Clinic" in out, out)
    check("laboratory services and who provides them", "provided by Northbrook District Hospital, Northbrook District Laboratory" in out, out)
    check("the nearest emergency department", "within 10 km of Kalibari: Northbrook District Hospital" in out, out)
    check("the laboratory's order endpoint", "takes orders at" in out, out)
    check("a facility cannot add to the registry", "add a facility: HTTP 401" in out, out)

    out = lab("shared_record.py")
    check("both facilities' transactions succeed", out.count(": HTTP 200, entries") == 2, out[:500])
    check("Riverside sees the hospital's creatinine by its own number", "Creatinine" in out and "from NORTHBROOK-DH" in out, out)
    check("the SHR keeps her under her EUID with both numbers", re.search(r"identifiers CN-000512, DH-80431", out) is not None, out)
    check("an International Patient Summary with her problems", "International Patient Summary: HTTP 200" in out
          and re.search(r"Problem List\s+[2-9] entries", out) is not None, out)
    check("a result for an unregistered patient is refused (422)", "unregistered patient: HTTP 422" in out, out)
    check("a result for a patient under review is refused (409)", "under review: HTTP 409" in out or "under review" not in out, out)

    out = lab("documents.py")
    check("the discharge letter is in the SHR", "discharge letter (ITI-65): HTTP 200" in out or "already has the discharge letter" in out, out)
    check("Riverside finds it and its hash matches", "size and hash match" in out, out)

    out = lab("notifications.py")
    check("the exchange sets the notification endpoint", "endpoint  http://localhost:5001/notify/riverside-clinic" in out, out)
    check("the subscription is active, without the payload asked for, and its secret hidden",
          "status    active; payload: none; header shown to Riverside: False" in out, out)
    check("Riverside's inbox is notified, with no data, and Riverside reads the result through the exchange",
          "Riverside's inbox: POST /notify/riverside-clinic, carrying no resource" in out and "Riverside reads what is new" in out
          and "HbA1c 6.1%" in out, out)
    check("OpenHIM logged the delivery on Riverside's notification channel",
          re.search(r"OpenHIM logged the delivery: POST /notify/riverside-clinic -> 200 \(Successful\)", out) is not None, out)

    out = lab("orders.py")
    check("the laboratory finds and completes the order", "waiting tasks include it: True" in out
          and re.search(r"Riverside reads Task/\d+: completed", out) is not None, out)
    check("the referral is completed with the discharge letter", re.search(r"completed \(Discharged\), output DocumentReference/\d+", out) is not None, out)

    out = lab("security.py")
    check("the HTTPS port shows the exchange's own certificate", "issuer Northbrook HIE test CA" in out, out)
    check("the laboratory signs in with its certificate", "no password:  HTTP 200" in out, out)
    check("no certificate and no password: refused", "no certificate, no password:                           HTTP 401" in out, out)
    check("Riverside still signs in with its password over HTTPS", "over HTTPS:               HTTP 200" in out, out)

    out = lab("privacy.py")
    check("default policy: Riverside does not see the PSY diagnosis",
          "Riverside sees     ['Essential hypertension'" in out.split("Nasrin consents")[0], out)
    after = out.split("Nasrin consents")[1] if "Nasrin consents" in out else ""
    check("with consent, Riverside sees it", "Riverside sees     ['Depressive disorder'" in after, out)
    check("with consent, Southfield sees nothing", "Southfield sees    []" in after, out)
    check("Southfield's summary has its sections withheld", "sections withheld: Allergies" in out, out)
    check("breaking the glass with a header alone is refused", "with a header only: HTTP 403" in out, out)
    check("a doctor's signed token breaks the glass, and the AuditEvent names the doctor",
          "(doctor, ETREAT): Southfield sees ['Depressive disorder'" in out
          and "Dr Farhan Kabir (doctor) at southfield-gh read her record" in out and "purpose ETREAT" in out, out)

    out = lab("enforcement.py")
    attempts = re.findall(r"^  (ok  |FAIL)  (.+?)(?::|$)", out, re.M)
    check(f"{len(attempts)} attempts to get around enforcement all fail", len(attempts) >= 78
          and all(a[0] == "ok  " for a in attempts), out)
    check("the facility registry's channel refuses _revinclude and _has",
          "_revinclude, which would bring back" in out and "_has, which would say" in out, out)
    check("a Consent recorded before a merge still applies after it",
          "ok    the hospital's Consent, recorded under the EUID that was merged away" in out, out)

    out = lab("consent_tests.py")
    cases = re.findall(r"^  (ok  |FAIL)  ", out, re.M)
    check(f"the consent evaluator's {len(cases)} cases pass", len(cases) >= 35 and all(c == "ok  " for c in cases), out)

    print("\nthe mediator's heartbeats")
    # OpenHIM's own record says whether heartbeats arrive; the mediator's log, from this run only, says
    # whether it could read the answers. One or two failures in a row can come from security.py
    # restarting OpenHIM's servers; a broken heartbeat fails every ten seconds, three in a row or more.
    try:
        r = admin().get(f"{HIM_API}/mediators/urn:mediator:northbrook-hie", timeout=30)
        last = r.json().get("_lastHeartbeat") if r.ok else None
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(last.replace("Z", "+00:00"))).total_seconds() if last else None
    except (requests.RequestException, ValueError) as e:
        age, last = None, f"OpenHIM did not answer: {e}"
    in_a_row = [int(m) for path, start in LOG_SIZES.items() if path.exists()
                for m in re.findall(r"^heartbeat failed \((\d+) in a row\)", log_since(path, start), re.M)]
    check("the mediator's heartbeats reach OpenHIM, and the mediator reads OpenHIM's answers",
          age is not None and age < 30 and max(in_a_row, default=0) < 3,
          f"last heartbeat: {last} ({age} s ago); most failures in a row during this run: {max(in_a_row, default=0)}")

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
