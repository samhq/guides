---
title: "DICOM and FHIR"
description: "Describe imaging to the rest of the health record: ImagingStudy, Endpoint, ServiceRequest, DiagnosticReport and Observation, built from DICOMweb and linked by UIDs and accession numbers. Plus ImagingSelection, and where the images themselves stay."
sidebar:
  order: 12
  label: "12. DICOM and FHIR"
---

The images live in the PACS, in DICOM. The rest of the health record (orders, problems, reports, the clinician's view of the patient) increasingly lives in FHIR. This part connects the two: it describes Farah's studies in FHIR, from what DICOMweb says about them, so that an app using FHIR can find her imaging and open it.

The rule is simple: **FHIR describes and points; DICOM holds.** No pixels go into FHIR.

## The resources

| FHIR resource | Says | Linked to DICOM by |
|---|---|---|
| `ImagingStudy` | this patient had this study, with these series and instances | the Study, Series and SOP Instance UIDs |
| `Endpoint` | the images can be fetched here, with DICOMweb | its address: the DICOMweb root |
| `ServiceRequest` | the order | the accession number |
| `DiagnosticReport` | the radiologist's report | the ImagingStudy it reports on |
| `Observation` | a finding, and each of its measurements | part of the ImagingStudy |
| `ImagingSelection` (FHIR R5) | particular images or regions: key images, a measured area | instance UIDs, frames, coordinates |

The [FHIR guide](../../fhir/) explains resources, references and transactions, and the site's [FHIR for the other guides](../../fhir-primer/) sums up what the other guides use; here we use them. The FHIR server, and everything on this page, is **FHIR R4** (4.0.1); ImagingSelection exists only from R5, and the notes at the end of the page say what changes there.

:::note[FHIR you need for this page]
- A **resource** is one record: a Patient, an ImagingStudy. It has an `id` on the server, and other resources point at it with a **reference**, such as `"subject": {"reference": "Patient/1000"}`.
- An **identifier** is a business id with the system that issued it: `{"system": "http://riverside-clinic.example/mrn", "value": "RV-1001"}`. Searches use the form `system|value`.
- A **code** is written as a `coding`: the code system, the code and its display, such as `{"system": "http://snomed.info/sct", "code": "27925004", "display": "Nodule"}`. A `CodeableConcept`, such as an Observation's `code` or `category`, holds a list of codings (`"coding": [...]`) and optionally a `text`.
- A **transaction** is a Bundle of requests the server carries out all together or not at all. Inside it, a new resource can be referred to before it has an id, with a temporary `urn:uuid:` address that the server replaces.
- A **conditional update** (`PUT ResourceType?identifier=...`) updates the resource that matches the search, or creates it if none does. Running the lab twice therefore updates instead of duplicating.
- A **chained search**, such as `ImagingStudy?patient.identifier=...|RV-1001`, searches on an element of the referenced resource.
- `Cache-Control: no-cache` on a search asks this FHIR server not to answer from its short-lived cache of earlier results, so you see a change at once.
:::

## Run the lab

`fhir_imaging.py` asks Orthanc for Farah's studies with QIDO-RS, builds the resources, and sends them to the FHIR server in one transaction. From `examples/dicom`:

```bash
python3 fhir_imaging.py
```

<!-- check-output dir=examples/dicom run="python3 fhir_imaging.py" mask="statuses \['20[01]'\]" mask="(ImagingStudy|DiagnosticReport)/\d+" -->
```text
Transaction: 11 entries, statuses ['201']
  ImagingStudy/1003  2026-06-18  CT,SEG,SR  3 series, 50 instances  CT CHEST WITHOUT CONTRAST
  ImagingStudy/1005  2026-12-17  CT,SEG,SR  3 series, 50 instances  CT CHEST WITHOUT CONTRAST
  ImagingStudy/1009  2026-12-17  CR  1 series, 1 instances  XR CHEST PA
  DiagnosticReport/1007: Right lung nodule, now 8.4 mm (5.6 mm in June 2026). Example report, synthetic data.
```

Your ids will differ. Run it again and the statuses become `200` (CI, which compares this output with a rerun, ignores the ids and the statuses): every entry is a conditional update, matched on an identifier, so nothing is duplicated.

## ImagingStudy

Here is the December CT's ImagingStudy, shortened to one instance per series:

```json
{
  "resourceType": "ImagingStudy",
  "identifier": [
    { "system": "urn:dicom:uid", "value": "urn:oid:2.25.88266464440726683633690670789853773094" },
    { "type": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/v2-0203", "code": "ACSN" }] },
      "system": "http://riverside-clinic.example/accession", "value": "RV-A0957" }
  ],
  "status": "available",
  "modality": [
    { "system": "http://dicom.nema.org/resources/ontology/DCM", "code": "CT" },
    { "system": "http://dicom.nema.org/resources/ontology/DCM", "code": "SEG" },
    { "system": "http://dicom.nema.org/resources/ontology/DCM", "code": "SR" }
  ],
  "subject": { "reference": "Patient/1000" },
  "started": "2026-12-17",
  "basedOn": [{ "reference": "ServiceRequest/1004" }],
  "endpoint": [{ "reference": "Endpoint/1001" }],
  "numberOfSeries": 3,
  "numberOfInstances": 50,
  "description": "CT CHEST WITHOUT CONTRAST",
  "series": [
    {
      "uid": "2.25.312467729690788573060994048576788511266",
      "number": 1,
      "modality": { "system": "http://dicom.nema.org/resources/ontology/DCM", "code": "CT" },
      "description": "Axial 5 mm",
      "numberOfInstances": 48,
      "bodySite": { "system": "http://snomed.info/sct", "code": "51185008", "display": "Thoracic structure" },
      "instance": [
        { "uid": "2.25.99781047685116237632710191010131734629",
          "sopClass": { "system": "urn:ietf:rfc:3986", "code": "urn:oid:1.2.840.10008.5.1.4.1.1.2" },
          "number": 1 },
        "..."
      ]
    },
    "... the SEG (series 100) and the SR (series 200)"
  ]
}
```

The connections to DICOM:

- The **Study Instance UID** is an identifier, in the form FHIR uses for OIDs: system `urn:dicom:uid`, value `urn:oid:` and the UID.
- The **accession number** is another identifier, typed `ACSN`, so the study can be found from the order's number.
- **Series and instances** carry their DICOM UIDs, numbers and SOP classes, and modality codes from DICOM's own code system (`DCM`).
- The **endpoint** says where to fetch them.

Most of it comes straight from QIDO-RS. The code is a mapping from DICOM JSON to FHIR JSON:

```python
entry = {
    "uid": series_uid,
    "number": value(series, "00200011"),
    "modality": {"system": DCM, "code": modality},
    "numberOfInstances": len(instances),
    "instance": [
        {"uid": value(i, "00080018"),
         "sopClass": {"system": "urn:ietf:rfc:3986", "code": f"urn:oid:{value(i, '00080016')}"},
         "number": value(i, "00200013")}
        for i in sorted(instances, key=lambda i: value(i, "00200013", 0))
    ],
}
```

Listing every instance is optional. A study of 2000 slices makes a large ImagingStudy, and many systems list only the series, or nothing below the study, and leave the details to DICOMweb.

## Endpoint: where the images are

```json
{
  "resourceType": "Endpoint",
  "identifier": [{ "system": "http://riverside-clinic.example/endpoint", "value": "pacs-dicomweb" }],
  "status": "active",
  "connectionType": { "system": "http://terminology.hl7.org/CodeSystem/endpoint-connection-type", "code": "dicom-wado-rs" },
  "name": "Riverside Clinic PACS (DICOMweb)",
  "payloadType": [{ "text": "DICOM" }],
  "payloadMimeType": ["application/dicom"],
  "address": "http://localhost:8042/dicom-web"
}
```

An app that finds the ImagingStudy can now fetch any instance: the endpoint's address, then `/studies/{study UID}/series/{series UID}/instances/{instance UID}`. In practice the app also needs permission: the DICOMweb server must accept the app's token, which is what SMART-on-FHIR-style authorisation for imaging is about ([Part 15](../security/#dicomweb-authentication)).

## The order and the report

The **ServiceRequest** is the order, with the accession number as its identifier. The ImagingStudy points to it with `basedOn`, so the chain is order → study → report.

The **DiagnosticReport** on the December CT points at the order and the study, says when the study was done (`effectiveDateTime`), gives a conclusion, and has one structured result: the **finding**, read from the DICOM SR made in [Part 11](../structured-reports-and-segmentations/).

A DICOM time has no time zone: `StudyTime` `093000` is half past nine local time, and PS3.3 says the offset from UTC is undefined unless the file gives it in `TimezoneOffsetFromUTC` (0008,0201). So the lab writes the time only when that offset is known (`2026-12-17T09:30:00+06:00`), and a date alone otherwise; the guide's files have no offset, so the dates here have no time. Writing the time with a `Z` would move a Dhaka study six hours, and could put a late-evening study on the wrong day. For the same reason the report has no `issued`: FHIR's `issued` is an instant, which needs a time zone, and the SR gives none.

HL7's [DICOM SR to FHIR Resource Mapping](https://build.fhir.org/ig/HL7/dicom-sr/) implementation guide describes how a TID 1500 measurement report becomes FHIR, and the lab follows its shape. Each measurement group in the SR becomes a **group Observation**, coded with the finding, here *Nodule* (SNOMED CT `27925004`), with a **member Observation** for each measurement; both are `partOf` the ImagingStudy, with category `imaging`:

```json
{
  "resourceType": "Observation",
  "identifier": [
    { "system": "http://riverside-clinic.example/finding", "value": "RV-A0957-nodule-1" },
    { "type": { "text": "Tracking Identifier" }, "value": "Nodule 1" },
    { "system": "urn:dicom:uid", "type": { "text": "Tracking UID" }, "value": "urn:oid:2.25.2428056195688604214..." }
  ],
  "status": "final",
  "category": [{ "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "imaging" }] }],
  "code": { "coding": [{ "system": "http://snomed.info/sct", "code": "27925004", "display": "Nodule" }], "text": "Nodule 1" },
  "subject": { "reference": "Patient/1000" },
  "effectiveDateTime": "2026-12-17",
  "bodySite": { "coding": [{ "system": "http://snomed.info/sct", "code": "3341006", "display": "Right lung structure" }] },
  "partOf": [{ "reference": "ImagingStudy/1005" }],
  "hasMember": [{ "reference": "Observation/1012" }]
}
```

The member is coded *Diameter* (`81827009`) with `valueQuantity` 8.4 mm. The value is read from the SR as the decimal string it is stored as (a `DS`), and sent as a decimal, never through a binary float, so a measurement written `8.40` stays `8.40`. Read together, the two say "a nodule in the right lung, whose diameter is 8.4 mm"; the member alone would say only "a diameter of something". The tracking identifier and UID are those of the SR, the same in June and December, so software can tell it is the same nodule.

The lab still departs from HL7's guide in three ways, to stay short: HL7's guide targets FHIR **R5**, where some elements differ; it puts the tracking identifiers and the finding site on a **BodyStructure** resource rather than on the Observation; and it maps every item of the SR, where the lab maps the diameter only (the volume is an exercise below). HL7's guide was balloted in 2024 and is not yet a final standard, but it pays to follow it rather than invent your own mapping.

The measurement is now available to anything that speaks FHIR: a decision support rule (the [CDS Hooks guide](../../cds-hooks/) shows how such a rule is called from an EHR), a quality measure, a research query. The DICOM SR stays the source; the Observations are a copy for the rest of the record.

### In FHIR R5

A server on R5 changes a few names the lab uses: `ImagingStudy.modality` becomes a `CodeableConcept`, `series.bodySite` a `CodeableReference`, and `DiagnosticReport.imagingStudy` is renamed `study`. R5 adds **ImagingSelection**, which can point at particular instances, frames or regions: the natural home for key images and for the area a measurement was made on.

### Sharing imaging between organisations: IHE MADO

IHE Radiology's **Manifest-based Access to DICOM Objects** (MADO), published for trial implementation in 2026 with a FHIR R4 implementation guide, standardises what this page builds by hand: an imaging **manifest** that says which studies, series and instances a patient has and where to retrieve them with WADO-RS. It defines the manifest both as a FHIR ImagingStudy, much like the lab's, with an Endpoint, and as a DICOM Key Object Selection document, for cross-border sharing such as the European Health Data Space. If you need to share imaging beyond your own organisation, start from MADO's profiles rather than your own ImagingStudy conventions. The [HIE guide](../../hie/documents/) covers the document-sharing side.

## Searching

With these resources, FHIR searches answer imaging questions:

```bash
curl -s "http://localhost:8080/fhir/ImagingStudy?patient.identifier=http://riverside-clinic.example/mrn|RV-1001&modality=CT" \
  -H "Cache-Control: no-cache"
curl -s "http://localhost:8080/fhir/DiagnosticReport?identifier=http://riverside-clinic.example/report|RV-A0957"
```

CI does not run these two `curl` searches; `fhir_imaging.py` makes the second, and a search by the patient's identifier like the first. `ImagingStudy` supports search by patient, date (`started`), modality, body site, accession number (`identifier`), series and instance UID, and endpoint.

## Who keeps FHIR in step?

Here a script ran once. In a hospital, something must create and update ImagingStudy resources as images arrive, and remove them when a study is deleted or merged. Some PACS and cloud archives expose ImagingStudy themselves, built from their own index; elsewhere, an integration engine listens for new studies (Orthanc can call a script on each stable study, for example) and updates the FHIR server. Either way, DICOM is the truth, and FHIR reflects it.

## Things to try

1. Add an `endpoint` to each series as well as to the study. When would the series of one study be in different places?

   <details><summary>What you should see</summary>

   When an archive moves older or bulky series to cheaper storage, when reports (SR, SEG) live in a different system from the images, or when part of a study came from another organisation and is retrieved from there.

   </details>

2. Write a script that starts from FHIR only: find Farah's latest CT ImagingStudy, follow its Endpoint, and fetch the first instance with WADO-RS.

   <details><summary>What you should see</summary>

   Search `ImagingStudy?patient.identifier=...|RV-1001&modality=CT&_sort=-started`, take the first entry, read `endpoint[0]`, read that Endpoint's `address` (Orthanc's DICOMweb root), then `GET {address}/studies/{study uid}/series/{series uid}/instances/{instance uid}` with `Accept: multipart/related; type="application/dicom"`. You get the December CT's first slice, 48 instances in the CT series.

   </details>

3. Add a second member Observation for the nodule's volume, from the SR, and list it in the nodule's `hasMember`.

   <details><summary>What you should see</summary>

   A member Observation coded *Volume* (SNOMED CT `118565006`), `valueQuantity` 313.6 mm³ (UCUM `mm3`), `partOf` the ImagingStudy, with its own identifier for the conditional update; the transaction then has 12 entries. Search `Observation?code=http://snomed.info/sct|27925004&_include=Observation:has-member` to see the finding with both measurements.

   </details>

## Sources

- HL7, [FHIR R4](https://hl7.org/fhir/R4/): ImagingStudy, Endpoint, ServiceRequest, DiagnosticReport, Observation, and the [data types](https://hl7.org/fhir/R4/datatypes.html) `dateTime` and `instant`; [R5 ImagingSelection](https://hl7.org/fhir/R5/imagingselection.html).
- NEMA, [DICOM PS3.3](https://dicom.nema.org/medical/dicom/current/output/html/part03.html), 2026e edition: the SOP Common module, C.12.1, for `TimezoneOffsetFromUTC`, checked 26 December 2026.
- HL7, [DICOM SR to FHIR Resource Mapping](https://build.fhir.org/ig/HL7/dicom-sr/), continuous build of 21 September 2026 (FHIR R5).
- IHE Radiology, [Manifest-based Access to DICOM Objects (MADO)](https://profiles.ihe.net/RAD/MADO), trial implementation, 2026.
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.
