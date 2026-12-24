---
title: "Capstone: two clinical questions, end to end"
description: "Put the guide together on two real problems, measles surveillance and pre-eclampsia: choose code systems, design four value sets, expand them on tx.fhir.org, validate coded records online and offline, map a clinic's local codes, use a value set in CQL decision support, and publish the local codes on your own server."
sidebar:
  order: 13
  label: "13. Capstone"
---

This part uses everything in the guide on two clinical questions:

- **Measles surveillance.** Has this child had a measles-containing vaccine? Has a suspected case been confirmed by the laboratory?
- **Pre-eclampsia.** Does this pregnant woman have pre-eclampsia, and are her blood pressure and urine protein recorded?

The two are different on purpose. Measles needs products (vaccines) and laboratory tests. Pre-eclampsia needs diagnoses and observations. Between them they use SNOMED CT, LOINC, ICD-10, ICD-11, CVX and ATC.

You will choose code systems, write a value set yourself and compare it with the capstone's, read four finished ones, expand them, check eighteen coded records against them, map a clinic's local codes to standard ones, use a value set in a CQL decision, and optionally publish the clinic's codes on your own server.

The code is in [examples/terminology/capstone](https://github.com/samhq/guides/tree/main/examples/terminology/capstone) (MIT licence). It needs Python 3.11 or later and nothing else: the client, `tx.py` in the folder above, uses only the standard library. Step 5 also needs Node.js 22. Everything shown here was run in December 2026 against tx.fhir.org, with the versions listed in [How to use this guide](../).

```mermaid
flowchart TB
  VS["valuesets/<br/>4 value sets"] --> EXP["expand.py<br/>on tx.fhir.org"] --> EXPECTED["expected/codes.json"]
  REC["records.json<br/>18 coded records"] --> VAL["validate.py"]
  EXPECTED --> VAL
  EXPECTED --> CQL["decision.mjs<br/>(CQL)"]
  EXPECTED --> MAP["map.py"]
  LOCAL["local/<br/>clinic codes + map"] --> MAP
  VAL --> VER["verify.py<br/>(CI)"]
  MAP --> VER
```

From the root of the guides repository (in the workbench you are already there, at `/workspace`):

```bash
cd examples/terminology/capstone
```

Outside the workbench, clone it first with `git clone https://github.com/samhq/guides.git` and `cd guides`.

## Step 1: Design the value sets and expand them

### Choose the code systems

Start from the data elements, not from the code systems ([Part 8](../value-set-design/#start-from-the-purpose)). For each element, the question is: which code systems will real records arrive in?

| Data element | Value set | Code systems | Why |
|---|---|---|---|
| Measles-containing vaccine given | `measles-vaccines` | SNOMED CT, CVX, ATC, ICD-11 | Immunization software uses all four. SNOMED CT for clinical records, CVX from software built for the US market, ATC from medicines systems, ICD-11 extension codes for vaccines in statistics. |
| Laboratory test that confirms measles | `measles-confirmation-tests` | LOINC | Laboratories report in LOINC. |
| Pre-eclampsia diagnosis | `preeclampsia-conditions` | SNOMED CT, ICD-10, ICD-11 | Clinical records use SNOMED CT; hospital statistics use ICD-10 now and ICD-11 increasingly. |
| Observations for pre-eclampsia | `preeclampsia-observations` | LOINC | Blood pressure, urine protein, pregnancy status and the laboratory tests used in assessment. |

These value sets are for **checking data that arrives**, so they accept several code systems. A pick-list in a form would use one ([Part 12](../terminology-in-practice/#forms-capturing-codes-at-the-source)).

### Write the value sets

Write rules where the code system has a good hierarchy, and lists where it does not ([Part 8](../value-set-design/#enumerate-or-write-rules)).

:::tip[Try it first]
Before you read the answer, write the pre-eclampsia value set yourself: a FHIR `ValueSet` with a `url`, a `version` and a `compose`, for pre-eclampsia and its subtypes in SNOMED CT, ICD-10 and ICD-11, without eclampsia. Use [Part 8](../value-set-design/#enumerate-or-write-rules) for the shape of `compose`, [Part 4](../snomed-ct-in-practice/#the-expression-constraint-language) for the SNOMED CT rule, and the ICD-10 and ICD-11 browsers ([Part 6](../icd-10-and-icd-11/)) to find the blocks. Save it outside the capstone's folders, say as `../my-preeclampsia.json`, and check it:

```bash
python3 practice.py valueset ../my-preeclampsia.json
```

The script expands yours and the capstone's on the server and lists, for each code system, the codes only in yours and the codes missing from yours (ICD-11 codes are counted in both forms, entity id and short code). Most first attempts are missing something; the answer below says what, and why it matters.
:::

The pre-eclampsia value set is four rules and one listed code:

```json
"compose": {
  "include": [
    { "system": "http://snomed.info/sct",
      "filter": [{ "property": "constraint", "op": "=", "value": "<< 398254007 |Pre-eclampsia|" }] },
    { "system": "http://hl7.org/fhir/sid/icd-10",
      "filter": [{ "property": "concept", "op": "is-a", "value": "O14" }] },
    { "system": "http://hl7.org/fhir/sid/icd-10",
      "concept": [{ "code": "O11", "display": "Pre-eclampsia superimposed on chronic hypertension" }] },
    { "system": "http://id.who.int/icd/release/11/mms",
      "filter": [{ "property": "concept", "op": "is-a", "value": "JA24" }] },
    { "system": "http://id.who.int/icd/release/11/mms",
      "filter": [{ "property": "concept", "op": "is-a", "value": "JA21" }] }
  ]
}
```

Why the extra ICD codes? SNOMED CT's rule `<< 398254007` includes pre-eclampsia that develops in a woman who already had high blood pressure, because SNOMED CT files that condition under pre-eclampsia. ICD-10 and ICD-11 file it in a block of their own, `O11` and `JA21`, outside `O14` and `JA24`. A value set with only `O14` and `JA24` would count that woman as having pre-eclampsia if her record arrived in SNOMED CT, and not if it arrived in ICD. The same question, for the same patient, would get two answers depending on the sender. A hierarchy in one code system does not line up with the blocks of another: check each boundary in every system, and write down what you decided.

Its description says that, and that eclampsia is deliberately left out. In SNOMED CT, Eclampsia (15938005) is not under Pre-eclampsia ([Part 2](../core-ideas/)). A decision about pre-eclampsia might well want eclampsia too, but that is a choice to make on purpose and write down, not to fall into ([Part 8](../value-set-design/#document-the-value-set)).

The measles vaccine value set mixes rules and a list. SNOMED CT uses the rule `<< 836382004 |Measles morbillivirus antigen-containing vaccine product|`, ATC uses is-a `J07BD`, and ICD-11 uses is-a `XM28X5`. CVX has no useful hierarchy, so its four codes are listed: 03 MMR, 04 M/R, 05 measles and 94 MMRV.

The measles confirmation value set is a rule over LOINC parts: every test whose component is measles virus IgM antibody (LP39008-5) or measles virus RNA (LP39010-1). It leaves out IgG tests on purpose. IgG shows immunity, from vaccination or past infection, and does not confirm a current case ([Part 5](../loinc/)).

### Expand them

`expand.py` sends each value set to tx.fhir.org's `$expand` and saves the result in `out/`. The `out/` folder is not in the repository, because its SNOMED CT lists are worked out from SNOMED CT's hierarchy. Codes and preferred terms are in the free Global Patient Set; which concepts fall under another is not, and a list made from the hierarchy is exactly that information ([Part 4](../snomed-ct-in-practice/#licensing)). So the repository does not publish those lists, and you produce them yourself when you run this step.

:::caution[Licences for the SNOMED CT rules]
The SNOMED CT rule `<< 836382004` asks the server to walk SNOMED CT's hierarchy, which is licensed content outside the free Global Patient Set. tx.fhir.org gives you no licence to it; whether you may run this step depends on where you are ([Part 4](../snomed-ct-in-practice/#following-this-guides-labs) explains). Running value sets like these in a real system needs an Affiliate Licence: free in SNOMED International member countries, with fees in many others ([Part 4](../snomed-ct-in-practice/#licensing)). The ICD-11 and ATC rules have their owners' terms too ([Part 6](../icd-10-and-icd-11/#licence), [Part 7](../other-code-systems/#atc-medicines-by-class)).
:::

```bash
python3 expand.py
```

```text
server: https://tx.fhir.org/r4

measles-confirmation-tests: 28 codes
  LOINC      28
  LOINC     version 2.83

measles-vaccines: 27 codes
  ATC         6
  CVX         4
  ICD-11      6
  SNOMED CT  11
  SNOMED CT version http://snomed.info/sct/900000000000207008/version/20260701
  CVX       version 20250715
  ATC       version 2026
  ICD-11    version 2026-01

preeclampsia-conditions: 20 codes
  ICD-10      6
  ICD-11      6
  SNOMED CT   8
  SNOMED CT version http://snomed.info/sct/900000000000207008/version/20260701
  ICD-10    version 2019-covid-expanded
  ICD-11    version 2026-01

preeclampsia-observations: 7 codes
  LOINC       7
  LOINC     version 2.83
```

Read the expansions before trusting them. Two things are worth checking here:

- **The SNOMED CT vaccine rule gives 11 concepts**, including the live attenuated measles vaccines. A query on the active ingredient alone would miss them, because their ingredient is a narrower concept ([Part 4](../snomed-ct-in-practice/#queries-over-attributes)). The hierarchy rule catches them.
- **ICD-11 codes come back as entity ids**, such as `479404771`, with the short code (`JA24.1`) in an extension, R4's way of carrying the R5 expansion property `classificationCode` ([Part 6](../icd-10-and-icd-11/#icd-11-in-fhir)). Records may use either form.

`python3 expand.py --update-expected` writes the codes, without names, to `expected/codes.json`, which the offline steps and CI use. For ICD-11 it stores both forms of each code, so that offline checks accept either. For SNOMED CT it keeps only the codes the records and the clinic map use, a few individual facts, and the size of each SNOMED CT list (11 and 8), so that a check can tell when a new release changes the list without the repository publishing it.

## Step 2: Validate coded records

`records.json` holds eighteen coded records, written to look like data from several systems. Some are right, and some have the mistakes that real data has. `validate.py` checks each one against its value set with `$validate-code` ([Part 10](../terminology-server-operations/#validate-code-is-this-code-valid-here)), sending the value set in the request.

```bash
python3 validate.py
```

```text
checking against the server https://tx.fhir.org/r4

imm-1  SNOMED CT 2241000221103  valid             MMR, SNOMED CT product
imm-2  CVX       03             valid             MMR, CVX
imm-3  CVX       05             valid             Monovalent measles, CVX (a retired vaccine, but a valid code)
imm-4  ATC       J07BD52        valid             MMR, ATC
imm-5  ICD-11    XM8TF3         valid             MMR, ICD-11 extension code
                               normalised to 87842213
imm-6  SNOMED CT 14189004       not in value set  The disease, not the vaccine
imm-7  SNOMED CT 836382004      wrong display     Right code, wrong display
                               record says 'MMR vaccine', code system says 'Measles morbillivirus antigen-containing vaccine product'
imm-8  local     MR             not in value set  A local code, before mapping
lab-1  LOINC     35276-5        valid             Measles IgM, serum
lab-2  LOINC     108106-6       valid             Measles RNA, throat
lab-3  LOINC     35275-7        not in value set  Measles IgG: shows immunity, does not confirm a case
dx-1   SNOMED CT 46764007       valid             Severe pre-eclampsia, SNOMED CT
dx-2   ICD-10    O14.1          valid             Severe pre-eclampsia, ICD-10
dx-3   ICD-11    JA24.1         valid             Severe pre-eclampsia, ICD-11
                               normalised to 479404771
dx-4   SNOMED CT 15938005       not in value set  Eclampsia: excluded by design
dx-5   ICD-10    O14            valid             An ICD-10 category with subdivisions
obs-1  LOINC     8480-6         valid             Systolic blood pressure
obs-2  LOINC     8480-6         wrong display     Systolic blood pressure, with a local display
                               record says 'Systolic BP', code system says 'Systolic blood pressure'
```

What the results show:

- **imm-6**: `14189004` is Measles, the disease. Someone picked the wrong concept from a search. The code is valid SNOMED CT, but it is not a vaccine, and only the value set catches the mistake.
- **imm-7**: the code is right, but the display “MMR vaccine” is wrong for it. `836382004` covers any measles-containing vaccine, not MMR specifically. Was the code chosen too broadly, or was the display typed by hand? You cannot tell from the record. That is why a wrong display is worth flagging.
- **imm-8**: a local code arrived without being mapped. Step 3 fixes this.
- **lab-3**: a valid LOINC code for a test that is not in the set, by design.
- **dx-3 and imm-5**: the server accepts ICD-11 short codes and tells you the entity id it normalised them to.
- **dx-5**: `O14` is an ICD-10 category that has subdivisions (O14.0, O14.1, O14.2 and O14.9). The server accepts it, because it is in the code system and the value set. Many ICD-10 reporting rules want the most specific code available. If yours do, add that check yourself ([Part 6](../icd-10-and-icd-11/#icd-10)).
- **obs-2**: a local display on a standard code. Common, and harmless if the code is right. Your pipeline decides whether this is a warning or nothing ([Part 12](../terminology-in-practice/#validation-in-a-data-pipeline)).

Now the same check offline, from `expected/codes.json`:

```bash
python3 validate.py --offline
```

The results are the same for every record except two: imm-7 and obs-2 come out `valid`. The “normalised to” notes for imm-5 and dx-3 also disappear, because only the server knows both forms of an ICD-11 code. An offline code list can say whether a code is in the set, but it does not hold displays, so it cannot catch a wrong one. That is the price of working offline ([Part 11](../running-a-terminology-server/#offline-use-and-expansions-done-in-advance)): store displays with your expansions if you need that check.

## Step 3: Map the clinic's local codes

A clinic called Riverside sends data with its own codes: fifteen of them, in `local/clinic-codes.csv`, for vaccines, laboratory tests, blood pressure and diagnoses. The map to standard codes is a FHIR `ConceptMap` in `local/conceptmap.json` ([Part 9](../mapping/#the-fhir-conceptmap)), and the clinic's codes are a FHIR `CodeSystem` in `local/codesystem.json`.

`map.py` translates every clinic code with the map, then checks every target: that it exists on the server, that its display matches, and that it is in the value set where the target is needed.

```bash
python3 map.py
```

```text
MR         Measles-rubella vaccine              equivalent SNOMED CT 2231000221105  in measles-vaccines
MMR        MMR vaccine                          equivalent SNOMED CT 2241000221103  in measles-vaccines
MEAS       Measles vaccine (monovalent)         equivalent SNOMED CT 871766009      in measles-vaccines
MCV-UNK    Measles vaccine - type not recorded  equivalent SNOMED CT 836382004      in measles-vaccines
PENTA      Pentavalent vaccine (DTP-HepB-Hib)   unmatched  SNOMED CT -              no target (out of scope)
LAB-MIGM   Measles IgM ELISA (serum)            equivalent LOINC     35276-5        in measles-confirmation-tests
LAB-MPCR   Measles PCR (throat swab)            equivalent LOINC     108106-6       in measles-confirmation-tests
LAB-MIGG   Measles IgG (immunity check)         equivalent LOINC     35275-7        valid code; not needed in a value set
BP-SYS     Systolic BP                          equivalent LOINC     8480-6         in preeclampsia-observations
BP-DIA     Diastolic BP                         equivalent LOINC     8462-4         in preeclampsia-observations
UPROT      Urine protein (dipstick)             equivalent LOINC     20454-5        in preeclampsia-observations
DX-PE      Pre-eclampsia                        equivalent SNOMED CT 398254007      in preeclampsia-conditions
DX-PE-SEV  Severe pre-eclampsia                 equivalent SNOMED CT 46764007       in preeclampsia-conditions
DX-ECL     Eclampsia                            equivalent SNOMED CT 15938005       valid code; not needed in a value set
DX-PIH     Toxaemia of pregnancy                narrower   SNOMED CT 48194001       valid code; not needed in a value set

All 15 local codes are mapped or marked unmatched, and every target checks out on the server.
```

Look at the decisions the map records, each with a comment in the ConceptMap:

- **MCV-UNK**, “type not recorded”, maps to the general measles vaccine concept, not to MMR. The record does not say which vaccine was given, and the map must not add detail that is not there.
- **PENTA** is `unmatched`. It is a real vaccine, but outside this project's scope. Marking it unmatched says “we looked, and chose not to map it”, which is different from forgetting it.
- **DX-PIH**, “Toxaemia of pregnancy”, maps to Pregnancy-induced hypertension with the relationship `narrower`: the clinic used the code for any raised blood pressure in pregnancy, and the target leaves out hypertension that began before the pregnancy, so it says more than some records did. It is not mapped to pre-eclampsia, because nobody can tell from the code alone which patients had pre-eclampsia, and the comment asks for a review ([Part 9](../mapping/#saying-how-source-and-target-relate)).
- **LAB-MPCR** says “throat swab”, so it maps to the throat specimen code `108106-6`. (LOINC names PCR by its method class, *NAA with probe detection*: nucleic acid amplification, which is what PCR does.) A PCR test on urine or another specimen would have a different LOINC code ([Part 5](../loinc/#how-to-search-loinc)).

`python3 map.py --offline` checks only that each target is in its value set, using `expected/codes.json`, with no network. It cannot check that a target exists or that its display is right.

Try breaking it. Change the target of `LAB-MIGM` in `local/conceptmap.json` from `35276-5` (IgM) to `35275-7` (IgG) and run `python3 map.py --offline`:

```text
Problems:
  LAB-MIGM: target 35275-7 is not in measles-confirmation-tests
```

The script exits with an error. A map that silently sent IgG results into measles case confirmation would make every vaccinated child look like a confirmed case. This check is what stops it. Undo your change with `git checkout local/conceptmap.json`.

### Your turn: map two more codes

The clinic has two codes the map does not cover yet, in `practice/codes.csv`:

```text
code,display,used_for,needed_in
DX-HELLP,HELLP syndrome,diagnosis,preeclampsia-conditions
LAB-MPCR-U,Measles PCR (urine),lab test,measles-confirmation-tests
```

Find a standard code for each yourself: search SNOMED CT for the diagnosis ([Part 4](../snomed-ct-in-practice/#searching-snomed-ct)) and LOINC for the test ([Part 5](../loinc/#how-to-search-loinc)). Then write a small `ConceptMap` with one group per target code system, in the shape of `local/conceptmap.json`, save it outside the capstone's folders, and check it:

```bash
python3 practice.py map ../my-map.json
```

For each code the script checks that the target exists, that your display is the code system's, that the target is in the value set the code is needed in, and that you said `equivalent`. It prints `ok` or `FAIL` with the reason, and exits with an error until both are right.

<details><summary>What you should see, and the answers</summary>

```text
DX-HELLP   ok    SNOMED CT 95605009
LAB-MPCR-U ok    LOINC 86577-4

Your map is right.
```

`95605009 |HELLP syndrome|` and `86577-4`, *Measles virus RNA [Presence] in Urine by NAA with probe detection*. The LOINC search also offers `LP378668-0`, *Measles virus RNA | Urine | Microbiology*; that is a LOINC part, not an observation code, and the script answers `FAIL ... LP378668-0 is not in measles-confirmation-tests` ([Part 5](../loinc/#how-to-search-loinc)).

</details>

## Step 4: Check everything together

`verify.py` runs the offline checks in one go. CI runs it on every change to the repository, then the online checks below:

```bash
python3 verify.py
```

```text
ok   value set measles-confirmation-tests has a url, a version and a compose
ok   value set measles-vaccines has a url, a version and a compose
ok   value set preeclampsia-conditions has a url, a version and a compose
ok   value set preeclampsia-observations has a url, a version and a compose
ok   offline validation of 18 records matches expected/validation.json
ok   every clinic code is mapped once and every target is in its value set
ok   the map and the clinic code list have the same codes

All checks pass.
```

`python3 verify.py --online` also expands each value set again on the server and compares the result with `expected/codes.json`: every code for LOINC, ICD, ATC and CVX, and for SNOMED CT the number of codes and the few listed ones. In December 2026 everything matched:

```text
ok   expanding measles-confirmation-tests today gives the same non-SNOMED CT codes as expected/codes.json
ok   expanding measles-vaccines today gives the same non-SNOMED CT codes as expected/codes.json
ok   expanding measles-vaccines today gives 11 SNOMED CT codes, including the 4 listed
ok   expanding preeclampsia-conditions today gives the same non-SNOMED CT codes as expected/codes.json
ok   expanding preeclampsia-conditions today gives 8 SNOMED CT codes, including the 2 listed
ok   expanding preeclampsia-observations today gives the same non-SNOMED CT codes as expected/codes.json
```

When a new SNOMED CT or LOINC release changes an expansion, this check fails and tells you which value set changed. Then you decide whether the new codes belong, and update `expected/codes.json` if they do ([Part 8](../value-set-design/#versioning-and-pinning)).

## Step 5: Use a value set in a decision

`decision.mjs` runs a small CQL library, `cql/PreeclampsiaCheck.cql`, that asks whether a patient has a condition in the pre-eclampsia value set that has not been ruled out. The fifth patient's diagnosis has a pre-eclampsia code but `verificationStatus` *refuted*, so the answer is false ([Part 12](../terminology-in-practice/#codes-and-the-record-around-them)). It uses the CQL tools from the CQL guide, so install those once:

```bash
(cd ../../cql && npm ci)
node decision.mjs
```

```text
value set codes from expected/codes.json

pt-1  SNOMED CT 46764007   Has pre-eclampsia: true   Severe pre-eclampsia, SNOMED CT
pt-2  ICD-10 O14.1         Has pre-eclampsia: true   Severe pre-eclampsia, ICD-10
pt-3  ICD-11 JA24.1        Has pre-eclampsia: true   Severe pre-eclampsia, ICD-11 short code
pt-4  SNOMED CT 15938005   Has pre-eclampsia: false  Eclampsia
pt-5  SNOMED CT 46764007   Has pre-eclampsia: false  Severe pre-eclampsia, ruled out (refuted)
```

Then run it with the server's expansion from Step 1 instead, with `node decision.mjs --expansion` (run `expand.py` first; it needs the network). Patient 3 now gets `false`, and the script reports the difference. The server's expansion lists the ICD-11 code only as an entity id, and the CQL engine compares codes as text. [Part 12](../terminology-in-practice/#decision-support-value-sets-in-cql) explains what this means for decision support in production.

## Step 6 (optional): Publish the clinic's codes on your own server

Other systems receiving Riverside's data need to understand its codes. Publish the code system and the map on a FHIR server, and they can use standard operations. Follow the HAPI FHIR steps in [Part 11](../running-a-terminology-server/#running-hapi-fhir-with-your-own-code-systems): one `docker run` (in the workbench, skip it: the `terminology` profile runs the server), then a `PUT` each for `local/codesystem.json` and `local/conceptmap.json`. If you did the lab in [Part 11](../running-a-terminology-server/#running-hapi-fhir-with-your-own-code-systems), both are loaded already.

Then ask the server to translate the unmapped `PENTA`:

```bash
curl -s -H "Accept: application/fhir+json" \
  "http://localhost:8080/fhir/ConceptMap/\$translate?url=https://healthdataguides.com/terminology/ConceptMap/riverside-clinic-to-standard&system=https://healthdataguides.com/terminology/CodeSystem/riverside-clinic&code=PENTA"
```

```json
{ "resourceType": "Parameters", "parameter": [
    { "name": "result", "valueBoolean": false },
    { "name": "message", "valueString": "Only negative matches found" },
    { "name": "match", "part": [
        { "name": "equivalence", "valueCode": "unmatched" },
        { "name": "concept", "valueCoding": { "system": "http://snomed.info/sct" } },
        { "name": "source", "valueUri": "https://healthdataguides.com/terminology/ConceptMap/riverside-clinic-to-standard" } ] } ] }
```

The receiving system learns that Riverside looked at PENTA and recorded no SNOMED CT target, which is more useful than silence. When you are done, `docker rm -f hapi` (in the workbench, leave the profile's server running).

## Things to try

Run these in `examples/terminology/capstone`. Exercises 2 and 4 edit tracked files; each says how to undo the change.

1. **Pin an older LOINC version.** Expand `measles-confirmation-tests` with the parameter `system-version` set to `http://loinc.org|2.77`, using `tx.expand` as in [Part 12](../terminology-in-practice/#indicators-counting-the-same-thing-every-time), and compare the codes with today's expansion. Which laboratory codes would an indicator built on 2.77 miss?

   <details><summary>What you should see</summary>

   21 codes instead of 28. The seven missing are codes added to LOINC after 2.77: measles RNA in throat, blood and saliva, IgM in saliva and in cerebrospinal fluid, an IgM measurement in serum, and a molecular test on an unspecified specimen (`108106-6`, `108107-4`, `108194-2`, `108192-6`, `110914-9`, `111281-2`, `114854-3`). A laboratory that adopted the new throat-swab PCR code would vanish from an indicator pinned to 2.77, while its tests still happened.

   </details>

2. **Include eclampsia.** Add `<< 15938005 |Eclampsia|` to the SNOMED CT part of `valuesets/preeclampsia-conditions.json` (a second include with the same `filter` shape). Then run `python3 expand.py --update-expected`, `python3 validate.py --offline`, `node decision.mjs` and `python3 verify.py`. Which records and patients change, and which checks fail? Undo with `git checkout valuesets/ expected/`.

   <details><summary>What you should see</summary>

   The value set grows from 20 to 27 codes (15 SNOMED CT concepts instead of 8). Record `dx-4`, eclampsia, becomes `valid`, and patient `pt-4` now has pre-eclampsia: `true`. `decision.mjs` reports `1 patient(s) did not get the expected answer.` and `verify.py` prints `FAIL offline validation of 18 records matches expected/validation.json`, because the expected results still say eclampsia is out. That is the point of the checks: a boundary change is caught, and to make it on purpose you would update the expected results and the value set's description together. To be consistent you would also add ICD-10 `O15` and ICD-11 `JA25`, both titled *Eclampsia*, or the same patient would count in SNOMED CT and not in ICD.

   </details>

3. **Check units.** The value set check works for units too. In the `examples/terminology` folder, validate `mm[Hg]` and `mmHg` against a value set of all UCUM codes:

   ```python
   import tx
   ucum = {"resourceType": "ValueSet", "compose": {"include": [{"system": "http://unitsofmeasure.org"}]}}
   for unit in ["mm[Hg]", "mmHg"]:
       print(unit, tx.validate_code(ucum, "http://unitsofmeasure.org", unit)["result"])
   ```

   <details><summary>What you should see</summary>

   `mm[Hg] [True]` and `mmHg [False]`. A blood pressure record with the unit code `mmHg` would pass a check that looks only at the number, and fail here ([Part 7](../other-code-systems/#ucum-units-of-measure)).

   </details>

4. **Run against another server.** Set `TX` to the workbench's HAPI FHIR server and expand the value sets: `TX=http://localhost:8080/fhir python3 expand.py`. What happens, and why?

   <details><summary>What you should see</summary>

   The script stops with `HTTP 400: HAPI-0888: HAPI-0702: Unable to expand ValueSet because CodeSystem could not be found: http://loinc.org`. The local server holds only what you loaded into it in [Part 11](../running-a-terminology-server/#running-hapi-fhir-with-your-own-code-systems), the clinic's codes; it has no LOINC, SNOMED CT or ICD. The same request works on one server and fails on another because of what each holds, which is why the first request to a new server should be `metadata?mode=terminology` ([Part 10](../terminology-server-operations/#first-ask-the-server-what-it-has)). Nothing to undo.

   </details>

## Sources

- The capstone code, run in December 2026 against tx.fhir.org (FHIRsmith 1.2.1) with SNOMED CT International Edition 20260701, LOINC 2.83 (and 2.77), ICD-10 2019-covid-expanded, ICD-11 MMS 2026-01, CVX 20250715 and ATC 2026; HAPI FHIR v9.0.0 for step 6.
- HL7, FHIR R4, `ValueSet/$expand`, `ValueSet/$validate-code` and `ConceptMap/$translate` ([hl7.org/fhir/R4/terminology-service.html](https://hl7.org/fhir/R4/terminology-service.html)).
- SNOMED International, SNOMED CT browser ([browser.ihtsdotools.org](https://browser.ihtsdotools.org/)); LOINC search ([loinc.org/search](https://loinc.org/search/)); WHO ICD-11 browser ([icd.who.int/browse](https://icd.who.int/browse/2026-01/mms/en)).
- WHO, *Measles: Vaccine-Preventable Diseases Surveillance Standards* (2018), case confirmation ([who.int](https://www.who.int/publications/m/item/vaccine-preventable-diseases-surveillance-standards-measles)); *Manual for the Laboratory-based Surveillance of Measles, Rubella, and Congenital Rubella Syndrome*, chapter 4, IgM detection for confirmation and IgG interpretation ([who.int](https://www.who.int/docs/default-source/immunization/vpd_surveillance/lab_networks/measles_rubella/manual/part-4.pdf)).
