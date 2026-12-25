"""Five cases for a three-way merge. Run it against offline/merge.py, or against your own.

    python3 offline/test_merge.py              # the repository's merge
    python3 offline/test_merge.py my_merge     # yours, in offline/my_merge.py
"""
import importlib
import sys

merge = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "merge").merge

base = {"resourceType": "Patient", "id": "1", "meta": {"versionId": "1"},
        "telecom": [{"system": "phone", "value": "0101"}], "birthDate": "1979-03-02"}
phone_a = [{"system": "phone", "value": "0190"}]
phone_b = [{"system": "phone", "value": "0150"}]
address = [{"city": "Northbrook"}]

cases = [
    ("only the device changed the phone", {**base, "telecom": phone_a}, base),
    ("device: phone; clinic: address", {**base, "telecom": phone_a}, {**base, "address": address}),
    ("both changed the phone, differently", {**base, "telecom": phone_a}, {**base, "telecom": phone_b}),
    ("both made the same change", {**base, "telecom": phone_a}, {**base, "telecom": phone_a}),
    ("device removed the phone; clinic changed it", {k: v for k, v in base.items() if k != "telecom"},
     {**base, "telecom": phone_b}),
]
for name, mine, theirs in cases:
    merged, conflicts = merge(base, mine, theirs)
    kept = {k: merged[k] for k in ("telecom", "address") if k in merged}
    print(f"{name:<45} conflicts={conflicts} {kept}")
