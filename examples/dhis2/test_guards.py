"""Offline test: every DHIS2 example script that changes a server refuses one that is not yours.

    python3 test_guards.py

Runs each script against a host it must refuse and checks that it stops at once, with its
refusal message. The public demo's own host name is used only for scripts whose guard names it,
and then with every proxy pointed at a closed local port, so that a broken guard fails here
instead of reaching the demo. Other scripts get a host under .invalid, which never resolves.
Talks to no server. Standard library only.
"""
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEMO = "https://play.im.dhis2.org/stable-2-43-3"
NOWHERE = "http://dhis2-copy.invalid:8080"
DEAD_PROXY = "http://127.0.0.1:9"
CASES = [
    # (what, folder, command, extra environment, text the refusal must contain)
    ("prepare.py, a host that is not localhost", "demo", ["prepare.py", NOWHERE], {}, "is not on this computer"),
    ("setup.py, a host that is not localhost", "setup", ["setup.py", NOWHERE], {}, "is not on this computer"),
    ("setup.py, the public demo without --validate-only", "setup", ["setup.py", DEMO], {}, "is not on this computer"),
    ("integration_user.py, the public demo", "setup", ["integration_user.py", DEMO], {}, "only on a DHIS2 of your own"),
    ("part8_on_copy.py, a host that is not localhost", "demo", ["part8_on_copy.py", NOWHERE], {}, "your own copy of the demo"),
    ("capstone_on_copy.py, a host that is not localhost", "demo", ["capstone_on_copy.py", NOWHERE], {}, "your own copy of the demo"),
    ("send.py --send, the public demo", "capstone", ["send.py", "expected/dvs-202611.json", "--send"],
     {"DHIS2": DEMO, "AUTH": "admin:district"}, "is the shared public demo"),
    ("send.py --delete, the public demo", "capstone", ["send.py", "expected/dvs-202611.json", "--delete"],
     {"DHIS2": DEMO, "AUTH": "admin:district"}, "is the shared public demo"),
]

failures = 0
for what, folder, command, extra, refusal in CASES:
    env = {k: v for k, v in os.environ.items() if k.lower() not in ("no_proxy", "http_proxy", "https_proxy")}
    env.update(extra, HTTP_PROXY=DEAD_PROXY, HTTPS_PROXY=DEAD_PROXY, http_proxy=DEAD_PROXY, https_proxy=DEAD_PROXY)
    try:
        run = subprocess.run([sys.executable, *command], cwd=HERE / folder, env=env,
                             capture_output=True, text=True, timeout=30)
        out = run.stdout + run.stderr
        ok = run.returncode != 0 and refusal in out
    except subprocess.TimeoutExpired:
        ok, out = False, "(still running after 30 seconds: no refusal)"
    failures += not ok
    if ok:
        print(f"ok   {what}: refused")
    else:
        print(f"FAIL {what}\n     {out.strip()[:300]}")
sys.exit(1 if failures else 0)
