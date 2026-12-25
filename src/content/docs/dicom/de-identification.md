---
title: "De-identification"
description: "Make research copies of DICOM studies that do not identify the patient but still work: PS3.15 Annex E profiles and options, consistent UID replacement, date shifting, private elements, burned-in text and other hiding places. With a tested de-identifier."
sidebar:
  order: 13
  label: "13. De-identification"
---

Images are valuable for research and for training AI, and they are full of identifiers: in the obvious places (name, ID, birth date), in less obvious ones (the institution, the operator, dates that pin down a visit), in private elements, in free text, and in the pixels themselves. **De-identification** removes or replaces them, while keeping the images usable: slices still in order, segmentations still on their images, the interval between two scans still right.

This part builds a small de-identifier, `deidentify.py`, and tests it. A real project should use a maintained tool (below), but this one is short enough to read whole, and shows every decision those tools make for you.

## The standard's profiles

PS3.15 Annex E defines the **Basic Application Level Confidentiality Profile**: a table (E.1-1) of several hundred attributes, each with an action:

| Action | Means |
|---|---|
| `D` | replace with a dummy value |
| `Z` | replace with an empty value (or a dummy) |
| `X` | remove |
| `K` | keep |
| `C` | clean: keep, but remove any identifying content |
| `U` | replace a UID with a new one, consistently |

The basic profile alone removes a lot that research needs, so Annex E also defines **options** that keep or treat certain things differently:

| Option | Does | Code |
|---|---|---|
| Retain Longitudinal Temporal Information, Full Dates | keep dates | 113106 |
| Retain Longitudinal Temporal Information, Modified Dates | shift dates, keeping intervals | 113107 |
| Retain Patient Characteristics | keep sex, age, size, weight | 113108 |
| Retain Device Identity | keep scanner details | 113109 |
| Retain Safe Private | keep private elements known to be safe | 113111 |
| Clean Pixel Data | remove burned-in text from pixels | 113101 |
| Clean Descriptors | clean free-text descriptions | 113105 |
| Clean Structured Content | clean the content of structured reports | 113104 |
| Clean Graphics | remove identifying text from graphics and overlays | 113103 |
| Clean Recognizable Visual Features | remove features such as a face that a person could recognise | 113102 |
| Retain UIDs | keep the original UIDs | 113110 |
| Retain Institution Identity | keep the institution's name and address | 113112 |

`deidentify.py` uses the basic profile with Modified Dates and Patient Characteristics, because a nodule study needs the interval between scans and the patient's age and sex, and Clean Structured Content, so that the measurement report survives.

## Run it

```bash
python3 deidentify.py --demo-key
```

```text
  refused CR001.dcm: 2.25.136937228316872452217787184684288514393: pixels may contain identifying text (BurnedInAnnotation YES)
De-identified 100 files into out/deid; refused 1
```

The output goes into one folder per pseudonym under `out/deid`. The tool does not empty `out/deid` first, and says so when it finds folders from earlier runs: after a run with another key, the same patient appears twice under two pseudonyms. Delete `out/deid` to start afresh.

It de-identifies both CTs and, if [Part 11](../structured-reports-and-segmentations/) has run, their SEG and SR: 100 files. It **refuses** the radiograph, because its pixels may show text. With `--mask-burned-in`, it blanks the known text area and de-identifies all 101.

