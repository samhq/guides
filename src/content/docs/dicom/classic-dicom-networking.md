---
title: "Classic DICOM networking"
description: "Application entities and AE titles, associations and presentation contexts, and the DIMSE commands: C-ECHO, C-STORE, C-FIND, C-MOVE and C-GET, run against Orthanc with pynetdicom, with their statuses and pitfalls."
sidebar:
  order: 8
  label: "8. Classic DICOM networking"
---

Every scanner, PACS and diagnostic workstation speaks DICOM's own network protocol, defined in PS3.7 and PS3.8. It runs over TCP, usually on port 104 or 11112, and it is how most images still move inside hospitals. It is called **DIMSE**, after its message service, or "DIMSE networking" to tell it from DICOMweb.

## Start Orthanc

```bash
docker compose -f examples/dicom/docker-compose.yml up -d
```

:::note[In the workbench]
The `dicom` profile already runs Orthanc; skip this command.
:::

Orthanc's web interface is at `http://localhost:8042/ui/app/`, and it listens for DICOM on port 4242 with the AE title `ORTHANC`.

## Application entities and AE titles

Each DICOM node is an **application entity** (AE) with an **AE title**: a name of up to 16 characters, such as `ORTHANC`, `CT01`, `LEARNER`. To talk to a node you need three things: its host, its port, and its AE title. A PACS usually keeps a list of the nodes it will talk to, and what each may do. Orthanc's list, in the example's `docker-compose.yml`:

```yaml
ORTHANC__DICOM_MODALITIES: '{"LEARNER": ["LEARNER", "host.docker.internal", 11112], "CT01": ["CT01", "host.docker.internal", 11114]}'
```

`LEARNER` is you, running the examples. Orthanc accepts images from anyone, but answers queries and retrieves only for nodes on this list, and it needs the host and port to send images to a node.

## Associations and presentation contexts

Before any command, the two sides open an **association**. The one asking (the SCU) proposes **presentation contexts**, each a pair of:

- an **abstract syntax**: a SOP class, such as CT Image Storage or Study Root Find;
- one or more **transfer syntaxes** it can use for it.

The other side (the SCP) accepts some and rejects others. Every later message must use an accepted context. If the scanner proposes only JPEG 2000 and the PACS accepts only uncompressed data, nothing is sent, and the logs say "no presentation context". This negotiation is the most common place where two systems fail to connect.

## The commands

| Command | What it does | Who asks |
|---|---|---|
| **C-ECHO** | "are you there?" | anyone, to test a connection |
| **C-STORE** | "keep this instance" | scanners, workstations, anything sending images |
| **C-FIND** | "which studies (or series, or instances) match this?" | viewers, RIS, scanners asking for worklists |
| **C-MOVE** | "send these instances to that AE title" | viewers, routers |
| **C-GET** | "send these instances back to me, on this association" | viewers |

There are also **N-** commands, for objects managed by the SCP: N-CREATE and N-SET carry MPPS in [Part 14](../workflow-integration/); storage commitment and printing use others.

## Run them

`dimse.py` runs all five against Orthanc with **pynetdicom**. From `examples/dicom`:

```bash
python3 dimse.py
```

<!-- check-output dir=examples/dicom run="python3 -c 'import run; run.reset()' && python3 dimse.py" -->
```text
1. C-ECHO: status 0x0000
2. C-STORE: sent 49 instances, 49 stored (status 0x0000)
3. C-FIND: 2 studies for RV-1001
     20260618  RV-A0412  CT  CT CHEST WITHOUT CONTRAST  (48 instances)
     20261217  RV-A0958  CR  XR CHEST PA  (1 instances)
4. C-MOVE: final status 0x0000, 48 instances received by LEARNER
5. C-GET:  final status 0x0000, 48 instances received
```

It sends the June CT and the radiograph; the December CT goes in with DICOMweb in [Part 9](../dicomweb/). The output above is from an archive that holds none of Farah's studies yet, as when you first reach this part. Run it again after Parts 9 and 11 and the counts grow, because the archive then holds the December CT too, and a SEG and an SR in each CT study.

### C-ECHO

```python
ae = AE(ae_title="LEARNER")
ae.add_requested_context(Verification)
assoc = ae.associate("localhost", 4242, ae_title="ORTHANC")
status = assoc.send_c_echo()
assoc.release()
```

