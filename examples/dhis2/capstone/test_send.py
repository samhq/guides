"""Offline tests of send.py's read-back and calendar check (DHIS2 guide, Parts 13 and 14).

    python3 test_send.py

No run against the demo sends a zero (Ngelehun CHC's November cells are 3, 2, 1 and 1), so the
read-back's rule for zeros is tested here, with the server's answers replaced by fixed ones:
"sent 0, nothing stored" is a match only when the data element's zeroIsSignificant is false.
Talks to no server. Standard library only.
"""
import contextlib
import io
import os

os.environ.setdefault("DHIS2", "http://localhost:8080")   # send.py reads it on import; never called here
import send  # noqa: E402

DVS = {"dataSet": "BfMAe6Itzgt", "period": "202611", "dataValues": [
    {"dataElement": "YtbsuPPo010", "categoryOptionCombo": "Prlt0C1RF0s", "value": "3", "orgUnit": "DiszpKrYNg8"},
    {"dataElement": "YtbsuPPo010", "categoryOptionCombo": "V6L425pT3A0", "value": "0", "orgUnit": "DiszpKrYNg8"}]}
failures = 0


def outcome(fn, *args):
    """'ok' if fn returns, or the message it stops with."""
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            fn(*args)
            return "ok"
        except SystemExit as e:
            return str(e.code)


def read_back_with(zero_significant, stored):
    send.get = lambda path, **params: {"zeroIsSignificant": zero_significant}
    send.stored_values = lambda dvs: {(ou, coc): {"value": v} for (ou, coc), v in stored.items()}
    return outcome(send.read_back, DVS)


def check(name, ok, detail):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": {detail}"))


three = {("DiszpKrYNg8", "Prlt0C1RF0s"): "3"}
got = read_back_with(False, three)
check("sent 0, nothing stored, zeroIsSignificant false: a match", got == "ok", got)
got = read_back_with(True, three)
check("sent 0, nothing stored, zeroIsSignificant true: a mismatch", got.startswith("Read-back mismatch"), got)
got = read_back_with(False, {**three, ("DiszpKrYNg8", "V6L425pT3A0"): "0"})
check("sent 0, 0 stored: a match", got == "ok", got)
got = read_back_with(False, {("DiszpKrYNg8", "V6L425pT3A0"): "0"})
check("sent 3, nothing stored: a mismatch, whatever zeroIsSignificant says", got.startswith("Read-back mismatch"), got)
got = read_back_with(False, {("DiszpKrYNg8", "Prlt0C1RF0s"): "4"})
check("sent 3, 4 stored: a mismatch", got.startswith("Read-back mismatch"), got)

# The preflight stops on an instance whose system calendar is not ISO 8601, before anything else.
send.get = lambda path, **params: {"version": "2.43.3", "calendar": "ethiopian"} if path == "system/info" else {}
got = outcome(send.preflight, DVS, {})
check("preflight stops on a non-ISO 8601 calendar, before anything else", got == "1", got)

raise SystemExit(1 if failures else 0)
