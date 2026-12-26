---
title: "Security"
description: "Defend the exchange: what it must protect against, TLS with the exchange's own certificate, clients that sign in with certificates (mutual TLS), authorisation at the front door and in the mediator, audit, and what the workbench leaves open on purpose."
sidebar:
  order: 15
  label: "15. Security"
---

An exchange concentrates risk. It holds, or can reach, the clinical records of a whole district, and every facility's system can talk to it. A weakness in one place exposes everything. This part goes through the defences, sets up two of them in the workbench, and lists what the workbench leaves open so that you can learn, and a real exchange must close.

## What to defend against

| Threat | Example | Defence |
|---|---|---|
| Eavesdropping | someone on the hospital's network reads results going to the exchange | TLS on every connection |
| Impersonation | a program claims to be Riverside Clinic | client authentication: passwords over TLS, certificates, tokens |
| Overreach by a real client | the laboratory reads psychiatric notes it has no need for | authorisation: channel roles, per-patient rules, consent ([Part 16](../consent/)) |
| Going around the front door | a script calls the shared record's FHIR server directly | network design: services behind the interoperability layer are unreachable from outside |
| Hiding what happened | someone reads a record and nobody can tell | audit: a log of every access, kept where its subjects cannot edit it |
| The exchange's own staff | a support engineer browses records in the transaction log | least privilege, short retention of bodies, audit of the auditors |
| Not being there | the exchange is down when the emergency department needs it | redundancy, monitoring, tested restores ([Part 18](../in-production/)) |

## TLS with the exchange's own certificate

OpenHIM's HTTPS front door is on port 5443. Out of the box it presents a certificate that every OpenHIM installation shares, issued to `localhost` by "OpenHIM Default Certificate", whose private key ships, the same, with every copy of OpenHIM. Anyone can impersonate it. The first thing a real exchange does is replace it.

`security.py` does that with a small **certificate authority** (CA) of the exchange's own, made with Python's `cryptography` library:

1. a CA certificate, "Northbrook HIE test CA";
2. a server certificate for `localhost`, signed by the CA;
3. a client certificate for the district laboratory, `northbrook-lab`, also signed by the CA.

