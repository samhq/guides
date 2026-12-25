"""A facility's notification inbox: a tiny web server that the exchange delivers notifications to.

    python3 receiver.py riverside-clinic        (or northbrook-dh, southfield-gh, northbrook-lab)

Listens on the facility's port (setup.py routes /notify/<facility> there) and appends each
notification to out/notifications/<facility>.jsonl: the time, the path, and the resource, if
the notification carried one. A real facility system would update its worklist here.
"""
from __future__ import annotations

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from common import BIND, OUT
from setup import RECEIVERS


def main(facility: str) -> None:
    inbox = OUT / "notifications"
    inbox.mkdir(parents=True, exist_ok=True)
    path = inbox / f"{facility}.jsonl"

    class Handler(BaseHTTPRequestHandler):
        def receive(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            note = {"received": time.strftime("%Y-%m-%dT%H:%M:%S"), "method": self.command, "path": self.path,
                    "resource": json.loads(raw) if raw else None}
            with open(path, "a") as f:
                f.write(json.dumps(note) + "\n")
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_POST = do_PUT = receive

        def log_message(self, fmt, *args):
            print(f"{facility}: {self.command} {self.path}", flush=True)

    print(f"{facility}'s inbox listening on port {RECEIVERS[facility]}, writing {path.relative_to(OUT.parent)}", flush=True)
    ThreadingHTTPServer((BIND, RECEIVERS[facility]), Handler).serve_forever()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in RECEIVERS:
        sys.exit(f"usage: python3 receiver.py {{{','.join(RECEIVERS)}}}")
    main(sys.argv[1])
