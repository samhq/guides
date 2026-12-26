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

From `examples/dicom`:

```bash
rm -rf out/deid
python3 deidentify.py --demo-key
```

<!-- check-output dir=examples/dicom run="rm -rf out/deid && python3 deidentify.py --demo-key" -->
```text
  refused CR001.dcm: 2.25.136937228316872452217787184684288514393: pixels may contain identifying text (BurnedInAnnotation YES)
De-identified 100 files into out/deid; refused 1
```

The output goes into one folder per pseudonym under `out/deid`. The tool does not empty `out/deid` first, and says so when it finds folders from earlier runs: after a run with another key, the same patient appears twice under two pseudonyms. That is why the first command deletes `out/deid`.

The first run prints one more line first: it downloads PS3.15 from NEMA, as [The attribute actions](#the-attribute-actions) explains, and says which edition and where it saved it.

By default it de-identifies both CTs and, if [Part 11](../structured-reports-and-segmentations/) has run, their SEG and SR: 100 files. Name one or more folders (`python3 deidentify.py --demo-key some/folder`) and it de-identifies the files in those alone. It **refuses** the radiograph, because its pixels may show text. With `--mask-burned-in`, it blanks the known text area and de-identifies all 101.

The keys: by default the tool reads its secret key from `DEID_KEY` and stops if there is none. `--demo-key` uses a key published in the code, which is fine for synthetic examples and useless for protecting anyone. The [analytics guide's pseudonymisation](../../analytics/de-identification/) follows the same idea, with its own variable, `ANALYTICS_PSEUDONYM_KEY`, and the same pseudonym length; keep the two keys apart, since they protect different datasets.

## The attribute actions

For the attributes the standard lists, the standard decides. The repository no longer holds a copy of Table E.1-1, because reproducing the standard needs NEMA's permission ([Sources](../sources/#licences-and-terms-of-use)). Instead `annex_e1.py` builds it at run time from the DocBook XML source of PS3.15 that NEMA publishes (about 3.5 MB), downloaded once into `out/standard/`: 656 attributes, each with its Basic Profile action and its action under each option the tool uses. The edition is pinned to 2026e, so every run uses the same table, and the code stops with a message if the file is another edition, is damaged or incomplete, or its table's columns or values are not what it expects, rather than guess; the message says to delete `out/standard/` and run again where that helps. `python3 annex_e1.py` downloads and reads it on its own. For every other attribute the tool decides, and it **fails closed**: an attribute that is not in the table is kept only if it is on the tool's **allow-list**, a list of attributes known to be safe; anything else is removed, whatever it holds. For every element, at every level of nesting, the tool looks the tag up and decides:

```python
def _decide(self, element) -> str:
    if element.keyword in OVERRIDES:         # PatientName, PatientID: the pseudonym; PatientBirthDate, ContentDescription: empty
        ...
    entry = self.action_for(element.tag)
    if entry is None:                    # not in the table: keep only what is known to be safe
        return "keep" if element.keyword in SAFE_OUTSIDE_TABLE else "remove"
    basic, patient_characteristics, modified_dates = entry
    if "D" in basic.split("/") and element.keyword in DUMMY_WHERE_ALLOWED:
        return self._dummy_or_remove(element)
    if patient_characteristics == "K":
        return "keep"                    # Retain Patient Characteristics
    if modified_dates == "C" and element.VR in ("DA", "DT"):
        return "shift"                   # Retain Longitudinal Temporal Information, Modified Dates
    ...
    if basic == "K":
        return "keep"
    if basic == "D":
        return self._dummy_or_remove(element)    # a dummy for text; a document, URL or bytes is removed
    if basic in ("X", "C", "X/D") or element.VR == "SQ":
        return "remove"                  # X/D: remove, since a dummy is used only where listed above
    return "empty"                       # Z, and X/Z, Z/D, X/Z/D: an empty value is among the choices
```

Where the table offers a choice, the tool removes the element on `X/D`, and empties it on `X/Z`, `Z/D` and `X/Z/D`: an empty element holds nothing, and keeps in place an attribute that some IODs require (Type 2). Some IODs require a value there (Type 1). `DeviceSerialNumber` is Type 1 in the Enhanced General Equipment module that a Segmentation must have, so an empty one makes the SEG invalid, and the tool gives it the dummy value `ANONYMIZED` instead (a test checks it). That is what the `D` in the choice is for.

A dummy has to be a value of the right VR that is known to hold nothing about the patient, and the tool has one only for text: `ANONYMIZED`. For anything else whose action is `D` it removes the attribute, so the original value never passes through. The case that matters most is **Encapsulated Document** `(0042,0011)`, which holds a whole PDF or CDA document: Table E.1-1 gives it `D`, and PS3.15 says it has to be replaced, because the standard defines no way to clean it. An encapsulated PDF of a report comes out without its document (a test checks it, and another checks every `D` attribute that holds bytes or a URL). A `D` sequence is kept, and the same rules clean its items; a `D` UID is replaced like every other UID.

### The allow-list

Table E.1-1 lists what the standard knows can identify someone, and its own notes say that may not be enough: identifying information can also sit in private attributes, in new or retired ones, and in attributes a vendor adds. PS3.15 leaves the design to the de-identifier: remove what is known to be a risk, or keep only what is known to be safe. The first fails as soon as a file holds something nobody listed: a retrieve URL with the hospital's host name and the original study UID (which undoes the UID replacement), an AE title, a vendor's comment field holding the patient's name, all passed through untouched, in files stamped as de-identified.

So outside the table the tool keeps only what is on `SAFE_OUTSIDE_TABLE`, about a hundred attributes that the guide's own objects need: how the pixels are stored and shown, how the image was taken and where it lies in the body, the frames and segments of a SEG, codes, references to other objects (whose UIDs are replaced), and the structure of a report's content tree. One test checks that the guide's CT, radiograph, SEG and SR lose nothing outside the table, so they stay valid. Another fills a slice with every text attribute in pydicom's dictionary that is neither in the table nor on the allow-list (1,202 of them with pydicom 3.0.2), each holding the patient's name, and checks that none survives.

On a real file the tool removes much more than it does on the guide's: anything a scanner writes that is not on the list, including attributes the file's IOD requires, so the output may not be a valid object. That is the price of failing closed. Extend the list one attribute at a time, after checking what each can hold.

Three things in the table's handling matter more than the rest:

- **Every date.** A single real date beside its shifted twin gives away the shift for every date of that patient. The table marks almost every date it lists for the Modified Dates option, and the tool shifts each of them wherever it appears (the birth date is emptied instead, because the age is kept). A date the table does not list is not on the allow-list, so it goes. Shifting only a few named dates is not enough: highdicom writes `ContributionDateTime` into every SEG and SR, and one real date left there, beside its shifted twin, gives away the shift.
- **Every name.** A person's name (`PN`) the table does not know is removed, like anything else that is not on the allow-list; no attribute on the list is a name.
- **Descriptions go.** The Basic Profile removes `StudyDescription` and `SeriesDescription`, because free text can name the patient ("CT chest, pt Farah, follow up"). Only the Clean Descriptors option keeps them, after cleaning them, which needs a person or a vocabulary of safe values; this tool does not claim it.

Retain Patient Characteristics keeps the age, but the tool writes any age over 90 years as `090Y`, "90 or older": few people are that old, so an exact great age can point to one person. HIPAA's Safe Harbor groups ages the same way ([Is it enough?](#is-it-enough)). The cap is checked on every age the tool keeps, each value of a multi-valued one, and a report's Subject Age item. An age it cannot read, because it is not three digits and `D`, `W`, `M` or `Y` as PS3.5 defines (`91Y`, `091y`, `95`), or in a report has a unit it does not know, is removed, not passed on.

`Modality` is on the allow-list, but a person can type anything there, and the tool names its output files with it. So it keeps only one of the standard's own modality terms (PS3.3 C.7.3.1.1.1) and writes `OT`, "Other", for anything else, and it builds each output path only from the pseudonym, two UIDs that must be digits and dots, and that term. A file whose values do not fit is refused, never written somewhere else.

The actions apply **everywhere in the dataset, including nested sequences**. An identifier inside a sequence identifies just as well as one at the top: the SEG made by highdicom copies the CT's `InstitutionName` and `StationName` into a sequence describing the source equipment.

A report's content tree (`ContentSequence`) would be replaced by a dummy under the Basic Profile alone. With **Clean Structured Content**, the tool keeps it and applies the same rules inside: names replaced, dates moved, UIDs replaced, and anything off the allow-list removed. Free text in it is replaced with `REMOVED`, except for a tracking label such as "Nodule 1", which holds no personal information in the lab's own reports. The name of the device that made the measurement goes too: the option has its own table of content items (Table E.3.4-1), which removes it unless the Retain Device Identity option is used. That table also removes a few items the rules by type would keep, such as a subject's birth date (removed, not moved), and the tool removes those.

## Pseudonyms and keys

The patient ID becomes a **pseudonym**, the same for every file of the same patient, made with a keyed hash (HMAC-SHA-256) of the patient ID and its issuer (`IssuerOfPatientID`, empty in the guide's files):

```python
def pseudonym(self, patient_id: str, issuer: str) -> str:
    return "RES-" + self._digest("patient", issuer, patient_id).hex()[:16].upper()
```

The issuer is part of the key because a patient ID is unique only within the system that issued it ([Part 4](../patients-studies-series-instances/)): `RV-1001` from two hospitals is two people, and becomes two research subjects. The other side of this: the files of one patient that give the issuer differently (on some files and not others, or `RIVERSIDE` on one and `riverside` on another) become two subjects, with two date shifts, so make the issuer consistent before de-identifying. Sixteen hex characters are 64 bits. With ten (40 bits), among a million patients two would share a pseudonym about as often as not, and their records would merge, the worse of the two identifier errors in [Part 4](../patients-studies-series-instances/#when-identifiers-go-wrong). The same key always gives the same pseudonym, so a patient's later studies, de-identified next year, join up with this year's. Without the key, nobody can work back from the demo key's `RES-2222BBE7E7650ABF` to `RV-1001`. Whoever holds the key can, so keep it apart from the research data, or throw it away if no one should ever re-identify.

## UIDs: replace, consistently

UIDs identify too: a study UID can be looked up in the hospital's PACS. The tool replaces every UID with a new one, `2.25.` and 128 bits of a keyed hash of the old, except two kinds that name a *kind* of thing rather than a patient's object: every UID under the DICOM root `1.2.840.10008.`, and a list of attributes that always hold such names whatever their root (`SOPClassUID`, `ReferencedSOPClassUID`, `TransferSyntaxUID`, `CodingSchemeUID`, `MappingResourceUID`, `ContextUID` and a few more). A vendor's private SOP class, or SNOMED CT's coding scheme UID `2.16.840.1.113883.6.96`, replaced with a hash would corrupt the file:

```python
def new_uid(self, old: str) -> str:
    return f"2.25.{int.from_bytes(self._digest('uid', old)[:16], 'big')}"
```

Because the same old UID always gives the same new one, **references survive**: the SEG's references to its source slices, the SR's references to the SEG and the slices, slices sharing a series and a frame of reference. The tests check exactly this. Random new UIDs would be just as private and would break every link.

One subtlety: highdicom shares one item object between two sequences. A tool that replaces UIDs in place, item by item, replaces that item's UIDs twice, and the reference stops matching. This one replaces each item once, and works on a copy so the input is never changed.

## Dates: shift, together

Exact dates can identify (a visit on the day of an accident), but research often needs intervals. With the Modified Dates option, every date for a patient moves back by the same number of days, derived from the key:

```text
June CT:      20260618  ->  shifted by the same number of days
December CT:  20261217  ->  shifted by the same number of days
```

The 182 days between the scans survive, which a test checks. Times of day are kept; a date-time (`DT`) has its date part moved and its time kept. That is a choice, not something the Modified Dates option requires: the Basic Profile itself empties `StudyTime` and removes `SeriesTime`. Times can identify too (the only scan done at 03:12 on a given night), and to the microsecond, as `ContentTime` is here, they can link a de-identified file to its original. Keep them only if the research needs them, and round them if it needs only the hour. Another test checks that no real date, the study's or the day the SEG and SR were made, is left anywhere in the output. The tool sets `LongitudinalTemporalInformationModified` to `MODIFIED`, so anyone reading the files knows the dates are not real.

## Private elements

Private elements can hold anything, and in the example files one holds the radiographer's name. The tool removes them all. The Retain Safe Private option keeps private elements that a published list says are safe; without such a list, remove them.

## The file meta

A DICOM file starts with a 128-byte preamble and the file meta information ([Part 5](../data-elements/#the-file-meta-information)), which sit outside the dataset and outside Table E.1-1. They can say which node sent the file and to which (AE titles such as `RIVERSIDE_CT1`), from which address, with which program, and carry private information. PS3.15 says that a de-identifier replaces them with a description of itself.

The tool builds new file meta from three things only: the SOP class, the new SOP instance UID and the transfer syntax. It zeroes the preamble. pydicom adds the rest when it writes the file: the file meta version, the group length, and its own implementation UID and version name. A test puts AE titles, an address and private information into the file meta and the patient's name into the preamble, writes the de-identified file, and checks that none of them is in it.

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

## What this example does not do

- **Keep what real files need.** Outside the table it keeps only what the guide's own files hold. On a real file it removes everything else, including attributes the file's IOD requires, so the output may not be a valid object until the allow-list is extended.
- **Check the free text it keeps.** A few attributes on the allow-list are free text that names a thing, not a person: a code's meaning, a software name, a window preset, a segment's label, a report's tracking label. The lab writes them itself; in real files a person can type a name there.
- **Clean encapsulated documents.** A PDF or CDA document in `EncapsulatedDocument` is removed, not cleaned, so the copy is no longer a valid document object. Such files need a tool that can read and clean the document, or a person.
- **Look up every concept in a report.** Inside a report it treats text, names, dates and UIDs by their type and removes three concepts by name. It does not look up every content item in Table E.3.4-1, and it keeps references to images and other objects, with new UIDs, where that table would remove some of them.
- **Look at the pixels.** Burned-in text is found only through `BurnedInAnnotation` and the table of known areas. Overlays are removed, and graphic annotations lose their text objects and drawings, which are not on the allow-list (text placed directly in an annotation item is replaced with `ANONYMIZED`); nothing in them is cleaned and kept (it does not claim the Clean Graphics option). A face in a head CT or MR stays recognisable: there is no defacing.
- **Keep a way back.** It writes no encrypted copy of what it removed (PS3.15's Encrypted Attributes Sequence), so nothing removed can be recovered from the copies.
- **De-identify anything but DICOM files.** It names its output files by pseudonym and UID itself; the RIS report and the FHIR resources are up to you, as [Other hiding places](#other-hiding-places) says.

## The tests

`test_deidentify.py` has 44 tests. They need the example images (`generate.py`), but no server:

```bash
python3 -m unittest -v test_deidentify
```

They check that no identifier from a list (name parts, IDs, accession numbers, birth date, institution, operator, station) appears anywhere in the output, nested sequences and file meta included; that private elements are gone; that age and sex stay; that the same input gives the same output and another key gives other pseudonyms and UIDs; that UIDs are replaced but SOP classes kept; that slices of one series stay together; that the interval between studies survives; that the method is recorded; that burned-in text is refused, or masked with the rest of the pixels unchanged; that a de-identified SEG and SR still point at the de-identified slices; that **no real date** is left anywhere, in a CT, a SEG or an SR; that attributes the guide's own files lack (an address, other patient IDs, a performing or requesting physician, an institution's address, a protocol name, comments, an acquisition date-time) are removed, emptied or shifted; that descriptions are removed; that free text in a report is cleaned; that an image which does not say whether it has burned-in text is refused; that a name in capitals is found and removed; that pseudonyms are 64 bits; that unknown text attributes, public and private, are removed, one by one and all 1,202 at once; that a URL holding the original study UID is removed and the UID appears nowhere; that the file meta and the preamble are rebuilt, with no AE title, address or private information left in the written file; that an `X/D` attribute is removed, not emptied; that an encapsulated PDF holding the patient's name comes out without its document, and every `D` attribute that holds bytes or a URL is removed; that the guide's own files lose nothing outside the table; that a report loses the device observer's name and the content items Table E.3.4-1 removes; that a file with no patient ID or SOP class is refused, and a network command element (group `0000`) is removed, rather than stopping the run; that the same patient ID from two issuers gives two pseudonyms; that ages over 90 become `090Y`, every value of a multi-valued age is capped, an age not in the standard's form is removed, and a report's Subject Age is capped or removed; that a typed `Modality` (a name, or `../../ESCAPED`) becomes `OT` and the output path stays in `out/deid`, and a forged UID in the path is refused; and that a file that is not DICOM is refused. Five more check that `annex_e1.py` stops when PS3.15 is incomplete or another edition, or its table has another column, an unknown action or a missing cell. The identifier check ignores case: "FARAH" in a description is as much a leak as "Farah". It is a function, `leftovers()`, that you can run on any file:

```python
from test_deidentify import leftovers
import pydicom
print(leftovers(pydicom.dcmread("out/deid/RES-2222BBE7E7650ABF/.../CT-....dcm")))   # [] if none is left
```

## Is it enough?

De-identification lowers the risk that someone recognises a patient; it does not remove it. Whether a dataset counts as anonymous depends on the law that applies: in the United States, HIPAA's Safe Harbor list or an expert's determination. This lab's choices fit the second route, not the first: Safe Harbor requires removing every date element except the year and grouping all ages over 89; the tool groups the ages, but its shifted dates are still full dates, so a dataset like this one needs an expert's determination that the risk is very small; in Europe, under the GDPR, data that can be re-identified with a key is pseudonymised, and still personal data. The [analytics and privacy guide](../../analytics/privacy-principles/) covers these principles. In practice: remove what the profile says, keep only what the research needs, check the pixels, control who gets the data, and record what you did.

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

1. Add `StudyDescription` "CT CHEST - FARAH FOLLOW-UP" and an attribute that is easy to forget, `(0010,21B0)` *Additional Patient History* "Seen by Dr Lee", to a copy of a slice, and de-identify it. Check the result with `leftovers()`. What happens to each, and why?

   <details><summary>What you should see</summary>

   Both are gone, and `leftovers()` returns `[]`. `StudyDescription` has the Basic Profile action `X` (remove); only the Clean Descriptors option would keep it, after cleaning. Additional Patient History is in Table E.1-1 too, also `X`. `leftovers()` ignores case, so "FARAH" in the description would have counted as a leak. Look an attribute up in Table E.1-1 before you assume it is safe.

   </details>

2. Give the radiograph a different size (resize its pixels to 400 × 400, and set `Rows` and `Columns`) and run with `--mask-burned-in`. What happens, and is that the right behaviour?

   <details><summary>What you should see</summary>

   It is refused: `pixels may contain identifying text (BurnedInAnnotation YES)`. The known text area is listed for 512 × 512 radiographs only, and for an image the tool does not know it does not guess where the text is. That is right: failing closed sends the image to a person, where masking the wrong rows would release a name.

   </details>

3. De-identify the December CT with two different keys. Could a researcher link the two outputs? Should they be able to?

   <details><summary>What you should see</summary>

   Not by any identifier: the pseudonyms (for example `RES-C3D4096EAF054ADB` and `RES-AA8BD37374836151`), the UIDs and the date shifts all differ. That is intended: two releases made with different keys should not be linkable, except by whoever holds both keys. But what the tool keeps can still link them: `StudyTime` is `093000` in both, the age and sex match, and the pixel data is byte for byte the same. Times, characteristics and pixels can join two releases, or a release and the original, which is why [Dates: shift, together](#dates-shift-together) says to keep times only if the research needs them.

   </details>

## Sources

- NEMA, [DICOM PS3](https://dicom.nema.org/medical/dicom/current/output/html/), written against the 2026c edition (the link goes to the current one, 2026e in December 2026): the parts named on this page. PS3.15 Annex E: E.1.1 and Tables E.1-1 and E.3.4-1, and PS3.16 CID 7050, all checked in 2026e on 25 and 26 December 2026; Table E.1-1 read by `annex_e1.py` from NEMA's [DocBook source of PS3.15](https://dicom.nema.org/medical/dicom/current/source/docbook/part15/). PS3.5 for the form of an age string (AS); PS3.3 C.7.3.1.1.1 for the Modality terms, checked in 2026e on 26 December 2026.
- US HHS, [Guidance on de-identification under the HIPAA Privacy Rule](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html): Safe Harbor and Expert Determination.
- Pei L, et al. *Medical Image De-Identification Benchmark Challenge* (MIDI-B), 2025 ([arxiv.org/abs/2507.23608](https://arxiv.org/abs/2507.23608)); [RSNA DICOM Anonymizer](https://pypi.org/project/rsna-anonymizer/).
- The guide's own runs of `examples/dicom` in the workbench, 21 to 26 December 2026; [Sources](../sources/) lists the versions.
