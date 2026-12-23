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
| `Observation` | one finding, such as a measurement | derived from the ImagingStudy |
| `ImagingSelection` (FHIR R5) | particular images or regions: key images, a measured area | instance UIDs, frames, coordinates |

The [FHIR guide](../../fhir/) explains resources, references and transactions; here we use them.

## Run the lab

`fhir_imaging.py` asks Orthanc for Farah's studies with QIDO-RS, builds the resources, and sends them to the FHIR server in one transaction:

```bash
python3 fhir_imaging.py
```

```text
Transaction: 10 entries, statuses ['201']
  ImagingStudy/1003  2026-06-18  CT,SEG,SR  3 series, 50 instances  CT CHEST WITHOUT CONTRAST
  ImagingStudy/1005  2026-12-17  CT,SEG,SR  3 series, 50 instances  CT CHEST WITHOUT CONTRAST
  ImagingStudy/1009  2026-12-17  CR  1 series, 1 instances  XR CHEST PA
  DiagnosticReport/1007: Right lung nodule, now 8.4 mm (5.6 mm in June 2026). Example report, synthetic data.
```

Your ids will differ. Run it again and the statuses become `200`: every entry is a conditional update, matched on an identifier, so nothing is duplicated.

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

The **DiagnosticReport** on the December CT points at the order and the study, gives a conclusion, and has one structured result: an **Observation** with the nodule's diameter, read from the DICOM SR made in [Part 11](../structured-reports-and-segmentations/):

```json
{
  "resourceType": "Observation",
  "identifier": [{ "system": "http://riverside-clinic.example/finding", "value": "RV-A0957-nodule-1" }],
  "status": "final",
  "code": { "coding": [{ "system": "http://snomed.info/sct", "code": "81827009", "display": "Diameter" }], "text": "Nodule 1 diameter" },
  "subject": { "reference": "Patient/1000" },
  "bodySite": { "coding": [{ "system": "http://snomed.info/sct", "code": "3341006", "display": "Right lung structure" }] },
  "derivedFrom": [{ "reference": "ImagingStudy/1005" }],
  "valueQuantity": { "value": 8.4, "unit": "mm", "system": "http://unitsofmeasure.org", "code": "mm" }
}
```

The measurement is now available to anything that speaks FHIR: a decision support rule, a quality measure, a research query. The DICOM SR stays the source; the Observation is a copy for the rest of the record. HL7's [DICOM SR to FHIR Resource Mapping](https://build.fhir.org/ig/HL7/dicom-sr/) implementation guide describes how a TID 1500 measurement report becomes Observations; it was balloted in 2024 and is not yet a final standard, but it pays to follow it rather than invent your own mapping.

## Searching

With these resources, FHIR searches answer imaging questions:

```bash
curl -s "http://localhost:8080/fhir/ImagingStudy?patient.identifier=http://riverside-clinic.example/mrn|RV-1001&modality=CT" \
  -H "Cache-Control: no-cache"
curl -s "http://localhost:8080/fhir/DiagnosticReport?identifier=http://riverside-clinic.example/report|RV-A0957"
```

`ImagingStudy` supports search by patient, date (`started`), modality, body site, accession number (`identifier`), series and instance UID, and endpoint.

## Who keeps FHIR in step?

Here a script ran once. In a hospital, something must create and update ImagingStudy resources as images arrive, and remove them when a study is deleted or merged. Some PACS and cloud archives expose ImagingStudy themselves, built from their own index; elsewhere, an integration engine listens for new studies (Orthanc can call a script on each stable study, for example) and updates the FHIR server. Either way, DICOM is the truth, and FHIR reflects it.

## Try it

1. Add `"endpoint"` to each series as well as the study. When would series in one study be in different places?
2. Write a script that starts from FHIR only: find Farah's latest CT ImagingStudy, follow its Endpoint, and fetch the first instance with WADO-RS.
3. Add a second Observation to the DiagnosticReport, for the nodule's volume, from the SR.
