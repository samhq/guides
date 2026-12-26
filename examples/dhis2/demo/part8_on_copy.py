"""Part 8 of the DHIS2 guide, run for real on a copy of the demo (never the public one).

    python3 demo/part8_on_copy.py [base URL, default http://localhost:8080]

Sends the page's data value sets for Ngelehun CHC, December 2026, and checks the outcomes Part 8
prints for DHIS2 2.43.3: the import summary and its counts, CREATE and UPDATE behaving like
CREATE_AND_UPDATE, a value-level conflict giving WARNING, atomic=true refusing the whole set with
E8000, the read-back in both shapes, a stored zero (Part 4), completeDate and its registration,
DELETE and soft deletion, an async import and its task, and the data value audit that Part 13
describes. Everything it sends is deleted again at the end, also when a check fails; nothing
else is touched.

Refuses to run against anything but localhost. Needs December 2026 at Ngelehun CHC to hold no
Measles doses given, as on a fresh copy; otherwise it stops before sending anything. A fresh copy
does hold a completeness registration for that month (from the demo's 2011 data, moved to 2026):
the script saves it, removes it so that it can test what completeDate does, and at the end puts
it back with its date and completed flag (DHIS2 sets storedBy and lastUpdated anew) and checks
that it is back. Standard library only.
"""
import base64
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")
if urllib.parse.urlparse(BASE).hostname not in ("localhost", "127.0.0.1"):
    sys.exit("This writes data: point it at your own copy of the demo, on localhost.")
AUTH = "Basic " + base64.b64encode(b"admin:district").decode()   # the demo's published login
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # local: never via a proxy

DS, OU, PE, DE = "BfMAe6Itzgt", "DiszpKrYNg8", "202612", "YtbsuPPo010"
FIXED_U1, OUTREACH_U1, FIXED_O1, OUTREACH_O1 = "Prlt0C1RF0s", "V6L425pT3A0", "psbwp3CQEhs", "hEFKSsPV5et"
ALL_CELLS = [FIXED_U1, OUTREACH_U1, FIXED_O1, OUTREACH_O1]
failures = 0
sent_cells: set[str] = set()   # the cells this run has written to, and nothing else, are cleaned up
sent_registration = False
original_registration = None   # the copy's own registration for the month, put back at the end


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{BASE}/api/{path}", data=data, method=method, headers={
        "Authorization": AUTH, "Accept": "application/json", "X-Requested-With": "XMLHttpRequest"})
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with opener.open(req, timeout=120) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw.strip() else None
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f": {detail}" if detail and not ok else ""))
    return ok


def dvs(values, **top):
    """A data value set for Ngelehun CHC, December 2026: values is {COC: value}."""
    return {"dataSet": DS, "period": PE, "orgUnit": OU, **top,
            "dataValues": [{"dataElement": DE, "categoryOptionCombo": c, "value": v} for c, v in values.items()]}


def send(body, query=""):
    global sent_registration
    if "dryRun=true" not in query:
        sent_cells.update(v["categoryOptionCombo"] for v in body["dataValues"])
        sent_registration = sent_registration or "completeDate" in body
    status, answer = call("POST", "dataValueSets" + (f"?{query}" if query else ""), body)
    report = answer.get("response", {}) if isinstance(answer, dict) else {}
    return status, answer if isinstance(answer, dict) else {}, report


def counts(report):
    c = report.get("importCount", {})
    return (c.get("imported"), c.get("updated"), c.get("ignored"), c.get("deleted"))


def stored(include_deleted=False):
    """{COC: value} held now for Measles doses given (deleted values too, if asked)."""
    q = f"dataValueSets?dataSet={DS}&period={PE}&orgUnit={OU}" + ("&includeDeleted=true" if include_deleted else "")
    _, answer = call("GET", q)
    return {v["categoryOptionCombo"]: v for v in (answer or {}).get("dataValues", []) if v["dataElement"] == DE}


def audits():
    """The data value audit entries for Measles doses given, Ngelehun CHC, December 2026."""
    _, answer = call("GET", f"audits/dataValue?de={DE}&ou={OU}&pe={PE}&pageSize=1000")
    return [a for a in (answer or {}).get("dataValueAudits", [])
            if a.get("dataElement", {}).get("id") == DE and a.get("organisationUnit", {}).get("id") == OU
            and a.get("period", {}).get("id") == PE and a.get("categoryOptionCombo", {}).get("id") in ALL_CELLS]


