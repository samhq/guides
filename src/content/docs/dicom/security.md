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

PS3.15 Annex B defines **secure transport connection profiles**: classic DICOM over TLS, usually on port 2762. Conformance statements name them, so you need the names to tell whether two systems can talk securely. The current ones follow the IETF's TLS advice, BCP 195: the **BCP 195 RFC 8996, 9325 TLS Secure Transport Connection Profile** (B.12) requires TLS 1.2, prefers TLS 1.3, and forbids the old versions RFC 8996 retired; a "Modified" variant (B.13) adds stricter cipher rules. Older profiles, such as the Basic TLS and the Non-Downgrading BCP 195 profiles, have been retired, but older products still cite them. TLS 1.2 is the floor, as the lab sets. With TLS, traffic is encrypted, the scanner can check it is talking to the real PACS, and, with **client certificates**, the PACS can check it is talking to a real scanner. That last part is what replaces trust in AE titles.

`tls.py` builds a small certificate authority, certificates for a PACS and a scanner, and a TLS-only DICOM service, then tries four connections. From `examples/dicom`:

```bash
python3 tls.py
```

<!-- check-output dir=examples/dicom run="python3 tls.py" -->
```text
1. TLS with the scanner's certificate:       accepted, C-ECHO status 0x0000
2. TLS with no client certificate:           refused: tlsv13 alert certificate required
3. TLS with another CA's certificate:        refused: tlsv1 alert unknown ca
4. Plain TCP to the TLS port:                refused: the PACS closed the connection
```

It writes the certificates and their **private keys**, unencrypted, to `out/tls/`, and makes new ones on every run. They are test keys for this lab only: the folder is not committed (`out/` is in `.gitignore`), and you can delete it when you are done.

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

One detail: Python 3.13 and later check certificates more strictly than earlier versions (the workbench's Python 3.12 does not, but your computer's may), and refuse a certificate without the right extensions with "Missing Authority Key Identifier". Real certificate authorities add these extensions; a home-made one must add them too (`SubjectKeyIdentifier`, `AuthorityKeyIdentifier`, `KeyUsage`), as `tls.py` does. Expect such surprises when you set up TLS between older and newer systems, and test before go-live.

### What this example does not do

- **Protect the PACS in the lab.** The TLS service is a small pynetdicom server inside `tls.py`; the lab's Orthanc still speaks classic DICOM without TLS, on a port published on `127.0.0.1` only.
- **Revoke certificates.** There is no revocation list or OCSP: a stolen scanner key works until its certificate expires (here after 30 days).
- **Protect the keys.** Private keys are written to disk unencrypted, and the certificate authority's own key exists only in memory while the script runs, so the lab cannot issue more certificates later.
- **Tie a certificate to an AE title.** Any certificate the CA signed is accepted, whatever AE title the caller then claims; a real PACS also checks that the certificate belongs to that device.
- **Follow a whole profile.** It sets TLS 1.2 as the minimum and leaves the cipher suites to Python's defaults; it does not check the cipher rules of the B.12 or B.13 profiles.

Orthanc supports DICOM TLS with its `DicomTlsEnabled`, `DicomTlsCertificate`, `DicomTlsPrivateKey`, `DicomTlsTrustedCertificates` and `DicomTlsRemoteCertificateRequired` options, and per-modality TLS for its own outgoing connections. Many older scanners do not support TLS at all; hospitals then protect the network instead, with separate networks or VPNs for imaging devices.

## DICOMweb authentication

DICOMweb is HTTP, so it uses HTTP's security: **TLS** (HTTPS) always, and real authentication. In this guide Orthanc runs with no password (`ORTHANC__AUTHENTICATION_ENABLED: "false"`), which is only acceptable on your own computer. That is also why every port in the Compose files is published on `127.0.0.1` only (`"127.0.0.1:8042:8042"`): Docker would otherwise publish it on every network interface, and anyone on the same Wi-Fi could read, store and delete images through Orthanc's API. The simplest step up is HTTP basic authentication with Orthanc's users list. Keep the password out of the Compose file, which is usually committed: put it in a `.env` file beside it, which Compose reads by itself and the repository's `.gitignore` already lists, and refer to it:

```yaml
ORTHANC__AUTHENTICATION_ENABLED: "true"
ORTHANC__REGISTERED_USERS: '{"radiologist": "${ORTHANC_PASSWORD}"}'   # ORTHANC_PASSWORD=... in .env
```

Basic authentication over HTTPS is fine for a script talking to one archive. For apps and viewers used by many people, the standard answer is **OAuth 2.0 tokens**: the user signs in once, the viewer gets a short-lived bearer token, and the archive checks it on every request, with scopes saying what the token may read. The SMART-on-FHIR model ([FHIR Part 22](../../fhir/smart-app-launch/)) extends naturally to imaging, and IHE and HL7 work on profiles for it. Orthanc's **authorization plugin** asks an external service to approve each request, so access can follow a hospital's own rules (this clinician may see this study). Cloud archives use their provider's identity and access management.