The first thing to try with any new connection. If C-ECHO fails, nothing else will work: check host, port, AE titles and firewall.

### C-STORE

```python
assoc = associate(CTImageStorage, ComputedRadiographyImageStorage)
statuses = [assoc.send_c_store(pydicom.dcmread(f)).Status for f in files]
```

One association, a context for each kind of object, then one C-STORE per instance. Status `0x0000` means stored. A status starting `0xB` is a warning (stored, but something was changed, such as a coerced value), and `0xA` or `0xC` a failure.

### C-FIND

A query is a dataset: attributes with values are **matching keys**, and empty attributes are **return keys**, "fill these in":

```python
query = Dataset()
query.QueryRetrieveLevel = "STUDY"
query.PatientID = "RV-1001"
query.StudyInstanceUID = query.StudyDate = query.StudyDescription = query.AccessionNumber = ""
query.ModalitiesInStudy = query.NumberOfStudyRelatedInstances = ""
for status, identifier in assoc.send_c_find(query, StudyRootQueryRetrieveInformationModelFind):
    if status and status.Status in (0xFF00, 0xFF01):    # pending: one match
        matches.append(identifier)
```

Each match comes back as a **pending** response (`0xFF00`), and a final `0x0000` says "that is all". Matching follows rules in PS3.4: an exact value, `*` and `?` wildcards in names (`Ahm*`), date ranges (`20260101-20261231`), and a list of UIDs.

The query has a **level** (`PATIENT`, `STUDY`, `SERIES`, `IMAGE`) and an **information model**: **Study Root** (start from studies; what most systems use) or **Patient Root** (start from patients). Queries go one level at a time: find the study, then its series, then their instances.

### C-MOVE

C-MOVE asks the PACS to send instances **to an AE title**, which can be the asker or a third system. The PACS looks up that AE title in its own list, opens a **new association** to it, and sends the instances with C-STORE. So `dimse.py` first starts a small storage service of its own on port 11112, then asks:

```python
for status, _ in assoc.send_c_move(query, "LEARNER", StudyRootQueryRetrieveInformationModelMove):
    ...
```

C-MOVE is the classic way viewers fetch images, and the classic source of trouble: the PACS must know the destination's host and port, and must be able to connect to it. Firewalls, NAT and laptops on changing networks break it.

### C-GET

C-GET sends the instances back **over the same association**, so no second connection is needed. The asker must offer to receive them: it proposes a storage context for every kind of object the study holds, and the SCP role for each (role selection negotiation). `dimse.py` proposes the four kinds in this guide's studies: CT, CR, Segmentation and Comprehensive 3D SR.

```python
role = SCP_SCU_RoleSelectionNegotiation()
role.sop_class_uid = CTImageStorage
role.scp_role = True
role.scu_role = False
```

C-GET avoids C-MOVE's network problems, but older systems often do not support it.

## The command-line tools

pynetdicom comes with command-line tools, like the classic ones from DCMTK (`echoscu`, `storescu`, `findscu`, `movescu`, `getscu`, and `storescp` to receive):

```bash
python3 -m pynetdicom echoscu localhost 4242 -aec ORTHANC -aet LEARNER -v
```

<!-- check-output dir=examples/dicom run="python3 -m pynetdicom echoscu localhost 4242 -aec ORTHANC -aet LEARNER -v" -->
```text
I: Requesting Association
I: Association Accepted
I: Sending Echo Request: MsgID 1
I: Received Echo Response (Status: 0x0000 - Success)
I: Releasing Association
```

```bash
python3 -m pynetdicom findscu localhost 4242 -aec ORTHANC -aet LEARNER -S \
  -k QueryRetrieveLevel=STUDY -k PatientID=RV-1001 -k StudyDescription= -k AccessionNumber=
```

```text
I: Find SCP Response: 2 - 0xFF00 (Pending)
I:
I: # Response Identifier
I: (0008,0005) CS [ISO_IR 192]                             # 1 SpecificCharacterSet
I: (0008,0050) SH [RV-A0957]                               # 1 AccessionNumber
I: (0008,0052) CS [STUDY]                                  # 1 QueryRetrieveLevel
I: (0008,0054) AE [ORTHANC]                                # 1 RetrieveAETitle
I: (0008,1030) LO [CT CHEST WITHOUT CONTRAST]              # 1 StudyDescription
I: (0010,0020) LO [RV-1001]                                # 1 PatientID
...
I: Find SCP Result: 0x0000 (Success)
```