The keys: by default the tool reads its secret key from `DEID_KEY` and stops if there is none. `--demo-key` uses a key published in the code, which is fine for synthetic examples and useless for protecting anyone. The [analytics guide's pseudonymisation](../../analytics/de-identification/) follows the same idea, with its own variable, `ANALYTICS_PSEUDONYM_KEY`, and the same pseudonym length; keep the two keys apart, since they protect different datasets.

## The attribute actions

The tool does not choose which attributes to treat: the standard does. `annex_e1.csv` holds Table E.1-1 itself, 657 attributes extracted from PS3.15 2026e, with each one's Basic Profile action and its action under each option the tool uses. For every element, at every level of nesting, the tool looks the tag up and decides:

```python
def _decide(self, element) -> str:
    if element.keyword in OVERRIDES:         # PatientName, PatientID: the pseudonym; PatientBirthDate: empty
        ...
    entry = self.action_for(element.tag)
    if entry is None:                    # not in the table: fail closed for dates and names
        if element.VR in ("DA", "DT"):
            return "shift"
        return "empty" if element.VR == "PN" else "keep"
    basic, patient_characteristics, modified_dates = entry
    if patient_characteristics == "K":
        return "keep"                    # Retain Patient Characteristics
    if modified_dates == "C" and element.VR in ("DA", "DT"):
        return "shift"                   # Retain Longitudinal Temporal Information, Modified Dates
    ...
    if basic == "K":
        return "keep"
    if basic == "D":
        return "dummy"
    if basic in ("X", "C") or element.VR == "SQ":
        return "remove"
    return "empty"                       # Z, and X/Z, Z/D, X/D, X/Z/D: empty is always allowed
```

Where the table offers a choice that includes a dummy value (`X/Z/D`, `Z/D`), the tool usually empties the element; but some IODs require a value there. `DeviceSerialNumber` is Type 1 in the Enhanced General Equipment module that a Segmentation must have, so an empty one makes the SEG invalid, and the tool gives it the dummy value `ANONYMIZED` instead (a test checks it). That is what the `D` in the choice is for.

Three things in it matter more than the rest:

- **Every date, by its type.** The table lists the date attributes it knows, but files carry others, and a single real date beside its shifted twin gives away the shift for every date of that patient. An earlier version of this tool shifted five named dates and left `ContributionDateTime`, which highdicom writes into every SEG and SR, unchanged: a reviewer read the real date and the 47-day shift straight out of the output. Now every `DA` and `DT` is shifted unless the table says to remove it, wherever it is, as PS3.15 itself suggests.
- **Every name, by its type.** A person's name (`PN`) the table does not know is emptied too.
- **Descriptions go.** The Basic Profile removes `StudyDescription` and `SeriesDescription`, because free text can name the patient ("CT chest, pt Farah, follow up"). Only the Clean Descriptors option keeps them, after cleaning them, which needs a person or a vocabulary of safe values; this tool does not claim it.

The actions apply **everywhere in the dataset, including nested sequences**. An identifier inside a sequence identifies just as well as one at the top: the SEG made by highdicom copies the CT's `InstitutionName` and `StationName` into a sequence describing the source equipment.

A report's content tree (`ContentSequence`) would be replaced by a dummy under the Basic Profile alone. With **Clean Structured Content**, the tool keeps it and applies the same rules inside: names emptied, dates moved, UIDs replaced. Free text in it is replaced with `REMOVED`, except for two kinds of item known to hold no personal information: the name of the software that made the measurement, and a tracking label such as "Nodule 1".

## Pseudonyms and keys

The patient ID becomes a **pseudonym**, the same for every file of the same patient, made with a keyed hash (HMAC-SHA-256):

```python
def pseudonym(self, patient_id: str) -> str:
    return "RES-" + self._digest("patient", patient_id).hex()[:16].upper()
```

Sixteen hex characters are 64 bits. An earlier version used ten (40 bits): among a million patients, two would then share a pseudonym about as often as not, and their records would merge, the worse of the two identifier errors in [Part 4](../patients-studies-series-instances/#when-identifiers-go-wrong). The same key always gives the same pseudonym, so a patient's later studies, de-identified next year, join up with this year's. Without the key, nobody can work back from the demo key's `RES-FDF760855EF83852` to `RV-1001`. Whoever holds the key can, so keep it apart from the research data, or throw it away if no one should ever re-identify.

## UIDs: replace, consistently

UIDs identify too: a study UID can be looked up in the hospital's PACS. The tool replaces every UID with a new one, `2.25.` and 128 bits of a keyed hash of the old, except two kinds that name a *kind* of thing rather than a patient's object: every UID under the DICOM root `1.2.840.10008.`, and a list of attributes that always hold such names whatever their root (`SOPClassUID`, `ReferencedSOPClassUID`, `TransferSyntaxUID`, `CodingSchemeUID`, `MappingResourceUID`, `ContextUID` and a few more). A vendor's private SOP class, or SNOMED CT's coding scheme UID `2.16.840.1.113883.6.96`, replaced with a hash would corrupt the file:

```python
def new_uid(self, old: str) -> str:
    return f"2.25.{int.from_bytes(self._digest('uid', old)[:16], 'big')}"
```

Because the same old UID always gives the same new one, **references survive**: the SEG's references to its source slices, the SR's references to the SEG and the slices, slices sharing a series and a frame of reference. The tests check exactly this. Random new UIDs would be just as private and would break every link.

One subtlety cost a failed test: highdicom shares one item object between two sequences. Replacing UIDs in place, the tool replaced that item's UIDs twice, and the reference no longer matched. It now replaces each item once, and works on a copy so the input is never changed.

## Dates: shift, together

Exact dates can identify (a visit on the day of an accident), but research often needs intervals. With the Modified Dates option, every date for a patient moves back by the same number of days, derived from the key:

```text
June CT:      20260618  ->  shifted by the same number of days
December CT:  20261217  ->  shifted by the same number of days
```

The 182 days between the scans survive, which a test checks. Times of day are kept; a date-time (`DT`) has its date part moved and its time kept. That is a choice, not something the Modified Dates option requires: the Basic Profile itself empties `StudyTime` and removes `SeriesTime`. Times can identify too (the only scan done at 03:12 on a given night), and to the microsecond, as `ContentTime` is here, they can link a de-identified file to its original. Keep them only if the research needs them, and round them if it needs only the hour. Another test checks that no real date, the study's or the day the SEG and SR were made, is left anywhere in the output. The tool sets `LongitudinalTemporalInformationModified` to `MODIFIED`, so anyone reading the files knows the dates are not real.

## Private elements

Private elements can hold anything, and in the example files one holds the radiographer's name. The tool removes them all. The Retain Safe Private option keeps private elements that a published list says are safe; without such a list, remove them.

## Burned-in text

Text in the pixels survives any header cleaning. The tool trusts `BurnedInAnnotation`:

- `NO`: go on;
- `YES`, or **missing**: refuse, unless the image's kind and size are in a table of known text areas, and `--mask-burned-in` was given; then blank that area and set `BurnedInAnnotation` to `NO`.

A missing value is treated like `YES`: an image that does not say whether its pixels show text might. The guide's synthetic CT slices say `NO`. A segmentation has no such attribute, because its pixels are a mask, not an image.

```python
BURNED_IN_AREAS = {("1.2.840.10008.5.1.4.1.1.1", 512, 512): (0, 48)}   # CR images of this size: top 48 rows
```

This is how real projects do it: a list of device models and image types with known text positions, and a refusal for anything unknown. It is also the weakest part of any de-identification. `BurnedInAnnotation` is often missing or wrong, ultrasound and secondary captures (screenshots) are full of text, and the safe approach is to check pixels by eye or with text detection, for every new kind of image.

## Other hiding places

| Where | Example | What to do |
|---|---|---|
| free-text descriptions | `StudyDescription` "CT chest, pt Farah, follow up Dr Lee" | the Clean Descriptors option; or replace with a fixed value |
| SR text items | a radiologist's comment in a report | remove or clean text content items |
| overlays | text drawn in overlay planes, groups `60xx` | remove, or check like pixels |
| faces | a head CT or MR can be rendered as a recognisable face | **defacing** tools remove the face from the volume |
| file and folder names | `AHMED_FARAH/CT001.dcm` | rename; the tool writes by pseudonym and UID |
| other systems | the RIS report, the FHIR resources | de-identify consistently, or do not share them |

## The method, recorded

The tool records what it did, in attributes PS3.15 defines:

```text
PatientIdentityRemoved                  YES
LongitudinalTemporalInformationModified MODIFIED
DeidentificationMethod                  Health Data Guides example de-identifier 1.0
DeidentificationMethodCodeSequence      113100 Basic Application Confidentiality Profile
                                        113104 Clean Structured Content Option
                                        113107 Retain Longitudinal Temporal Information Modified Dates Option
                                        113108 Retain Patient Characteristics Option
```

## The tests

`test_deidentify.py` has 20 tests. They need the example images (`generate.py`), but no server:

```bash
python3 -m unittest -v test_deidentify
```

They check that no identifier from a list (name parts, IDs, accession numbers, birth date, institution, operator, station) appears anywhere in the output, nested sequences and file meta included; that private elements are gone; that age and sex stay; that the same input gives the same output and another key gives other pseudonyms and UIDs; that UIDs are replaced but SOP classes kept; that slices of one series stay together; that the interval between studies survives; that the method is recorded; that burned-in text is refused, or masked with the rest of the pixels unchanged; that a de-identified SEG and SR still point at the de-identified slices; that **no real date** is left anywhere, in a CT, a SEG or an SR; that attributes the guide's own files lack (an address, other patient IDs, a performing or requesting physician, an institution's address, a protocol name, comments, an acquisition date-time) are removed, emptied or shifted; that descriptions are removed; that free text in a report is cleaned; that an image which does not say whether it has burned-in text is refused; that a name in capitals is found and removed; and that pseudonyms are 64 bits. The identifier check ignores case: "FARAH" in a description is as much a leak as "Farah". It is a function, `leftovers()`, that you can run on any file:

```python
from test_deidentify import leftovers
import pydicom
print(leftovers(pydicom.dcmread("out/deid/RES-FDF760855EF83852/.../CT-....dcm")))   # [] if none is left
``` The list-of-identifiers test is the one that caught the nested `InstitutionName`; the real-dates and extra-attributes tests are the ones the earlier version would have failed.

## Is it enough?

De-identification lowers the risk that someone recognises a patient; it does not remove it. Whether a dataset counts as anonymous depends on the law that applies: in the United States, HIPAA's Safe Harbor list or an expert's determination. This lab's choices fit the second route, not the first: Safe Harbor requires removing every date element except the year and grouping all ages over 89, and shifted dates with exact ages do neither, so a dataset like this one needs an expert's determination that the risk is very small; in Europe, under the GDPR, data that can be re-identified with a key is pseudonymised, and still personal data. The [analytics and privacy guide](../../analytics/privacy-principles/) covers these principles. In practice: remove what the profile says, keep only what the research needs, check the pixels, control who gets the data, and record what you did.

## Real tools

- **RSNA's Clinical Trial Processor** (CTP) and its anonymizer, widely used for research archives;
- **deid** and **dicognito**, Python tools built on pydicom;
- **Orthanc's** `/anonymize` and `/modify` REST calls, which follow the basic profile;
- **DicomCleaner**, David Clunie's tool, by one of the authors of Annex E;
- the **RSNA DICOM Anonymizer**, a newer open tool from the RSNA (`pip install rsna-anonymizer`);
- the anonymisers in cloud imaging services.

How good are they? The **MIDI-B** challenge (Medical Image De-Identification Benchmark), run by the US National Cancer Institute with MICCAI in 2024, tested tools against DICOM files with synthetic identifiers planted in hundreds of places, scored against the Annex E profiles and HIPAA Safe Harbor. The best entries carried out over 99.9% of the required actions; the remaining fraction is why you check the output.

Whatever the tool, test it on your own data the way this part's tests do: search the output for every identifier you know is in the input.

## Things to try

1. Add `StudyDescription` "CT CHEST - FARAH FOLLOW-UP" and an attribute that is easy to forget, `(0010,21B0)` *Additional Patient History* "Seen by Dr Rahim", to a copy of a slice, and de-identify it. Check the result with `leftovers()`. What happens to each, and why?

   <details><summary>What you should see</summary>

   Both are gone, and `leftovers()` returns `[]`. `StudyDescription` has the Basic Profile action `X` (remove); only the Clean Descriptors option would keep it, after cleaning. Additional Patient History is in Table E.1-1 too, also `X`. Before the case-insensitive check, a test list with "Farah" would have missed "FARAH" in the description. Look an attribute up in `annex_e1.csv` before you assume it is safe.

   </details>

2. Give the radiograph a different size (resize its pixels to 400 × 400, and set `Rows` and `Columns`) and run with `--mask-burned-in`. What happens, and is that the right behaviour?

   <details><summary>What you should see</summary>

   It is refused: `pixels may contain identifying text (BurnedInAnnotation YES)`. The known text area is listed for 512 × 512 radiographs only, and for an image the tool does not know it does not guess where the text is. That is right: failing closed sends the image to a person, where masking the wrong rows would release a name.

   </details>

3. De-identify the December CT with two different keys. Could a researcher link the two outputs? Should they be able to?

   <details><summary>What you should see</summary>

   No: the pseudonyms (for example `RES-C7D9A5CC28610D89` and `RES-51153DC1D905B547`), the UIDs and the date shifts all differ, so nothing in the files joins them. That is intended: two releases made with different keys should not be linkable, except by whoever holds both keys.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), 2026c edition: the parts named on this page. PS3.15 Annex E, Table E.1-1 (2026e).
- US HHS, [Guidance on de-identification under the HIPAA Privacy Rule](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html): Safe Harbor and Expert Determination.
- Pei L, et al. *Medical Image De-Identification Benchmark Challenge* (MIDI-B), 2025 ([arxiv.org/abs/2507.23608](https://arxiv.org/abs/2507.23608)); [RSNA DICOM Anonymizer](https://pypi.org/project/rsna-anonymizer/).
- The guide's own runs of `examples/dicom` in the workbench, 24 and 25 December 2026; [Sources](../sources/) lists the versions.
