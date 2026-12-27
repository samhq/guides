"""An MLLP listener that turns HL7 v2 messages into FHIR (FHIR guide, "HL7 v2 to FHIR").

    python3 v2/mllp.py [FHIR base URL] [port, default 2575]

MLLP (the Minimal Lower Layer Protocol) frames each message on a TCP connection:
a 0x0B byte, the message, then 0x1C 0x0D. The listener answers every message with an ACK:
AA when the data is stored, AE when this message could not be processed, AR when it is a kind
of message the clinic does not take (with the reason in ERR).
send() is the other side: what a hospital system does.
"""
import socket
import socketserver
import sys
import threading

import requests
import simplejson

from hl7v2 import ack, escape, parse
from to_fhir import MappingError, UnsupportedMessage, to_fhir

START, END = b"\x0b", b"\x1c\x0d"


def frame(message):
    return START + message.encode() + END


def read_frame(sock):
    """Reads one framed message from a socket, or returns None when the other side closes."""
    data = b""
    while END not in data:
        chunk = sock.recv(65536)
        if not chunk:
            return None
        data += chunk
    body = data.split(END)[0]
    return body[body.index(START) + 1:].decode()


def handle(text, fhir_base):
    """Parses, converts and stores one message; returns the ACK to send back."""
    try:
        msg = parse(text)
    except ValueError as e:
        # Without a readable MSH there is not even a control id to acknowledge.
        reason = escape(str(e), ("|", "^", "~", "\\", "&"))
        return f"MSH|^~\\&|CLINIC|RIVERSIDE|||||ACK|ERR|P|2.5.1\rMSA|AR|\rERR|||207^Application internal error^HL70357|E||||{reason}\r"
    try:
        bundle = to_fhir(msg)
        # simplejson writes Decimals exactly (5.60 stays 5.60); the json module cannot.
        r = requests.post(fhir_base, data=simplejson.dumps(bundle, use_decimal=True), timeout=120,
                          headers={"Content-Type": "application/fhir+json", "Accept": "application/fhir+json"})
        if r.status_code != 200:
            issues = r.json().get("issue", []) if r.content else []
            reason = "; ".join(i.get("diagnostics", "") for i in issues) or f"HTTP {r.status_code}"
            return ack(msg, "AE", f"FHIR server refused the data: {reason[:200]}")
        return ack(msg, "AA")
    except UnsupportedMessage as e:
        return ack(msg, "AR", str(e), error=("200", "Unsupported message type"))
    except (MappingError, ValueError, KeyError) as e:
        return ack(msg, "AE", str(e))


def serve(fhir_base, port=2575):
    """Starts the listener in a background thread; returns the server (call shutdown() to stop)."""
    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            while True:                                   # one connection can carry many messages
                text = read_frame(self.request)
                if text is None:
                    return
                self.request.sendall(frame(handle(text, fhir_base)))

    socketserver.ThreadingTCPServer.allow_reuse_address = True
    server = socketserver.ThreadingTCPServer(("localhost", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def send(message, host="localhost", port=2575):
    """Sends one message and returns the ACK, as a sending system does."""
    with socket.create_connection((host, port), timeout=120) as sock:
        sock.sendall(frame(message))
        return read_frame(sock)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/fhir"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 2575
    serve(base, port)
    print(f"Listening for HL7 v2 on port {port}, storing in {base}. Ctrl-C to stop.")
    threading.Event().wait()