(Run after Part 9, the December CT is there too. CI does not compare this output, which depends on which parts you have run.) `SpecificCharacterSet` is `ISO_IR 192`, UTF-8, because the workbench sets Orthanc's `DefaultEncoding` to `Utf8`. Orthanc answers C-FIND and worklist queries in its own default character set, not in the stored files', and its default is Latin-1 (`ISO_IR 100`): without that setting, a name in Bangla, Arabic or Thai would be damaged in every query answer even though the files hold it correctly ([Part 5](../data-elements/#character-sets)). These tools, or DCMTK's, are what you reach for when connecting real systems: the `-d` option prints every message, which usually shows what went wrong.

## Common problems

| Symptom | Usual cause |
|---|---|
| association rejected | wrong called AE title, or the SCP does not know your AE title |
| "no presentation context" | no shared SOP class or transfer syntax ([Part 6](../iods-modules-and-sop-classes/#conformance-statements)) |
| C-FIND returns nothing | the SCP does not allow queries from your AE title; or a matching key is wrong (`PatientID` with a space) |
| C-MOVE succeeds with 0 instances, or fails | the destination AE title is unknown to the PACS, or the PACS cannot connect to it |
| stores work, but images are "lost" | identifiers wrong: a new patient ID, a reused UID ([Part 4](../patients-studies-series-instances/#when-identifiers-go-wrong)) |
| C-GET fails (`0xC000`, or `0xA702`) with some instances not sent | the study holds SOP classes the requester did not propose storage contexts for: C-GET returns instances on the same association, which needs a context for every kind of object. Take the SEG and SR contexts out of `dimse.py`, and once Part 11 has added a SEG and an SR to the June study, its C-GET fails |

Queries have more options than the lab uses. **Extended negotiation**, agreed when the association opens, can switch on relational queries (search for series without naming the study), fuzzy name matching, and adjustment of dates and times to the query's time zone (`TimezoneOffsetFromUTC`). A C-FIND or C-MOVE can be stopped half-way with **C-CANCEL**. Where patient IDs come from more than one source, add `IssuerOfPatientID` to the query, or `RV-1001` from two hospitals means two people found as one ([Part 4](../patients-studies-series-instances/)).

## Things to try

1. Run `LEARNER_AET=NOBODY python3 dimse.py`, which calls Orthanc as an AE title it does not know. Which steps still work, and why?

   <details><summary>What you should see</summary>

   C-ECHO and C-STORE work (status 0x0000, 49 stored); C-FIND finds 0 studies, and the script skips C-MOVE and C-GET because there is nothing to fetch. Orthanc accepts echoes and stores from any AE title by default, but answers queries and retrievals only for AE titles in its `DicomModalities` list. An empty C-FIND is not an error, so a misconfigured node looks like an empty archive.

   </details>

2. Use `findscu` to find the series of the June study: `-k QueryRetrieveLevel=SERIES -k StudyInstanceUID=<the June UID> -k Modality= -k SeriesDescription=`.

   <details><summary>What you should see</summary>

   One series, `CT`, `Axial 5 mm` (after Part 11, also a SEG and an SR series). Get the June UID from `dimse.py`'s C-FIND, or from QIDO-RS in Part 9.

   </details>

3. Write a query for studies from the second half of 2026: `-k QueryRetrieveLevel=STUDY -k StudyDate=20260701-20261231 -k AccessionNumber=`.

   <details><summary>What you should see</summary>

   The December studies: RV-A0958 (the radiograph), and RV-A0957 once the December CT has been stored (Part 9). The June study, RV-A0412, is not returned. A range is written `from-to`; `20260701-` alone means from that day on.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page. PS3.4 (query/retrieve) and PS3.7 (DIMSE).
- [pynetdicom](https://pydicom.github.io/pynetdicom/stable/) 3.0.4 documentation and its `findscu` application.
- [Orthanc Book](https://orthanc.uclouvain.be/book/): the REST API and the plugins this page uses.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.
