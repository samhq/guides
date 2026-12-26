---
title: "Where to learn more"
description: "Where to go after this guide: the DICOM standard and ways to browse it, the open-source servers, viewers and libraries, public imaging datasets, DICOM and FHIR, IHE profiles, de-identification tools, and the community."
sidebar:
  order: 20
  label: "Where to learn more"
---

- **The standard:** [dicomstandard.org](https://www.dicomstandard.org/) for news and the current edition, and the [standard itself](https://dicom.nema.org/medical/dicom/current/output/html/) in HTML, free of charge. The parts you will use most: PS3.3 (information object definitions), PS3.4 (services), PS3.5 (data structures and encoding), PS3.6 (the data dictionary), PS3.7 and 3.8 (networking), PS3.15 (security and de-identification), PS3.16 (templates and codes, including TID 1500) and PS3.18 (DICOMweb). New features arrive as supplements, and corrections as change proposals, both listed on the site.
- **Browsing the standard:** Innolitics' [DICOM standard browser](https://dicom.innolitics.com/ciods) shows each IOD's modules and attributes as a tree, which is often quicker than the PDF. pydicom's data dictionary (`pydicom.datadict`) answers "which tag is this?" from Python.
- **Servers:** the [Orthanc Book](https://orthanc.uclouvain.be/book/), with the REST API, every plugin and many scripting examples; [dcm4che](https://www.dcm4che.org/) and its archive dcm4chee-arc, for a full Java PACS with worklist, MPPS and IHE profiles.
- **Viewers:** [OHIF](https://ohif.org/) and its [documentation](https://docs.ohif.org/), including how to add modes and extensions; Cornerstone.js, the rendering library underneath.
- **Libraries:** [pydicom](https://pydicom.github.io/pydicom/), [pynetdicom](https://pydicom.github.io/pynetdicom/), [highdicom](https://highdicom.readthedocs.io/) (for SEG, SR and other derived objects) and [dicomweb-client](https://dicomweb-client.readthedocs.io/) in Python; [DCMTK](https://dicom.offis.de/dcmtk) in C++, whose command-line tools (`dcmdump`, `storescu`, `findscu`) are on almost every imaging engineer's computer; [fo-dicom](https://github.com/fo-dicom/fo-dicom) for .NET; dcm4che's library for Java.
- **Checking files:** David Clunie's [dicom3tools](https://www.dclunie.com/dicom3tools.html), whose `dciodvfy` checks a file against its IOD far more thoroughly than [Part 6](../iods-modules-and-sop-classes/)'s small checker; and his book *DICOM Structured Reporting* for SR in depth.
- **Public images:** [The Cancer Imaging Archive](https://www.cancerimagingarchive.net/) (TCIA), with de-identified collections from many scanners, and the NCI [Imaging Data Commons](https://portal.imaging.datacommons.cancer.gov/), which serves TCIA's radiology and more through DICOMweb and BigQuery, with SEG and SR for many collections. Each collection has its own licence, often CC BY, sometimes non-commercial; read it, and cite as asked.
- **DICOM and FHIR:** the [ImagingStudy](https://hl7.org/fhir/R4/imagingstudy.html) resource in FHIR R4, [ImagingSelection](https://hl7.org/fhir/R5/imagingselection.html) in R5, and HL7's [DICOM SR to FHIR Resource Mapping](https://build.fhir.org/ig/HL7/dicom-sr/) implementation guide. The [FHIR guide](../../fhir/) on this site covers the rest.
- **Workflow:** IHE's [Radiology domain](https://www.ihe.net/ihe_domains/radiology/) and its technical framework, with Scheduled Workflow, the AI profiles and the others in [Part 14](../workflow-integration/#ihe-profiles). IHE Connectathons test real products against them.
- **De-identification:** PS3.15 Annex E; the [RSNA Clinical Trial Processor](https://mircwiki.rsna.org/index.php?title=CTP-The_RSNA_Clinical_Trial_Processor); pydicom's [deid](https://pydicom.github.io/deid/); [dicognito](https://github.com/blairconrad/dicognito). The [analytics and privacy guide](../../analytics/privacy-principles/) covers the principles and the law.
- **Community:** the [Society for Imaging Informatics in Medicine](https://siim.org/) (SIIM), with its annual meeting and hackathons; the [DICOM Forum](https://groups.google.com/g/dicomforum) Google group, for questions about the standard and its tools, and the Orthanc and OHIF discussion forums; the imaging streams on [chat.fhir.org](https://chat.fhir.org/) for imaging and FHIR.
- **On this site:**
  - The [FHIR guide](../../fhir/) for the record around the images.
  - The [CQL guide](../../cql/) for logic over the FHIR Observations a measurement becomes.
  - The [clinical terminologies guide](../../terminology/) for the codes in SR and FHIR.
  - The [CDS Hooks guide](../../cds-hooks/) for acting on a measurement.
  - The [HIE guide](../../hie/) for sharing records and documents between organisations, the way imaging reports and studies are shared too.
  - The [DHIS2 guide](../../dhis2/) for national reporting, where imaging appears only as counts.
  - The [WHO SMART Guidelines guide](../../smart/) for WHO's digital guidelines.
  - The [analytics and privacy guide](../../analytics/) for using imaging data in research safely.

A suggested next step: load one public CT collection into the guide's Orthanc, run `iod_check.py` and `dciodvfy` over it, and look at what real scanners put in their files that `generate.py` does not.