It gives OpenHIM the server key and certificate through its API (`POST /keystore/key` and `POST /keystore/cert`; OpenHIM's API then presents the new certificate too), adds the CA to the list OpenHIM trusts for client certificates (`POST /keystore/ca/cert`), and asks OpenHIM to restart its servers (`POST /restart`). Two practical details: OpenHIM accepts **RSA** keys only (it checks that key and certificate match with an RSA-specific command), and its restart takes a few seconds, so the script waits until the port shows the new certificate.

In a real exchange the server certificate comes from a CA that facilities already trust, public or national. The client certificates come from a CA that the exchange, or the ministry, runs for the purpose.

## Clients with certificates

A password can be copied from a configuration file and used anywhere. A certificate's private key can be kept on one machine, ideally in hardware. With **mutual TLS**, the client presents its certificate during the TLS handshake, and OpenHIM identifies the client by the certificate's fingerprint:

```python
fingerprint = lab_cert.fingerprint(hashes.SHA1()).hex(":").upper()
s.put(f"{HIM_API}/clients/{lab['_id']}", json={"certFingerprint": fingerprint})
```

No password travels at all. The client side is one argument to `requests`:

```python
web.get(url, verify="out/tls/ca.pem", cert=("out/tls/northbrook-lab.pem", "out/tls/northbrook-lab-key.pem"))
```

`verify` is the other half: the laboratory checks the exchange's certificate against the exchange's CA, so it knows it is talking to the real exchange.

OpenHIM identifies a client by its certificate's fingerprint, not by checking a revocation list: it does not consult a CRL or OCSP. To revoke a client's certificate, delete or change the fingerprint on the client in OpenHIM, and if the certificate's key may have leaked, stop trusting that CA for clients until it has reissued its certificates.

## Run it

```bash
python3 security.py
```

<!-- check-output dir=examples/hie run="python3 security.py" mask="gave OpenHIM|OpenHIM already has" mask="OpenHIM (now|already) trusts" mask="restarted OpenHIM.s servers|nothing changed, so OpenHIM.s servers keep running" mask="[0-9A-F]{2}(:[0-9A-F]{2}){7}" mask="\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}" -->
```text
certificates in out/tls/: CA, server (localhost), client (northbrook-lab)
gave OpenHIM the server key and certificate
OpenHIM now trusts the exchange's CA for client certificates
northbrook-lab's certificate fingerprint (SHA-1): 00:97:DA:85:B4:49:B8:E5...
restarted OpenHIM's servers

the HTTPS port now shows: subject CN=localhost,O=Northbrook HIE, issuer Northbrook HIE test CA
the laboratory, with its certificate and no password:  HTTP 200
no certificate, no password:                           HTTP 401
Riverside, with its password over HTTPS:               HTTP 200
a client that trusts only the public CAs: refuses the connection (it does not know our CA)

OpenHIM's transaction log, newest first:
  2026-12-25T18:22:51  riverside-clinic  GET  /fhir/Organization                 -> 200 [Facility registry: read]
  2026-12-25T18:22:51  northbrook-lab    GET  /fhir/Organization                 -> 200 [Facility registry: read]
```

The laboratory got in with its certificate alone; a caller with neither certificate nor password was refused; Riverside still uses its password, now over TLS; and a client that trusts only the public CAs refused to connect, because it has never heard of the Northbrook CA. The keys are in `out/tls/`, which Git ignores. Never commit private keys, even test ones.

The last lines are OpenHIM's log again, the script's own two requests: who called what, through which channel, with what result. The refused request is not there: OpenHIM logs transactions only for clients it could identify. Run again, the script keeps the certificates in `out/tls/`, finds that OpenHIM already has them and already trusts the CA, and does not restart it; the fingerprint and the times differ on your run.

## Authorisation, in three places

Knowing who is calling is half the job; deciding what they may do is the other half. The exchange decides in three places, each for what it can see:

1. **OpenHIM's channels**, by role and method: only the steward changes the facility registry; only the notifier delivers notifications; a laboratory cannot use the steward's channel. Cheap, and applied before anything else runs.
2. **The mediator**, by what the request means: a facility may register patients only under its own numbers, with no identifier but its own number and the national ID; notifications go only to the facility that asked, carry no data, and are about one patient's clinical records; the sender's identity comes from OpenHIM, never from the request. `mediator/policy.py` adds the rules below, and refuses anything they do not allow:
   - facilities write only clinical resource types, never the facility registry, AuditEvent or Provenance, whether alone or inside a Bundle;
   - a Bundle may only create and update (POST and PUT), so it cannot read or delete around the other checks;
   - a facility changes or deletes only what it wrote (a Task also by the facility that owns it, which is how the laboratory completes Riverside's order; the Task's writer stays its source, even when the update comes inside a Bundle);
   - a Consent can be recorded only in the recording facility's own name (its facility code), only for a patient that facility has registered, and not changed by another facility; Consents and AuditEvents cannot be deleted;
   - no operations such as `$meta-delete`, which would remove a sensitivity label;
   - reads of the facility registry pass only searches that stay inside it: no `_revinclude`, no `_has`, and chains and `_include` only between registry resources (the [glossary](../glossary/) explains them; [Part 16](../consent/#trying-to-get-around-it) shows why);
   - reads and writes have only the shapes the labs and exercises use, listed in [Part 16](../consent/#what-the-exchange-forwards): a conditional write names exactly one identifier, a `POST .../_search` cannot read around the read checks, and a conditional create in a Bundle may match only the sender's own records.
3. **Consent**, by patient and record: what this facility may see of this patient's record ([Part 16](../consent/)).

A fourth place is the facility's own system, which decides which of its users may ask the exchange for what. On its own, the exchange sees "Riverside Clinic", not the nurse at the desk. Profiles such as IHE **IUA** (Internet User Authorization) carry the user's identity, role and purpose to the exchange in an OAuth 2.0 token, so that the exchange can log and check them too. [Part 16](../consent/#who-is-asking-signed-user-tokens) adds a simplified version, and uses it to decide who may break the glass. The [FHIR guide's security part](../../fhir/security/) describes OAuth 2.0, and its [SMART App Launch part](../../fhir/smart-app-launch/) runs the token flow IUA builds on.

## Audit

The exchange keeps two kinds of audit record:

- **OpenHIM's transaction log**: every request through the front door, with the client, channel, timing and result, and the mediator's orchestrations. It answers "what crossed the exchange?"
- **AuditEvent resources** in the shared record: FHIR's audit record. The mediator writes one when someone breaks the glass ([Part 16](../consent/)). Facilities cannot write, change or delete AuditEvents through the exchange. In production, keep audit in a store the facilities cannot reach at all: here it shares a server with the records, and only the network design keeps facilities away from that server. IHE's **BALP** profile (Basic Audit Log Patterns) says how to fill AuditEvent for common operations, so that audit records from different systems can be read together.

IHE's **ATNA** profile (Audit Trail and Node Authentication) is the older foundation of both ideas: every node authenticates the others with TLS certificates, and sends audit messages to an audit record repository. OpenHIM can act as such a repository, receiving audit messages over **syslog** (the standard way programs send log lines to a log server). Imaging systems audit the same way; the DICOM guide's [security part](../../dicom/security/#audit) covers what a PACS logs.

Audit records are only useful if someone reads them. A national exchange typically lets patients see who accessed their record, and runs automatic checks for unusual patterns: one user reading hundreds of records, access at odd hours, records of colleagues or famous people.

## What the workbench leaves open

The workbench is built for learning on your own computer. These are deliberate, and each is a mistake in production:

| In the workbench | In production |
|---|---|
| plain HTTP on port 5001; OpenHIM's API with its built-in certificate until Part 15, accepted without checking; the console page over HTTP | HTTPS only, with real certificates, checked |
| the shared record and client registry published on ports 8080 and 8084 | reachable only from OpenHIM and the mediator, on a private network |
| every port is published on `127.0.0.1` only, so only your own computer reaches them; without the workbench, the mediator and the inboxes listen on every interface, so that OpenHIM in Docker can reach them | in production, services listen only where their callers are, behind a firewall; the mediator, which believes OpenHIM's `X-OpenHIM-ClientID` header, must be reachable from OpenHIM alone |
| MongoDB with no password (reachable only inside the exchange's network) | authentication and encryption |
| OpenHIM keeps request and response bodies on every channel | bodies only where needed, deleted after a set time |
| the notifier's password stored in each Subscription in the shared record | a token that can be rotated, or mutual TLS between the record and OpenHIM |
| OpenHIM's log keeps each request's headers as sent, with each facility's password (`Authorization`) and user tokens (`X-User-Token`); the mediator removes credentials from the calls it logs (its orchestrations), such as the notifier's password in a Subscription | no credentials in any log: a client with a certificate ([above](#clients-with-certificates)) has no password to log; check what each component records, and limit who may read the log |
| one root user for everything | named users with the least access they need, and their own audit |

[Part 16](../consent/) adds the patient's own say over who sees their record.

## Things to try

1. Look at the server certificate the exchange now presents, then at the result of checking it, with the exchange's CA and without it. From `examples/hie`:

   ```bash
   openssl s_client -connect localhost:5443 -CAfile out/tls/ca.pem </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates
   openssl s_client -connect localhost:5443 -CAfile out/tls/ca.pem </dev/null 2>/dev/null | grep -m1 "Verify return code"
   openssl s_client -connect localhost:5443 </dev/null 2>/dev/null | grep -m1 "Verify return code"
   ```

   How long is the certificate valid, and what does `Verify return code` say each time? (`grep -m1` keeps the first such line: `openssl` repeats it for each session ticket the server sends, and how many it prints varies.)

   <details><summary>What you should see</summary>

   <!-- check-output dir=examples/hie run="python3 exercises.py security 1" mask="not(Before|After)=.*" -->
   ```text
subject=O = Northbrook HIE, CN = localhost
issuer=O = Northbrook HIE, CN = Northbrook HIE test CA
notBefore=Dec 25 02:02:07 2026 GMT
notAfter=Mar 29 02:07:07 2029 GMT
Verify return code: 0 (ok)
Verify return code: 19 (self-signed certificate in certificate chain)
```

The dates are from our run; yours depend on when `security.py` first made the certificates in `out/tls/` (it keeps them on later runs). The server certificate is valid for 825 days from then (the CA for ten years). With `-CAfile` the check says `0 (ok)`. Without it, `19 (self-signed certificate in certificate chain)`: your system does not know the Northbrook CA, exactly like the client in the lab that trusts only the public CAs. Public CAs now issue server certificates for much shorter periods than 825 days, and an exchange should renew its own as often, automatically.

   </details>

2. Revoke the laboratory's certificate the way OpenHIM allows: remove its fingerprint (`admin().put(f"{HIM_API}/clients/{lab_id}", json={"certFingerprint": ""})`), then try the certificate-only request from `security.py`. Run `security.py` again to put things back.

   <details><summary>What you should see</summary>

   Removing the fingerprint answers `200` ("Successfully updated client."), and the laboratory's next request with its certificate and no password gets `401`: OpenHIM can no longer tie the certificate to a client. The TLS handshake itself still succeeds, because OpenHIM still trusts the CA that signed the certificate; only the client lookup fails. Running `security.py` again makes no new certificates: it keeps the ones in `out/tls/` (their files are unchanged), says that OpenHIM already has the server certificate and trusts the CA, and puts the laboratory's fingerprint back on its client. The laboratory gets `200` again, in the script's own output and on a second try of the certificate-only request. To issue the laboratory a new certificate, delete its two files in `out/tls/` first.

   </details>

3. Write a few lines that read the last ten transactions from OpenHIM's log and print, for each, the client, the method, the path and the response status: the audit question "who asked for what?".

   <details><summary>What you should see</summary>

   For example:

```python
from common import HIM_API, admin

s = admin()
names = {c["_id"]: c["clientID"] for c in s.get(f"{HIM_API}/clients").json()}
for t in s.get(f"{HIM_API}/transactions", params={"filterLimit": 10}).json():
    print(t["request"]["timestamp"][:19], f"{names.get(t.get('clientID'), '?'):16}", t["request"]["method"],
          t["request"]["path"][:40], t.get("response", {}).get("status"))
```

<!-- check-output dir=examples/hie run="python3 exercises.py security 3" mask="^\d{4}-\d{2}-\d{2}T.*$" -->
```text
2026-12-25T18:11:01 northbrook-lab   GET /fhir/Task 200
2026-12-25T18:11:01 northbrook-lab   GET /fhir/Organization 200
2026-12-25T18:11:00 riverside-clinic POST /fhir 200
...
```

Newest first. The log stores the client's internal `_id`, so the script maps it to the name. Times and ids differ on your run. This answers "which system asked for what"; "which person" needs the user token of [Part 16](../consent/#who-is-asking-signed-user-tokens).

   </details>

## Sources

- OpenHIM, [documentation](https://openhim.org/docs/introduction/about) (keystore, client certificates, the transaction log), checked 24 December 2026.
- IHE ITI, [ATNA](https://profiles.ihe.net/ITI/TF/Volume1/ch-9.html), [BALP 1.1.4](https://profiles.ihe.net/ITI/BALP/) and [IUA](https://profiles.ihe.net/ITI/IUA/), checked 24 December 2026.
- [pyca/cryptography](https://cryptography.io/) 51.0.1, for the certificates.
- The guide's own runs of `examples/hie/security.py`, 25 December 2026.