def new_audits(before, expected, wait=30):
    """Audit entries added since `before`, waiting up to `wait` seconds for `expected` of them."""
    seen = {json.dumps(a, sort_keys=True) for a in before}
    deadline = time.time() + wait
    while True:
        fresh = [a for a in audits() if json.dumps(a, sort_keys=True) not in seen]
        if len(fresh) >= expected or time.time() > deadline:
            return fresh
        time.sleep(2)


def audit_types(entries):
    return sorted((a.get("categoryOptionCombo", {}).get("id"), a.get("auditType")) for a in entries)


def registrations():
    _, reg = call("GET", f"completeDataSetRegistrations?dataSet={DS}&period={PE}&orgUnit={OU}")
    return (reg or {}).get("completeDataSetRegistrations", []) if isinstance(reg, dict) else []


def cleanup():
    """Delete what this run sent, and only that; put back the registration the copy had."""
    if sent_cells:
        call("POST", "dataValueSets?importStrategy=DELETE", dvs({c: "1" for c in sorted(sent_cells)}))
    if sent_registration:
        call("DELETE", f"completeDataSetRegistrations?ds={DS}&pe={PE}&ou={OU}")
    if original_registration:
        keep = {k: original_registration[k] for k in
                ("dataSet", "period", "organisationUnit", "attributeOptionCombo", "date", "completed")
                if k in original_registration}
        status, answer = call("POST", "completeDataSetRegistrations", {"completeDataSetRegistrations": [keep]})
        back = registrations()
        check("the copy's own registration for the month is back, with its date and completed flag",
              len(back) == 1 and all(back[0].get(k) == v for k, v in keep.items()),
              f"{status} {json.dumps(answer)[:200]} {back}")


def precondition():
    """Stop, before sending anything, if the month already holds values this run would replace.
    Save the month's completeness registration, if there is one, and remove it until the end."""
    global original_registration
    held = stored()
    if held:
        sys.exit(f"Ngelehun CHC already holds Measles doses given for {PE} (cells {sorted(held)}), which this "
                 "script would replace; nothing was sent. Delete them first, for example with Part 8's "
                 "importStrategy=DELETE command, or use a fresh copy of the demo.")
    found = registrations()
    if len(found) > 1:
        sys.exit(f"Ngelehun CHC has {len(found)} completeness registrations for {PE}; expected at most one. Nothing was sent.")
    if found:
        original_registration = found[0]
        print(f"The copy's own completeness registration for {PE} (date {found[0].get('date')}) is set aside until the end.")
        call("DELETE", f"completeDataSetRegistrations?ds={DS}&pe={PE}&ou={OU}")
        if registrations():
            sys.exit("Could not set the copy's own registration aside; nothing was sent.")