Two extra concerns for web access:

- **CORS**: a web viewer on another address needs the archive to allow requests from it, and no more; never `*` on an archive with real data.
- **Links**: rendered images and WADO-URI links are easy to copy and share. Do not put tokens in URLs, where logs and browser history keep them.

## Audit

Healthcare law expects a record of who saw which patient's data. For imaging:

- **What to log**: who (user, system, AE title or certificate), what (patient, study), when, which action (store, query, retrieve, export, delete, de-identify), and from where.
- **The standard way**: DICOM's audit message format (PS3.15 annex A.5) and IHE's **ATNA** profile, which send audit events to a central audit record repository. FHIR's `AuditEvent` resource carries the same content.
- **In Orthanc**: its logs, its `/changes` feed of stored and changed resources, and Lua or Python scripts on each request, which can send audit events elsewhere. The [FHIR guide's consent and provenance part](../../fhir/consent-and-provenance/) shows `AuditEvent`, and the [HIE guide's security part](../../hie/security/) an exchange-wide audit log.

## Files are untrusted input

A DICOM file starts with a 128-byte **preamble** that DICOM leaves free ([Part 3](../your-first-dicom-file/)), so that a file can be valid in two formats at once (TIFF and DICOM, for whole-slide images). The same freedom lets the preamble hold the header of an executable: in 2019 a researcher showed "PE/DICOM" files that open as images in a viewer and run as Windows programs if renamed `.exe` (CVE-2019-11687), and Linux versions followed. Anti-malware tools in hospitals often skip medical images. Treat DICOM from CDs, USB sticks, uploads and other organisations as untrusted: scan it, never execute it, and when you re-save files, write a preamble of zeros.

## A checklist

- No archive reachable from the internet without TLS and authentication. Check with a port scan from outside. Locally, publish ports on `127.0.0.1` only.
- Classic DICOM: TLS with client certificates where devices support it; separate networks where they do not; the list of allowed AE titles and IP addresses kept short.
- DICOMweb: HTTPS, short-lived tokens, narrow scopes, CORS limited to known viewers.
- Default passwords changed, admin interfaces not public.
- Audit logs kept, and looked at.
- Images de-identified before they leave for research ([Part 13](../de-identification/)).
- Backups encrypted, and restore tested.

## Things to try

1. Change `tls.py` so the PACS does not require a client certificate (`server_context.verify_mode = ssl.CERT_NONE`). Which of the four connections now succeed? What can a stranger do? Undo the change afterwards.

   <details><summary>What you should see</summary>

   The first three succeed: with the scanner's certificate, with none, and with another CA's, because the PACS no longer checks who is calling. Only plain TCP still fails. The traffic is encrypted, but anyone who can reach the port can store and query, exactly as with AE titles alone.

   </details>

2. Turn on authentication for Orthanc, run `dicomweb_lab.py`, then give the client the user. In the workbench, Orthanc is defined in `workbench/compose.yaml` (service `orthanc`); outside it, in `examples/dicom/docker-compose.yml`. Set `ORTHANC__AUTHENTICATION_ENABLED: "true"` and a user as above, with the password in a `.env` file beside the Compose file, restart only Orthanc (`docker compose --profile dicom up -d orthanc` in `workbench`), and undo the change before the next part. Restarting Orthanc keeps what it has stored: its database is on a Docker volume in both setups.

   <details><summary>What you should see</summary>

   `dicomweb_lab.py` fails at the first request with `401 Client Error: Unauthorized`. Every request in it goes through one `requests.Session()`, the one it passes as `DICOMwebClient(url=..., session=session)`, so one line after `session = requests.Session()` gives them all the user: `session.auth = ("radiologist", os.environ["ORTHANC_PASSWORD"])`, with `import os` at the top, run as `ORTHANC_PASSWORD=... python3 dicomweb_lab.py`. Then it works again, with the same output. Until you undo the change, `run.py` and every other lab fail with 401 too. Undo the edit with `git checkout examples/dicom/dicomweb_lab.py`, and delete the `.env` file.

   </details>

3. Look at `http://localhost:8042/changes`. What is recorded when a study arrives? What is missing for a real audit trail?

   <details><summary>What you should see</summary>

   A sequence of changes such as `NewInstance`, `NewSeries`, `NewStudy`, `NewPatient` and, later, `StableStudy`, each with a sequence number, the resource id and a date. Missing: who did it (user or AE title), from where, what was read (queries and retrievals are not changes), and why. Deletions are missing too: in the guide's run, deleting a study through the REST API left no record in `/changes`.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page. PS3.15 Annexes A (audit) and B (secure transport connection profiles); the Annex B profile names, and which are retired, rechecked in PS3.15 2026e on 26 December 2026.
- NVD, [CVE-2019-11687](https://nvd.nist.gov/vuln/detail/CVE-2019-11687), the DICOM preamble and executable polyglots.
- Python, [`ssl` module](https://docs.python.org/3/library/ssl.html); Orthanc Book, DICOM TLS and the authorization plugin.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.
