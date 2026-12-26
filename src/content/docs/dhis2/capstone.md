---
title: "Capstone: measles doses from FHIR to DHIS2"
description: "End to end: compute first measles doses from FHIR immunization records, in Python and in CQL, map them to DHIS2 cells, dry-run, send to your copy of the demo, read back, and tidy up."
sidebar:
  order: 14
  label: "14. Capstone"
---

This part builds the whole thing. Starting from FHIR records of children vaccinated at Ngelehun CHC, it computes the November 2026 numbers for **Measles doses given**, dry-runs them against the public demo, sends them to your own copy of the demo as a data value set, and checks that they arrived. The numerator of the demo's **Measles Coverage <1y** indicator is then right, and DHIS2 does the rest.

The computation is written twice: once in plain **Python**, and once in **CQL**, the language WHO SMART Guidelines use for their indicators. Use whichever fits your stack. A test checks that both give exactly the same answer.

All the code is in [examples/dhis2/capstone](https://github.com/samhq/guides/tree/main/examples/dhis2/capstone). Everything shown here was run against DHIS2 2.43.3 on 19 December 2026.

```mermaid
flowchart LR
  R["fhir/records.json<br/>18 children"] --> PY["doses.py"]
  R --> CQ["MeaslesDosesDHIS2.cql"]
  PY --> ROWS["dose rows"]
  CQ --> ROWS
  ROWS --> B["build_report.py<br/>+ mapping.json"]
  B --> DVS["data value set"]
  B --> U["not-sent list"]
  DVS --> S["send.py<br/>preflight, dry run,<br/>send, read back"]
  S --> D[("your copy of<br/>the DHIS2 demo")]
```

## What we are computing

From [Part 6](../category-model-in-practice/#the-mapping-table) and [Part 12](../dhis2-and-fhir/#who-smart-guidelines-measures-and-dhis2-indicators), the rules are:

- **Which doses count.** Following WHO IMMZ.IND.12: the Immunization is `completed`, not subpotent, its dose number is 1, and it was given in the reporting month. Two deliberate differences. First, the vaccine must be in this capstone's own *measles-containing vaccines* value set, which includes measles-only vaccine, because the DHIS2 data element counts measles doses. WHO's indicator uses *Measles and rubella-containing vaccines* (MR, MMR and MMRV), so a country using measles-only vaccine would get a WHO numerator of zero. Second, the dose number may be recorded either as an integer (`doseNumberPositiveInt`) or as a string (`doseNumberString`): the CQL's `Coalesce` below accepts both. WHO's logic matches only the string `'1'` ([Part 12](../dhis2-and-fhir/#who-smart-guidelines-measures-and-dhis2-indicators)), and every test record here uses the integer.
- **Which cell.** Following DHIS2: *Fixed* if the encounter class is `AMB` (ambulatory), *Outreach* if it is `FLD` (field); *<1y* if the child was under 12 whole months old on the day of the dose, otherwise *>1y*.
- **Which org unit.** The Location where the dose was given carries the DHIS2 org unit code as an identifier; `mapping.json` turns the code into the UID.
- **Anything else is not sent** and is listed for follow-up.

## The test records

`fhir/records.json` holds 18 children, one FHIR Bundle each, with a Patient, a Location, and an Encounter and Immunization per dose. Each child tests one rule:

| Child | Born | Dose | Session | Expected |
|---|---|---|---|---|
| Aminata | 2026-01-10 | MCV1, 5 Nov | AMB | Fixed, <1y |
| Fatmata | 2025-12-20 | MCV1, 12 Nov | AMB | Fixed, <1y |
| Ibrahim | 2025-11-30 | MCV1, 29 Nov | AMB | Fixed, <1y: one day short of 12 months |
| Mohamed | 2026-02-03 | MCV1, 18 Nov | FLD | Outreach, <1y |
| Hawa | 2025-12-01 | MCV1 (measles-only vaccine), 20 Nov | FLD | Outreach, <1y |
| Abu | 2025-11-15 | MCV1, 15 Nov | AMB | Fixed, >1y: exactly 12 months |
| Mariama | 2024-08-08 | MCV1, 22 Nov | FLD | Outreach, >1y |
| Kadiatu | 2025-01-14 | MCV1 in Feb, MCV2 on 10 Nov | AMB | not counted: second dose |
| Sorie | 2026-01-25 | MCV1, 31 Oct | AMB | not counted: October |
| Isata | 2026-02-14 | status `not-done`, 14 Nov | AMB | not counted: not given |
| Musu | 2026-09-02 | PCV, 9 Nov | AMB | not counted: not a measles vaccine |
| Alusine | 2026-01-30 | MCV1, 25 Nov | HH (home) | **not sent**: unknown session type |
| Yusufu | none | MCV1, 26 Nov | AMB | **not sent**: unknown age |
| Fatou | 2026-02-20 | MCV1, 1 Nov, date only, at Njandama MCHP | FLD | **not sent**: facility not in the mapping; a date without a time on the first day still counts |
| Kumba | 2026-01-05 | MCV1, 1 Dec, date only | AMB | not counted: December |
| Lansana | 2026-01-18 | MCV1, “2026-11” (no day) | AMB | not counted: the day is unknown |
| Memuna | “2026-02” (no day) | MCV1, 20 Nov | AMB | **not sent**: age unknown |
| Zainab | 2025-12-31 | MCV1, 30 Nov, at Njandama MCHP | AMB | **not sent**: facility not in the mapping; 11 months old, because 30 November is the last day of the month |

So the expected report is **3** Fixed <1y, **2** Outreach <1y, **1** Fixed >1y and **1** Outreach >1y, with five doses held back.

Here is the Immunization for Mohamed (the full Bundle also has his Patient, the Location and the Encounter with class `FLD`):

```json
{
  "resourceType": "Immunization",
  "id": "mohamed-mcv1",
  "status": "completed",
  "vaccineCode": { "coding": [{ "system": "http://hl7.org/fhir/sid/cvx", "code": "04", "display": "M/R" }] },
  "patient": { "reference": "Patient/mohamed" },
  "encounter": { "reference": "Encounter/mohamed-mcv1-enc" },
  "occurrenceDateTime": "2026-11-18T08:30:00Z",
  "location": { "reference": "Location/ngelehun-chc" },
  "protocolApplied": [{ "doseNumberPositiveInt": 1 }]
}
```

The vaccine codes are **CVX** codes, the US CDC vaccine code system that FHIR examples commonly use: 03 (MMR, measles, mumps and rubella virus vaccine), 04 (M/R, measles and rubella virus vaccine), 05 (measles virus vaccine) and 94 (MMRV, measles, mumps, rubella and varicella virus vaccine) make up the value set in `valuesets.json`. The records use CDC's short descriptions as displays. CDC marks 04 and 05 as inactive: no longer available for patient administration in the US, but found in historical records. They remain valid codes, and HL7 notes that this status is not a concept status. A real project uses whatever the clinical system sends, often a national list or WHO's codes, and the value set is where that decision lives. The FHIR guide explains [code systems and value sets](../../fhir/terminology/).

## Version 1: CQL

Every command from here on runs in the capstone's folder, in the workbench's tools container:

```bash
cd examples/dhis2/capstone
```

If you have not met CQL, the [CQL guide](../../cql/) starts from zero. The library below uses a handful of its ideas, each with a pointer:

- a **retrieve** with a value set, `[Immunization: "Measles-containing vaccines"]` ([retrieves](../../cql/retrieves-and-contexts/), [terminology](../../cql/terminology-in-cql/));
- **choice types** such as `occurrence` and `doseNumber`, read with `as` ([pitfall 2](../../cql/working-with-fhir-data/#pitfall-2-choice-elements-need-as-or-is));
- following **references** from the Immunization to its Encounter and Location ([following references](../../cql/working-with-fhir-data/#following-references));
- **functions** to keep each rule in one place ([functions](../../cql/functions-libraries-and-reuse/));
- `AgeInMonthsAt`, which counts whole months from the patient's birth date ([dates and ages](../../cql/dates-times-and-intervals/)).

```cql title="MeaslesDosesDHIS2.cql"
/*
 * Library: MeaslesDosesDHIS2
 * First measles doses (MCV1) given at a facility, split the way the DHIS2
 * data element "Measles doses given" (YtbsuPPo010) is split: by session type
 * (fixed or outreach) and by the child's age at the dose (<1y or >1y).
 *
 * The test for a valid dose follows WHO SMART Guidelines IMMZ.IND.12:
 * completed, not subpotent, a measles-containing vaccine, dose number 1,
 * given during the measurement period. Age and place follow DHIS2 instead:
 * age at the dose, and the facility where the dose was given.
 * See https://healthdataguides.com/dhis2/capstone/
 */
library MeaslesDosesDHIS2 version '1.0.0'

using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1'

codesystem "ActCode": 'http://terminology.hl7.org/CodeSystem/v3-ActCode'
valueset "Measles-containing vaccines": 'https://example.org/fhir/ValueSet/measles-containing-vaccines'

code "Ambulatory": 'AMB' from "ActCode"
code "Field": 'FLD' from "ActCode"

// Whole days, so that date-only records and the first and last day of the
// month are treated the same way on every machine.
parameter "Measurement Period" Interval<Date>
  default Interval[@2026-11-01, @2026-12-01)

context Patient

// Doses that count, as in IMMZ.IND.12.
define "MCV1 Doses In Period":
  [Immunization: "Measles-containing vaccines"] I
    where I.status = 'completed'
      and I.isSubpotent is not true
      and exists (I.protocolApplied P where "Dose Number"(P) = 1)
      and "Dose Date"(I) during "Measurement Period"

// One row per dose: where, which session, which age group.
// A null session or age group means the dose cannot be placed in a cell.
define "Dose Rows":
  "MCV1 Doses In Period" I
    return Tuple {
      immunization: I.id,
      facility: "Facility Code"(I),
      session: "Session"(I),
      ageInMonths: "Age In Months"(I),
      ageGroup: "Age Group"(I)
    }

// doseNumber is a choice: positiveInt or string.
define function "Dose Number"(P FHIR.Immunization.ProtocolApplied):
  Coalesce(
    (P.doseNumber as FHIR.positiveInt).value,
    ToInteger((P.doseNumber as FHIR.string).value)
  )

// The DHIS2 org unit code carried on the Location where the dose was given.
define function "Facility Code"(I FHIR.Immunization):
  First(
    [Location] L
      where EndsWith(I.location.reference.value, '/' + L.id.value)
      return First(L.identifier Id
        where Id.system.value = 'https://example.org/dhis2/orgunit-code'
        return Id.value.value)
  )

// Fixed or outreach, from the class of the encounter the dose belongs to.
define function "Session"(I FHIR.Immunization):
  First(
    [Encounter] E
      where EndsWith(I.encounter.reference.value, '/' + E.id.value)
      return
        case
          when E.class ~ "Ambulatory" then 'FIXED'
          when E.class ~ "Field" then 'OUTREACH'
          else null
        end
  )

// The calendar date of the dose, as written in the record (its own offset).
// A partial date such as '2026-11' has no day, gives null, and is not counted.
define function "Dose Date"(I FHIR.Immunization):
  "Full Date"(date from (I.occurrence as FHIR.dateTime))

define function "Full Date"(d Date):
  if day from d is not null then d else null

// Age in whole months on the day of the dose; under 12 months is <1y.
// A missing or partial birth date leaves the age unknown.
define function "Age In Months"(I FHIR.Immunization):
  if "Full Date"(Patient.birthDate.value) is null then null
  else AgeInMonthsAt("Dose Date"(I))

define function "Age Group"(I FHIR.Immunization):
  "Age Group From Months"("Age In Months"(I))

define function "Age Group From Months"(ageInMonths Integer):
  case
    when ageInMonths is null then null
    when ageInMonths < 12 then '<1y'
    else '>1y'
  end
```

The library runs per patient, as CQL libraries do: `"Dose Rows"` gives each child's counted doses with their facility, session and age group. Summing those across children is the job of the program around it. This is the same split a FHIR **Measure** makes between per-patient logic and the population counts in a MeasureReport ([Measure in the CQL guide](../../cql/cql-in-the-fhir-ecosystem/#measure-quality-measures)). We keep the summing in our own code, because the CQL engine used here, `cql-execution`, does not support cross-patient queries.

`compute_cql.mjs` translates the library with the reference translator and runs it with `cql-execution` and `cql-exec-fhir`, the same tooling the CQL guide uses ([existing tooling](../../cql/existing-tooling/)). It passes the reporting month as the `"Measurement Period"` parameter:

```bash
(cd ../../cql && npm ci)          # once
node compute_cql.mjs 2026-11-01 2026-12-01
```

The first line is the CQL translator's start-up message, on stderr; the rows, on stdout, are JSON with one dose per line:

<!-- check-output dir=examples/dhis2/capstone run="node compute_cql.mjs 2026-11-01 2026-12-01" -->
```text
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
[
  { "immunization": "abu-mcv1", "facility": "OU_559", "session": "FIXED", "ageInMonths": 12, "ageGroup": ">1y" },
  { "immunization": "alusine-mcv1", "facility": "OU_559", "session": null, "ageInMonths": 9, "ageGroup": "<1y" },
  { "immunization": "aminata-mcv1", "facility": "OU_559", "session": "FIXED", "ageInMonths": 9, "ageGroup": "<1y" },
  { "immunization": "fatmata-mcv1", "facility": "OU_559", "session": "FIXED", "ageInMonths": 10, "ageGroup": "<1y" },
  { "immunization": "fatou-mcv1", "facility": "OU_167609", "session": "OUTREACH", "ageInMonths": 8, "ageGroup": "<1y" },
  { "immunization": "hawa-mcv1", "facility": "OU_559", "session": "OUTREACH", "ageInMonths": 11, "ageGroup": "<1y" },
  { "immunization": "ibrahim-mcv1", "facility": "OU_559", "session": "FIXED", "ageInMonths": 11, "ageGroup": "<1y" },
  { "immunization": "mariama-mcv1", "facility": "OU_559", "session": "OUTREACH", "ageInMonths": 27, "ageGroup": ">1y" },
  { "immunization": "memuna-mcv1", "facility": "OU_559", "session": "FIXED", "ageInMonths": null, "ageGroup": null },
  { "immunization": "mohamed-mcv1", "facility": "OU_559", "session": "OUTREACH", "ageInMonths": 9, "ageGroup": "<1y" },
  { "immunization": "yusufu-mcv1", "facility": "OU_559", "session": "FIXED", "ageInMonths": null, "ageGroup": null },
  { "immunization": "zainab-mcv1", "facility": "OU_167609", "session": "FIXED", "ageInMonths": 11, "ageGroup": "<1y" }
]
```

Twelve doses pass the WHO-style test. Kadiatu's second dose, Sorie's October dose, Kumba's December dose, Lansana's dose with no day, Isata's dose that was not given and Musu's pneumococcal vaccine are gone.

## Version 2: Python

`doses.py` does the same with the standard library only. The heart of it:

```python title="doses.py (excerpt)"
def recorded_date(text):
    """The calendar date of a FHIR date or dateTime, as written in the record.

    A timestamp keeps its own offset, so "2026-11-30T23:30:00+06:00" is 30 November.
    A partial date ("2026-11") has no day and returns None: it cannot be placed.
    """
    try:
        return date.fromisoformat(text[:10]) if len(text) >= 10 else None
    except ValueError:
        return None


def months_between(born, on):
    """Whole calendar months from born to on, as the CQL engine counts them.

    A month is complete once the day of the month is reached. When the birth day
    does not exist in the later month (born on the 31st, or on 29 February), the
    last day of that month completes it.
    """
    months = (on.year - born.year) * 12 + (on.month - born.month)
    last_day = calendar.monthrange(on.year, on.month)[1]
    if on.day < born.day and on.day != last_day:
        months -= 1
    return months


def is_mcv1_in_period(imm, start, end):
    """start and end are dates; the period runs from start up to, not including, end."""
    codes = {(c.get("system"), c.get("code")) for c in imm.get("vaccineCode", {}).get("coding", [])}
    given_on = recorded_date(imm.get("occurrenceDateTime", ""))
    return (
        imm.get("status") == "completed"
        and imm.get("isSubpotent") is not True
        and bool(codes & MEASLES)
        and any(dose_number(p) == 1 for p in imm.get("protocolApplied", []))
        and given_on is not None
        and start <= given_on < end
    )


def dose_rows(bundles, start, end):
    rows = []
    for bundle in bundles:
        resources = [e["resource"] for e in bundle.get("entry", [])]
        patient = next(r for r in resources if r["resourceType"] == "Patient")
        for imm in (r for r in resources if r["resourceType"] == "Immunization"):
            if not is_mcv1_in_period(imm, start, end):
                continue
            location = by_reference(resources, imm.get("location", {}).get("reference"))
            facility = next((i["value"] for i in (location or {}).get("identifier", [])
                             if i.get("system") == ORG_UNIT_CODE), None)
            encounter = by_reference(resources, imm.get("encounter", {}).get("reference"))
            klass = (encounter or {}).get("class", {})
            session = SESSION_BY_CLASS.get(klass.get("code")) if klass.get("system") == ACT_CODE else None
            months = age_group = None
            born = recorded_date(patient.get("birthDate", ""))
            if born:  # a missing or partial birth date leaves the age unknown
                months = months_between(born, recorded_date(imm["occurrenceDateTime"]))
                age_group = "<1y" if months < 12 else ">1y"
            rows.append({"immunization": imm["id"], "facility": facility, "session": session,
                         "ageInMonths": months, "ageGroup": age_group})
    return sorted(rows, key=lambda r: r["immunization"])
```

Two details deserve attention, because they are where the two versions could quietly disagree:

- **Whole months.** `months_between` counts calendar months: a month is complete once the day of the month is reached, and when the birth day does not exist in the later month (born on the 31st, or on 29 February), the last day of that month completes it. That is how the CQL engine's `AgeInMonthsAt` counts. Ibrahim (born 30 November, vaccinated 29 November a year later) is 11 months old; Abu (born and vaccinated on the 15th) is 12; Zainab (born 31 December, vaccinated 30 November) is 11, because 30 November is the last day of the month. A simpler rule that only subtracts a month when the day is not reached gives Zainab 10, and puts a child born on 29 February in the wrong age group on 28 February the next year. The rows include `ageInMonths` so that the test catches exactly this kind of drift. Dividing days by 30.4 would get even more of them wrong.
- **The period boundary.** The period is a range of whole days, 1 November up to but not including 1 December, and each dose is placed by its calendar date as written in the record. Real data mixes full timestamps with dates that have no time (Fatou, Kumba), and comparing a date against a period measured to the millisecond makes the first and last day uncertain: against a millisecond period, the CQL engine counts Kumba's date-only 1 December dose on a machine set to Dhaka time but not on one set to UTC. Working in whole days in both versions removes that. A timestamp keeps its own offset, so `2026-11-30T23:30:00-05:00` is a November dose. That is right when the source records local time, as in Sierra Leone (which is at UTC anyway); if your source writes everything in UTC and the country is not at UTC, convert to local time first ([Part 13](../designing-an-integration/#periods-and-late-data)). Partial dates such as `2026-11` (Lansana) cannot be placed in a day and are left out; a partial birth date (Memuna) leaves the age unknown.

`python3 doses.py` prints exactly the same twelve rows.

## Proving they agree

`verify.py` runs both versions, compares their rows with `expected/dose-rows-202611.json`, builds a data value set from each and compares it with `expected/dvs-202611.json`. It talks to no server, so it runs in the site's CI on every change:

```text
$ python3 verify.py
ok   python dose rows (12)
ok   python data value set (4 values, 5 not sent)
ok   cql dose rows (12)
ok   cql data value set (4 values, 5 not sent)

Python and CQL agree on the measles report.
```

Keep a test like this whichever version you choose. The expected files are your record of what the agreed definitions mean, case by case.

## Building the data value set

`build_report.py` turns rows into DHIS2 cells with `mapping.json`. It sends every cell for every facility in the mapping, zeros included, so that a resend replaces the last one completely ([Part 13](../designing-an-integration/#make-every-send-a-replacement)):

```bash
python3 build_report.py --period 202611 --out out/dvs.json          # Python
python3 build_report.py --period 202611 --engine cql --out out/dvs.json
```

The doses it cannot place are listed on stderr (the CQL version also prints the translator's start-up line first):

<!-- check-output dir=examples/dhis2/capstone run="python3 build_report.py --period 202611 --out out/dvs.json" -->
```text
not sent: alusine-mcv1 (facility=OU_559, session=None, ageGroup=<1y)
not sent: fatou-mcv1 (facility=OU_167609, session=OUTREACH, ageGroup=<1y)
not sent: memuna-mcv1 (facility=OU_559, session=FIXED, ageGroup=None)
not sent: yusufu-mcv1 (facility=OU_559, session=FIXED, ageGroup=None)
not sent: zainab-mcv1 (facility=OU_167609, session=FIXED, ageGroup=<1y)
```

The report it writes, `out/dvs.json`:

<!-- check-output dir=examples/dhis2/capstone run="cat out/dvs.json" -->
```json title="out/dvs.json"
{
  "dataSet": "BfMAe6Itzgt",
  "period": "202611",
  "attributeOptionCombo": "HllvX50cXC0",
  "dataValues": [
    {
      "dataElement": "YtbsuPPo010",
      "categoryOptionCombo": "Prlt0C1RF0s",
      "value": "3",
      "orgUnit": "DiszpKrYNg8"
    },
    {
      "dataElement": "YtbsuPPo010",
      "categoryOptionCombo": "V6L425pT3A0",
      "value": "2",
      "orgUnit": "DiszpKrYNg8"
    },
    {
      "dataElement": "YtbsuPPo010",
      "categoryOptionCombo": "psbwp3CQEhs",
      "value": "1",
      "orgUnit": "DiszpKrYNg8"
    },
    {
      "dataElement": "YtbsuPPo010",
      "categoryOptionCombo": "hEFKSsPV5et",
      "value": "1",
      "orgUnit": "DiszpKrYNg8"
    }
  ]
}
```

The `dataSet` is there on purpose. Measles doses given is only in Child Health today, but a data element can sit in several data sets with different category combos ([Part 6, example 2](../category-model-in-practice/#example-2-one-data-element-three-different-splits)), and the day someone adds it to a second one, a report without `dataSet` stops working.

## Sending it

`send.py` follows the run sequence from [Part 13](../designing-an-integration/#the-run-sequence). Without flags it stops after the dry run, so it is safe to point at the public demo:

```bash
export DHIS2=https://play.im.dhis2.org/stable-2-43-3
export AUTH=admin:district
python3 send.py out/dvs.json
```

```text
DHIS2 2.43.3 at https://play.im.dhis2.org/stable-2-43-3
Preflight: mapping matches live metadata
Dry run:
  HTTP 200, status SUCCESS, counts {'imported': 0, 'updated': 4, 'ignored': 0, 'deleted': 0}
Dry run only. Add --send to import.
```

The preflight made four calls: system info, with the version and the system calendar, which must be ISO 8601 for these period codes; the data set, its period type and the data element's category combo; that combo's COCs and their options, compared with the mapping; and the org unit, its code, closed date and data set assignment. Any difference stops the run before anything is written.

Then for real. Writing needs a DHIS2 of your own, not the shared demo: the workbench's copy of the demo ([set up on the guide's first page](../#a-copy-of-the-demo-on-your-computer)) has the same metadata, so the mapping works unchanged:

```bash
export DHIS2=http://localhost:8080
python3 send.py out/dvs.json --send
```

```text
DHIS2 2.43.3 at http://localhost:8080
Preflight: mapping matches live metadata
Dry run:
  HTTP 200, status SUCCESS, counts {'imported': 0, 'updated': 4, 'ignored': 0, 'deleted': 0}
Import:
  HTTP 200, status SUCCESS, counts {'imported': 0, 'updated': 4, 'ignored': 0, 'deleted': 0}
Read back: all 4 values stored as sent
```

Two guards keep this safe. `send.py` refuses `--send` and `--delete` when `DHIS2` points at the public demo, whatever you type. And before importing it reads the four target cells: if any already holds a value that another user stored, it lists them and stops, because the send would replace someone else's numbers. That happens if your copy of the demo was downloaded after the demo's dates moved on and November 2026 now has data; choose another period, or add `--overwrite` if replacing them is really what you want.

Both the dry run and the import report four “updated”, whether a cell was new or not: the 2.43 counting from [Part 8](../aggregate-data-exchange/#what-changed-in-243-counts). The read-back is what proves the write; the data value audit tells which cells were created, changed or deleted (`GET /api/audits/dataValue?de=YtbsuPPo010&ou=DiszpKrYNg8&pe=202611`; a cell sent again after a delete shows as `UPDATE`, not `CREATE`). Running `--send` again changes nothing and is safe.

## What DHIS2 does with it

The values are now raw data. The indicator appears after the next analytics run ([Part 10](../analytics/)), which on a national server usually happens overnight. You can predict it. Measles Coverage <1y is `(Fixed <1y + Outreach <1y) / Total population < 1 year × 100`, annualised for a monthly period. Ngelehun CHC's under-one population for 2026 is 143 on the demo, and November has 30 days:

```text
(3 + 2) / 143 × 365 / 30 × 100 = 42.54
```

On your copy you do not have to wait for the night. Rebuild this year's aggregate analytics tables yourself (two to three minutes), wait for the job to finish, then ask:

```bash
curl -s -u $AUTH -X POST "$DHIS2/api/resourceTables/analytics?lastYears=1&skipEvents=true&skipEnrollment=true&skipTrackedEntities=true"
# the answer's response.id is the job id; repeat this until a message has "completed": true
curl -s -u $AUTH "$DHIS2/api/system/tasks/ANALYTICS_TABLE/<job id>"
curl -sg -u $AUTH "$DHIS2/api/analytics?dimension=dx:FbKK4ofIv5R&dimension=pe:202611&filter=ou:DiszpKrYNg8"
```

Wait for the job: until it has finished, analytics answers from the old tables. If you have done the capstone before, those still hold the row from your last run, because deleting the values does not touch the analytics tables until the next rebuild, so an early `42.54` proves nothing. Once the job has finished, the row for November says `42.54`. If it does not, compare the raw values first, then the indicator definition: the integration's job ends at the right numbers in the right cells. CI runs these steps on a copy of the demo on every change (`examples/dhis2/demo/capstone_on_copy.py`).

The held-back doses matter here too. Had Alusine's dose been guessed into a <1y cell, the numerator would be 6 instead of 5: one record moving a small facility's coverage by a fifth. That is the size of error a silent guess can make.

## Tidying up

Remove what you sent from your copy, so the next run starts from the same place:

```bash
python3 send.py out/dvs.json --delete
```

```text
Deleting:
  HTTP 200, status SUCCESS, counts {'imported': 0, 'updated': 0, 'ignored': 0, 'deleted': 4}
```

The values are soft-deleted ([Part 8](../aggregate-data-exchange/#deleting-and-correcting)) and gone from normal reads.

### Cleaning up

When you have finished with the guide, `out/` in this folder and `examples/cql/node_modules` (from `npm ci`) are safe to delete; both are rebuilt when you run the commands again. To remove the copy of the demo and all its data, run this in the `workbench` folder, from a terminal on your computer rather than inside the tools container:

```bash
docker compose --profile dhis2-demo down -v
```

## Where to take it next

- **A real FHIR server.** Replace the file read with FHIR searches, for example `Immunization?date=ge2026-11-01&date=lt2026-12-01&_include=Immunization:patient&_include=Immunization:location`, and group the results per patient. That search does not bring the Encounters, which the session rule needs; fetch them separately (for example `Encounter?_id=` with the ids the Immunizations reference). The FHIR guide covers [search](../../fhir/search/) and [Bulk Data](../../fhir/beyond-basic-rest/#bulk-data-exporting-populations) for large volumes.
- **More facilities and a window.** Add facilities to `mapping.json` and compute the last three months on every run.
- **Quality checks after sending.** Call the validation rule analysis and outlier detection from [Part 11](../data-quality/) on the cells you sent.
- **A MeasureReport in the middle.** Have the computation produce an mADX-style MeasureReport and the sender translate it ([Part 12](../dhis2-and-fhir/#aggregate-data-measurereport-madx-and-adx)), if other programmes need the same interface.
- **The WHO libraries themselves.** The SMART immunization IG's CQL for IMMZ.IND.12 can replace our dose test, with our own functions for session, age at dose and facility. Watch the dose number: WHO's test matches only the string `'1'`, and every record here carries the integer `1`, so the swap as it stands would count nothing on these records, without an error. Either give the records `doseNumberString`, or wrap WHO's test so that it also accepts the integer. The CQL guide's [worked example](../../cql/worked-example/) shows how to package and run libraries on a FHIR server.

## Things to try

1. Edit `mapping.json`: change the facility's UID to `g8upMTyEZGZ`, leave its code as `OU_559`, and run `send.py` without flags against the public demo. Undo the change afterwards with `git checkout mapping.json`.

   <details><summary>What you should see</summary>

   ```text
   Preflight failed:
     org unit g8upMTyEZGZ has code OU_167609, mapping says OU_559
   ```

   `g8upMTyEZGZ` is Njandama MCHP. The preflight stops before the dry run: a mapping that points at the wrong facility never reaches the import.

   </details>

2. Suppose the builder had guessed Alusine's dose into a <1y cell. What would Ngelehun CHC's coverage for November be?

   <details><summary>What you should see</summary>

   (3 + 2 + 1) / 143 × 365 / 30 × 100 = 51.05 %, against 42.54 % without the guess: one record moves the facility's figure by about a fifth.

   </details>

## Sources

- Capstone code and test data: [examples/dhis2/capstone](https://github.com/samhq/guides/tree/main/examples/dhis2/capstone) (MIT licence).
- DHIS2 2.43 Web API documentation, *Data* and *Metadata* ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data.html)).
- WHO SMART Guidelines Immunizations IG 1.0.0, Measure IMMZ.IND.12 and its CQL ([smart.who.int](https://smart.who.int/immunizations/Measure-IMMZIND12.html)), for the dose test.
- HL7 FHIR R4: Immunization, Encounter, Location ([hl7.org/fhir/R4](https://hl7.org/fhir/R4/immunization.html)).
- CDC, CVX vaccine codes, with the meaning of Active and Inactive ([cdc.gov](https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx)), checked 26 December 2026.
- HL7 Terminology, CVX metadata record: "'Status' IS NOT CONCEPT STATUS" ([terminology.hl7.org](https://terminology.hl7.org/ECS_MR-CVX.html)), checked 26 December 2026.
- CQL tooling: the reference translator, `cql-execution` and `cql-exec-fhir` (see the [CQL guide's sources](../../cql/sources/)).
- Preflight and dry-run outputs recorded on the public demo, DHIS2 2.43.3, 19 December 2026, and rechecked there on 26 December 2026; the send, read-back, analytics and delete on the copy of the demo, where CI runs them (`examples/dhis2/demo/capstone_on_copy.py`).