def main():
    fresh = not stored(include_deleted=True)   # never written before, so new cells give CREATE audits
    page = dvs({FIXED_U1: "9", OUTREACH_U1: "3"})          # the page's dvs.json
    page_x = dvs({FIXED_U1: "9", OUTREACH_U1: "x"})        # the page's dvs-x.json

    print("== Send dvs.json, then the counts table")
    before = audits()
    status, answer, r = send(page)
    check("first send: HTTP 200, status OK, Import was successful.",
          status == 200 and answer.get("status") == "OK" and answer.get("message") == "Import was successful.",
          f"{status} {answer.get('status')} {answer.get('message')}")
    opts = r.get("importOptions", {})
    check("import summary: SUCCESS, dryRun false, CREATE_AND_UPDATE, atomic false, no conflicts, dataSetComplete false",
          r.get("responseType") == "ImportSummary" and r.get("status") == "SUCCESS" and opts.get("dryRun") is False
          and opts.get("importStrategy") == "CREATE_AND_UPDATE" and opts.get("atomic") is False
          and r.get("conflicts") == [] and r.get("rejectedIndexes") == [] and r.get("dataSetComplete") == "false",
          json.dumps(r)[:400])
    check("two values for a month with no data: imported 0, updated 2", counts(r) == (0, 2, 0, 0), counts(r))
    added = new_audits(before, 2)
    if fresh:
        check("audit: CREATE for each new cell, by admin",
              audit_types(added) == sorted([(FIXED_U1, "CREATE"), (OUTREACH_U1, "CREATE")])
              and all(a.get("modifiedBy") == "admin" and a.get("created") for a in added), audit_types(added))
    else:
        print(f"--   audit after the first send not checked (these cells were written before): {audit_types(added)}")

    before = audits()
    _, _, r = send(page)
    check("the same two values again, unchanged: imported 0, updated 2", counts(r) == (0, 2, 0, 0), counts(r))
    time.sleep(5)
    added = new_audits(before, 1, wait=5)
    check("audit: resending unchanged values adds no entries", added == [], audit_types(added))

    before = audits()
    _, _, r = send(dvs({FIXED_U1: "10", OUTREACH_U1: "3"}))
    check("one of them changed: imported 0, updated 2", counts(r) == (0, 2, 0, 0), counts(r))
    added = new_audits(before, 1)
    check("audit: UPDATE for the changed cell only", audit_types(added) == [(FIXED_U1, "UPDATE")], audit_types(added))

    _, _, r = send(page, "dryRun=true")
    check("the same two as a dry run: imported 0, updated 2", counts(r) == (0, 2, 0, 0), counts(r))
    check("the dry run stored nothing", stored().get(FIXED_U1, {}).get("value") == "10")

    print("\n== Import strategies, and zeros")
    send(dvs({FIXED_O1: "0"}))
    got = stored().get(FIXED_O1, {}).get("value")
    check("a 0 sent to an empty cell of Measles doses given (zeroIsSignificant false) is stored (Parts 4 and 13)",
          got == "0", got)
    send(dvs({FIXED_O1: "4"}))
    send(dvs({FIXED_O1: "99"}), "importStrategy=CREATE")
    got = stored().get(FIXED_O1, {}).get("value")
    check("CREATE overwrote an existing value (4 became 99)", got == "99", got)
    send(dvs({OUTREACH_O1: "5"}), "importStrategy=UPDATE")
    got = stored().get(OUTREACH_O1, {}).get("value")
    check("UPDATE created a value that did not exist", got == "5", got)
    send(dvs({FIXED_O1: "0"}))
    got = stored().get(FIXED_O1, {}).get("value")
    check("a 0 that replaces a stored value is stored too", got == "0", got)
    _, _, r = send(dvs({FIXED_O1: "1", OUTREACH_O1: "1"}), "importStrategy=DELETE")
    check("DELETE ignores the values sent: deleted 2", counts(r)[3] == 2, counts(r))

    print("\n== Two kinds of conflict, and atomic")
    status, answer, r = send(page_x)
    conflicts = [(c.get("errorCode"), c.get("value"), c.get("indexes")) for c in r.get("conflicts", [])]
    check("dvs-x.json: HTTP 200, status WARNING", status == 200 and answer.get("status") == "WARNING",
          f"{status} {answer.get('status')}")
    check("imported 0, updated 1, ignored 1; E8122 on index 1; rejectedIndexes [1]",
          counts(r) == (0, 1, 1, 0) and r.get("rejectedIndexes") == [1]
          and conflicts == [("E8122", "Value #1 value `x` is no valid NUMBER: value_not_numeric", [1])],
          f"{counts(r)} {conflicts} {r.get('rejectedIndexes')}")
    held = {c: v["value"] for c, v in stored().items()}
    check("the valid value was stored, the invalid one left the cell as it was (9 and 3)",
          held == {FIXED_U1: "9", OUTREACH_U1: "3"}, held)
    status, answer, r = send(page_x, "atomic=true")
    conflicts = [(c.get("errorCode"), c.get("value")) for c in r.get("conflicts", [])]
    check("dvs-x.json with atomic=true: HTTP 409, E8000 with the page's message",
          status == 409 and conflicts == [("E8000", "Atomic mode requires all values to be valid but only 1/2 were. "
                                                    "First issue: Value #1 value `x` is no valid NUMBER: value_not_numeric")],
          f"{status} {conflicts}")
    send(dvs({FIXED_U1: "8", OUTREACH_U1: "x"}), "atomic=true")
    held = {c: v["value"] for c, v in stored().items()}
    check("with atomic=true nothing is stored, not even the valid value", held == {FIXED_U1: "9", OUTREACH_U1: "3"}, held)

    print("\n== Reading data back")
    _, one = call("GET", f"dataValueSets?dataSet={DS}&period={PE}&orgUnit={OU}")
    values = one.get("dataValues", [])
    check("one org unit: period, orgUnit and attributeOptionCombo at the top, not in each value",
          one.get("period") == PE and one.get("orgUnit") == OU and one.get("attributeOptionCombo") == "HllvX50cXC0"
          and values and not any("orgUnit" in v or "period" in v for v in values), json.dumps(one)[:300])
    check("each value has storedBy admin and lastUpdated", all(v.get("storedBy") == "admin" and v.get("lastUpdated")
                                                              for v in values if v["dataElement"] == DE))
    _, two = call("GET", f"dataValueSets?dataSet={DS}&period={PE}&orgUnit={OU}&orgUnit=g8upMTyEZGZ")
    check("two org units: each value carries its own orgUnit", "orgUnit" not in two
          and all(v.get("orgUnit") == OU for v in two.get("dataValues", [])) and two.get("dataValues"),
          json.dumps(two)[:300])

    print("\n== completeDate, DELETE and soft deletion")
    _, _, r = send(dvs({FIXED_U1: "9", OUTREACH_U1: "3"}, completeDate="2026-12-19"))
    _, reg = call("GET", f"completeDataSetRegistrations?dataSet={DS}&period={PE}&orgUnit={OU}")
    check("completeDate creates a completeness registration",
          len((reg or {}).get("completeDataSetRegistrations", [])) == 1, reg)
    before = audits()
    status, answer, r = send(page, "importStrategy=DELETE")
    check("importStrategy=DELETE: HTTP 200, status OK, deleted 2",
          status == 200 and answer.get("status") == "OK" and counts(r) == (0, 0, 0, 2), f"{status} {counts(r)}")
    added = new_audits(before, 2)
    check("audit: DELETE for each deleted cell",
          audit_types(added) == sorted([(FIXED_U1, "DELETE"), (OUTREACH_U1, "DELETE")]), audit_types(added))
    check("deleted values are gone from normal reads", stored() == {}, stored())
    deleted = stored(include_deleted=True)
    check("includeDeleted=true shows them with deleted: true",
          deleted.get(FIXED_U1, {}).get("deleted") is True and deleted.get(OUTREACH_U1, {}).get("deleted") is True,
          {c: v.get("deleted") for c, v in deleted.items()})
    _, reg = call("GET", f"completeDataSetRegistrations?dataSet={DS}&period={PE}&orgUnit={OU}")
    check("deleting the values does not undo the completeness registration",
          len((reg or {}).get("completeDataSetRegistrations", [])) == 1, reg)
    status, _ = call("DELETE", f"completeDataSetRegistrations?ds={DS}&pe={PE}&ou={OU}")
    _, reg = call("GET", f"completeDataSetRegistrations?dataSet={DS}&period={PE}&orgUnit={OU}")
    check("DELETE /api/completeDataSetRegistrations removes it",
          200 <= status < 300 and not (reg or {}).get("completeDataSetRegistrations"), f"{status} {reg}")

    print("\n== Large imports: async")
    before = audits()
    started = time.time()
    _, answer, r = send(page, "async=true")
    job = r.get("id", "")
    check("async=true: status OK, Initiated DATAVALUE_IMPORT, a job that has not started",
          answer.get("status") == "OK" and str(answer.get("message", "")).startswith("Initiated DATAVALUE_IMPORT")
          and r.get("jobType") == "DATAVALUE_IMPORT" and r.get("jobStatus") == "NOT_STARTED"
          and r.get("relativeNotifierEndpoint") == f"/api/system/tasks/DATAVALUE_IMPORT/{job}", json.dumps(answer)[:400])
    appeared = done = None
    messages = set()
    while time.time() - started < 180 and not done:
        _, notes = call("GET", f"system/tasks/DATAVALUE_IMPORT/{job}")
        notes = [n for n in (notes or []) if isinstance(n, dict)]
        if notes and appeared is None:
            appeared = time.time() - started
        messages.update(str(n.get("message", "")) for n in notes)
        done = next((n.get("message") for n in notes if n.get("completed")), None)
        time.sleep(1)
    print(f"     the job appeared in the task list after {appeared if appeared is None else round(appeared)} s")
    check("the task ends with the page's message",
          done == "Import complete with status SUCCESS, 0 created, 2 updated, 0 deleted, 0 ignored", done)
    check("the task log shows the upsert the page quotes: Upserting group ds=BfMAe6Itzgt (2 values)",
          any("Upserting group ds=BfMAe6Itzgt (2 values)" in m for m in messages), sorted(messages))
    _, summary = call("GET", f"system/taskSummaries/DATAVALUE_IMPORT/{job}")
    check("taskSummaries returns the import summary", isinstance(summary, dict)
          and summary.get("status") == "SUCCESS" and counts(summary) == (0, 2, 0, 0), json.dumps(summary)[:300])
    added = new_audits(before, 2)
    check("audit: the cells deleted above and sent again show UPDATE, not CREATE (Part 13)",
          audit_types(added) == sorted([(FIXED_U1, "UPDATE"), (OUTREACH_U1, "UPDATE")]), audit_types(added))


if __name__ == "__main__":
    try:
        precondition()
        main()
    finally:
        cleanup()
    print("\nPart 8 on the copy: " + ("ok" if not failures else f"{failures} FAILED"))
    sys.exit(1 if failures else 0)
