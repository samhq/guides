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

## Run it

```bash
python3 security.py
```

```text
certificates in out/tls/: CA, server (localhost), client (northbrook-lab)
gave OpenHIM the server key and certificate
OpenHIM now trusts the exchange's CA for client certificates
northbrook-lab's certificate fingerprint (SHA-1): 05:55:5E:DD:23:77:E7:CF...
restarted OpenHIM's servers

the HTTPS port now shows: subject CN=localhost,O=Northbrook HIE, issuer Northbrook HIE test CA
the laboratory, with its certificate and no password:  HTTP 200
no certificate, no password:                           HTTP 401
Riverside, with its password over HTTPS:               HTTP 200
a client that trusts only the public CAs: refuses the connection (it does not know our CA)

OpenHIM's transaction log, newest first:
  2026-12-23T18:23:28  riverside-clinic  GET  /fhir/Organization                 -> 200 [Facility registry: read]
  2026-12-23T18:23:28  northbrook-lab    GET  /fhir/Organization                 -> 200 [Facility registry: read]
  2026-12-23T18:23:24  shr-notifier      PUT  /notify/riverside-clinic/Diagnosti -> 200 [Notifications: riverside-clinic]
  2026-12-23T18:23:22  riverside-clinic  GET  /fhir/Task/2758                    -> 200 [Shared health record]
  2026-12-23T18:23:22  northbrook-dh     PUT  /fhir/Task/2758                    -> 200 [Shared health record]
```

The laboratory got in with its certificate alone; a caller with neither certificate nor password was refused; Riverside still uses its password, now over TLS; and a client that trusts only the public CAs refused to connect, because it has never heard of the Northbrook CA. The keys are in `out/tls/`, which Git ignores. Never commit private keys, even test ones.

The last lines are OpenHIM's log again: who called what, through which channel, with what result. The refused request is not there: OpenHIM logs transactions only for clients it could identify.

## Authorisation, in three places

Knowing who is calling is half the job; deciding what they may do is the other half. The exchange decides in three places, each for what it can see:

1. **OpenHIM's channels**, by role and method: only the steward changes the facility registry; only the notifier delivers notifications; a laboratory cannot use the steward's channel. Cheap, and applied before anything else runs.
2. **The mediator**, by what the request means: a facility may register patients only under its own numbers; notifications go only to the facility that asked; the sender's identity comes from OpenHIM, never from the request. `mediator/policy.py` adds the write rules, and refuses anything they do not allow:
   - facilities write only clinical resource types, never the facility registry, AuditEvent or Provenance, whether alone or inside a Bundle;
   - a Bundle may only create and update (POST and PUT), so it cannot read or delete around the other checks;
   - a facility changes or deletes only what it wrote (a Task also by the facility that owns it, which is how the laboratory completes Riverside's order);
   - a Consent can be recorded only in the recording facility's own name, and not changed by another facility; Consents and AuditEvents cannot be deleted;
   - no operations such as `$meta-delete`, which would remove a sensitivity label.
3. **Consent**, by patient and record: what this facility may see of this patient's record ([Part 16](../consent/)).

A fourth place, outside this guide, is the facility's own system, which decides which of its users may ask the exchange for what. The exchange sees "Riverside Clinic", not the nurse at the desk. Profiles such as IHE **IUA** (Internet User Authorization) carry the user's identity and purpose to the exchange in an OAuth 2.0 token, so that the exchange can log and check them too. The [FHIR guide's security part](../../fhir/security/) describes OAuth 2.0 and SMART on FHIR, which IUA builds on.

## Audit

The exchange keeps two kinds of audit record:

- **OpenHIM's transaction log**: every request through the front door, with the client, channel, timing and result, and the mediator's orchestrations. It answers "what crossed the exchange?"
- **AuditEvent resources** in the shared record: FHIR's audit record. The mediator writes one when someone breaks the glass ([Part 16](../consent/)). Facilities cannot write, change or delete AuditEvents through the exchange. In production, keep audit in a store the facilities cannot reach at all: here it shares a server with the records, and only the network design keeps facilities away from that server. IHE's **BALP** profile (Basic Audit Log Patterns) says how to fill AuditEvent for common operations, so that audit records from different systems can be read together.

IHE's **ATNA** profile (Audit Trail and Node Authentication) is the older foundation of both ideas: every node authenticates the others with TLS certificates, and sends audit messages to an audit record repository. OpenHIM can act as such a repository, receiving audit messages over syslog.

Audit records are only useful if someone reads them. A national exchange typically lets patients see who accessed their record, and runs automatic checks for unusual patterns: one user reading hundreds of records, access at odd hours, records of colleagues or famous people.

## What the workbench leaves open

The workbench is built for learning on your own computer. These are deliberate, and each is a mistake in production:

| In the workbench | In production |
|---|---|
| plain HTTP on port 5001; OpenHIM's API with its built-in certificate until Part 15, accepted without checking; the console page over HTTP | HTTPS only, with real certificates, checked |
| the shared record and client registry published on ports 8080 and 8084 | reachable only from OpenHIM and the mediator, on a private network |
| Docker publishes ports on every network interface of your computer | bind to `localhost`, or put a firewall in front |
| MongoDB with no password (reachable only inside the exchange's network) | authentication and encryption |
| OpenHIM keeps request and response bodies on every channel | bodies only where needed, deleted after a set time |
| the notifier's password stored in each Subscription in the shared record | a token that can be rotated, or mutual TLS between the record and OpenHIM |
| one root user for everything | named users with the least access they need, and their own audit |

[Part 16](../consent/) adds the patient's own say over who sees their record.
