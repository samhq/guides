---
title: "Security"
description: "Protect images in transit and at rest: TLS for classic DICOM with client certificates, authentication and authorisation for DICOMweb, audit trails, and the weaknesses of AE titles. With a TLS lab in pynetdicom and Orthanc's settings."
sidebar:
  order: 15
  label: "15. Security"
---

Classic DICOM was designed for closed hospital networks. Its only "security" is the AE title, a name anyone can claim, and its traffic is unencrypted. Many hospitals still run it that way, and researchers keep finding archives on the internet that anyone can query: about 600 in a 2019 survey, and more than 3,800 in 2023, holding records of millions of patients ([sources](../sources/#security)). This part covers how to do better: TLS for classic DICOM, real authentication for DICOMweb, and audit.

## What AE titles do not do

Orthanc checks that a querying node's AE title is in its list. That stops mistakes, not attackers: any program can call itself `LEARNER` or `CT01`. Orthanc can also check the caller's IP address (`DicomCheckModalityHost`), which helps a little on a well-run network. Neither encrypts anything, and neither proves who is calling.

## TLS for classic DICOM

PS3.15 defines **secure transport connection profiles**: classic DICOM over TLS, usually on port 2762. With TLS, traffic is encrypted, the scanner can check it is talking to the real PACS, and, with **client certificates**, the PACS can check it is talking to a real scanner. That last part is what replaces trust in AE titles.

`tls.py` builds a small certificate authority, certificates for a PACS and a scanner, and a TLS-only DICOM service, then tries four connections:

```bash
python3 tls.py
```

```text
1. TLS with the scanner's certificate:       accepted, C-ECHO status 0x0000
2. TLS with no client certificate:           refused: tlsv13 alert certificate required
3. TLS with another CA's certificate:        refused: tlsv1 alert unknown ca
4. Plain TCP to the TLS port:                refused: the PACS closed the connection
```

The PACS side, in pynetdicom:

```python
server_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH, cafile=str(ca_path))
server_context.verify_mode = ssl.CERT_REQUIRED        # no certificate, no connection
server_context.minimum_version = ssl.TLSVersion.TLSv1_2
server_context.load_cert_chain(pacs_cert, pacs_key)
pacs.start_server(("localhost", 11115), block=False, ssl_context=server_context)
```

and the scanner side:

```python
context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=str(ca_path))
context.load_cert_chain(scanner_cert, scanner_key)
ae.associate("localhost", 11115, ae_title="PACS", tls_args=(context, "localhost"))
```

One detail cost a debugging session: Python 3.13 checks certificates more strictly than earlier versions, and refused the first certificates the lab made with "Missing Authority Key Identifier". Real certificate authorities add these extensions; a home-made one must add them too (`SubjectKeyIdentifier`, `AuthorityKeyIdentifier`, `KeyUsage`). Expect such surprises when you set up TLS between older and newer systems, and test before go-live.

Orthanc supports DICOM TLS with its `DicomTlsEnabled`, `DicomTlsCertificate`, `DicomTlsPrivateKey`, `DicomTlsTrustedCertificates` and `DicomTlsRemoteCertificateRequired` options, and per-modality TLS for its own outgoing connections. Many older scanners do not support TLS at all; hospitals then protect the network instead, with separate networks or VPNs for imaging devices.

## DICOMweb authentication

DICOMweb is HTTP, so it uses HTTP's security: **TLS** (HTTPS) always, and real authentication. In this guide Orthanc runs with no password (`ORTHANC__AUTHENTICATION_ENABLED: "false"`), which is only acceptable on your own computer. The simplest step up is HTTP basic authentication with Orthanc's users list:

```yaml
ORTHANC__AUTHENTICATION_ENABLED: "true"
ORTHANC__REGISTERED_USERS: '{"radiologist": "a-long-password"}'
```

Basic authentication over HTTPS is fine for a script talking to one archive. For apps and viewers used by many people, the standard answer is **OAuth 2.0 tokens**: the user signs in once, the viewer gets a short-lived bearer token, and the archive checks it on every request, with scopes saying what the token may read. The SMART-on-FHIR model ([FHIR Part 21](../../fhir/smart-app-launch/)) extends naturally to imaging, and IHE and HL7 work on profiles for it. Orthanc's **authorization plugin** asks an external service to approve each request, so access can follow a hospital's own rules (this clinician may see this study). Cloud archives use their provider's identity and access management.

Two extra concerns for web access:

- **CORS**: a web viewer on another address needs the archive to allow requests from it, and no more; never `*` on an archive with real data.
- **Links**: rendered images and WADO-URI links are easy to copy and share. Do not put tokens in URLs, where logs and browser history keep them.

## Audit

Healthcare law expects a record of who saw which patient's data. For imaging:

- **What to log**: who (user, system, AE title or certificate), what (patient, study), when, which action (store, query, retrieve, export, delete, de-identify), and from where.
- **The standard way**: DICOM's audit message format (PS3.15 annex A.5) and IHE's **ATNA** profile, which send audit events to a central audit record repository. FHIR's `AuditEvent` resource carries the same content.
- **In Orthanc**: its logs, its `/changes` feed of stored and changed resources, and Lua or Python scripts on each request, which can send audit events elsewhere.

## A checklist

- No archive reachable from the internet without TLS and authentication. Check with a port scan from outside.
- Classic DICOM: TLS with client certificates where devices support it; separate networks where they do not; the list of allowed AE titles and IP addresses kept short.
- DICOMweb: HTTPS, short-lived tokens, narrow scopes, CORS limited to known viewers.
- Default passwords changed, admin interfaces not public.
- Audit logs kept, and looked at.
- Images de-identified before they leave for research ([Part 13](../de-identification/)).
- Backups encrypted, and restore tested.

## Try it

1. Change `tls.py` so the PACS does not require a client certificate (`ssl.CERT_NONE`). Which of the four connections now succeed? What can a stranger do?
2. Turn on authentication in the example's `docker-compose.yml` (set a user as above), restart Orthanc, and run `dicomweb_lab.py`. What error do you get? Add the user to the DICOMweb client (`DICOMwebClient(url=..., session=...)` with a `requests.Session` whose `auth` is set) and run it again.
3. Look at `http://localhost:8042/changes`. What is recorded when a study arrives? What is missing for a real audit trail?
