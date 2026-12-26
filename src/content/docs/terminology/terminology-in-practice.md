---
title: "Terminology in practice"
description: "Terminology in real systems: coded forms, value sets in CQL decision support, codes and their context, languages, indicators over time, checks in a data pipeline, and grouping by hierarchy."
sidebar:
  order: 12
  label: "12. Terminology in practice"
---

The earlier parts covered the code systems, value sets, maps and servers one at a time. In a real system they all meet. A form captures a code, a pipeline checks it, decision support tests it against a value set, an indicator counts it, and an analyst groups it. A mistake at any step carries through to the end.

This part follows a coded item through those steps. Each section is short and links to the guide that covers the step in full. The examples use the capstone's value sets ([Part 13](../capstone/)) and tx.fhir.org as it was in December 2026.

## Forms: capturing codes at the source

Most coded data starts in a form. Coding at the source is cheaper and more accurate than coding free text later, because the person who knows what was meant is the one choosing.

**Code the question as well as the answer.** A question “Protein in urine (dipstick)” coded with LOINC 20454-5 means the same thing in every form that uses it, whatever the label says. For many questions LOINC also has an answer list ([Part 5](../loinc/#answer-lists)). Reusing it saves designing your own.

**Bind every pick-list to a value set.** In a FHIR `Questionnaire` there are three ways to give an item its answers. They cannot be combined on one item:

- `answerOption` lists the answers inside the questionnaire. Use it for short lists that belong to this form only.
- `answerValueSet` points to a value set by URL. Use it for anything shared, long or maintained elsewhere: the form then follows updates to the value set.
- `answerExpression`, an extension from HL7's Structured Data Capture (SDC) implementation guide for forms, computes the answers at run time.

```json
{
  "linkId": "diagnosis",
  "text": "Hypertensive disorder of pregnancy",
  "type": "choice",
  "answerValueSet": "https://healthdataguides.com/terminology/ValueSet/preeclampsia-conditions"
}
```

**Use one code system per pick-list.** The capstone's pre-eclampsia value set holds SNOMED CT, ICD-10 and ICD-11 codes, because records arrive coded in all three. That is right for checking incoming data, and wrong for a pick-list: a clinician could see the same condition up to three times, once from each system. A form should offer one system's codes. Where data from several systems has to be accepted, use a separate value set for checking ([Part 8](../value-set-design/#one-code-system-or-several)).

**Search long lists as the user types.** Nobody scrolls through thousands of SNOMED CT concepts. A form can call `$expand` with a `filter` parameter on each keystroke and show the matches. Here “sev” typed into a field bound to the pre-eclampsia hierarchy:

```bash
curl -s -H "Accept: application/fhir+json" \
  "https://tx.fhir.org/r4/ValueSet/\$expand?url=http://snomed.info/sct?fhir_vs=ecl/%3C%3C%20398254007&filter=sev&count=5"
```

The expansion holds one match; without the filter it holds eight concepts. (It is a query on SNOMED CT's hierarchy, so the guide gives the counts, not the codes: see [Following this guide's labs](../snomed-ct-in-practice/#following-this-guides-labs).) The Structured Data Capture (SDC) implementation guide lets a questionnaire name the server to ask, with the core extension `http://hl7.org/fhir/StructureDefinition/preferredTerminologyServer`. SDC's own `sdc-questionnaire-preferredTerminologyServer` extension, used in older questionnaires, is now deprecated in favour of it.

**Store what was chosen, in full.** Save the system, the code and the display shown to the user, and the code system version if you have it. Keep the display as it was: it records what the clinician saw, even if the official display changes later. If the user could not find a code and typed text instead, store the text with no coding rather than forcing the nearest code. A wrong code is harder to find and fix than an honest gap.

Forms in DHIS2 use **option sets** for coded answers. The DHIS2 integration toolkit can express option sets as FHIR value sets ([DHIS2 guide, Part 12](../../dhis2/dhis2-and-fhir/)). The WHO SMART Guidelines build their data capture on SDC questionnaires bound to the data dictionary's value sets ([WHO SMART Guidelines guide, Part 9](../../smart/data-capture/)).

## Decision support: value sets in CQL

Decision support asks questions like “does this patient have pre-eclampsia?”. In CQL (Clinical Quality Language, the HL7 language for clinical logic) the question names a value set, never a single code ([CQL guide, Part 10](../../cql/terminology-in-cql/#declaring-terminology)):

```cql
valueset "Pre-eclampsia": 'https://healthdataguides.com/terminology/ValueSet/preeclampsia-conditions'

codesystem "ConditionVerificationStatus": 'http://terminology.hl7.org/CodeSystem/condition-ver-status'
code "refuted": 'refuted' from "ConditionVerificationStatus"
code "entered-in-error": 'entered-in-error' from "ConditionVerificationStatus"

context Patient

define "Has pre-eclampsia":
  exists ([Condition: "Pre-eclampsia"] C
    where not (C.verificationStatus ~ "refuted" or C.verificationStatus ~ "entered-in-error"))
```

The `where` clause is not about terminology, and that is the point: the code says *what* the condition is, and another element says *whether it is true*. The next section comes back to it.

The CQL engine does not read the value set's rules. It needs the list of codes: an expansion, from a terminology server or shipped with the logic ([CQL guide](../../cql/terminology-in-cql/#how-value-sets-get-expanded)). It then compares each record's system and code with that list, exactly, as text. Whatever is wrong with the expansion is wrong with the decision.

The capstone's `decision.mjs` runs this library against five patients, using the CQL tools from the CQL guide. The first run gives the engine the capstone's own code list, `expected/codes.json`, which holds each ICD-11 code in both forms: the entity id and the short code ([Part 6](../icd-10-and-icd-11/#icd-11-in-fhir)). It holds no SNOMED CT codes, because those lists come from SNOMED CT's hierarchy ([Part 13](../capstone/#expand-them)), so for the two patients coded in SNOMED CT the script does not decide: it says *not checked offline* rather than answering `false`. From `examples/terminology/capstone` (outside the workbench, first install the CQL tools once, as in [Part 13, step 5](../capstone/#step-5-use-a-value-set-in-a-decision)):

```bash
node decision.mjs
```

<!-- check-output dir=examples/terminology/capstone run='node decision.mjs' -->
```text
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
value set codes from expected/codes.json

pt-1  SNOMED CT 46764007   not checked offline (SNOMED CT: run online)  Severe pre-eclampsia, SNOMED CT
pt-2  ICD-10 O14.1         Has pre-eclampsia: true   Severe pre-eclampsia, ICD-10
pt-3  ICD-11 JA24.1        Has pre-eclampsia: true   Severe pre-eclampsia, ICD-11 short code
pt-4  SNOMED CT 15938005   not checked offline (SNOMED CT: run online)  Eclampsia
pt-5  ICD-10 O14.1         Has pre-eclampsia: false  Severe pre-eclampsia, ICD-10, ruled out (refuted)

2 patient(s) not checked: run expand.py, then node decision.mjs --expansion.
```

The second run gives the engine tx.fhir.org's expansion, as it is. From `examples/terminology/capstone`, after `python3 expand.py` (it needs the network):

```bash
node decision.mjs --expansion
```

<!-- check-output dir=examples/terminology/capstone run='python3 expand.py > /dev/null && node decision.mjs --expansion' exit=1 -->
```text
kotlin-logging: initializing... active logger factory: DirectLoggerFactory
value set codes from out/preeclampsia-conditions.json (the server's expansion)

...
pt-2  ICD-10 O14.1         Has pre-eclampsia: true   Severe pre-eclampsia, ICD-10
pt-3  ICD-11 JA24.1        Has pre-eclampsia: false  Severe pre-eclampsia, ICD-11 short code
...
pt-5  ICD-10 O14.1         Has pre-eclampsia: false  Severe pre-eclampsia, ICD-10, ruled out (refuted)

1 patient(s) did not get the expected answer.
```

The lines for the two SNOMED CT patients, `pt-1` and `pt-4`, are left out here (`...`): whether a SNOMED CT code falls under the value set's rule comes from SNOMED CT's hierarchy, which the guide does not print. Your run shows them. The script exits with an error status here on purpose, so that a test run would fail. (Both runs start with a logging line from the CQL tools, `kotlin-logging: initializing...`, which you can ignore.)

The server's expansion lists ICD-11 codes as entity ids (`479404771` for severe pre-eclampsia), with the short code only in an extension (R4's way of carrying the R5 expansion property `classificationCode`). The patient's record says `JA24.1`. Both mean the same thing, but the engine compares text, so the patient with severe pre-eclampsia is missed, and nothing reports an error. A server's `$validate-code` would have accepted `JA24.1`, because the server knows both forms. A plain list does not.

This is a general rule for decision support. Test the logic with the expansion it will really use in production, and with records coded the way real records are coded. Pin the value set and code system versions, so the logic does not change when a code system is updated ([Part 8](../value-set-design/#versioning-and-pinning)). The WHO SMART Guidelines ship expansions with their decision logic for this reason ([WHO SMART Guidelines guide, Part 7](../../smart/decision-support/)).

## Codes and the record around them

A code says what a record is about. It does not say whether the thing is true, whether it is current, or whom it concerns. In FHIR those facts live in other elements, and logic that reads only the code gets them wrong:

| The record says | Where FHIR puts it | What goes wrong if you read only the code |
|---|---|---|
| Pre-eclampsia was suspected, then ruled out | `Condition.verificationStatus`: `provisional`, `differential`, `confirmed`, `refuted`, `entered-in-error` | A refuted diagnosis counts as a case, as the capstone's fifth patient would without its `where` clause |
| Pre-eclampsia in a past pregnancy, now over | `Condition.clinicalStatus`: `active`, `recurrence`, `relapse`, `inactive`, `remission`, `resolved`; and the dates | A woman is flagged for a condition she had years ago |
| Her mother had pre-eclampsia | A `FamilyMemberHistory` resource, not a `Condition` | A relative's diagnosis is counted as the patient's |
| No known allergies, no history of pre-eclampsia | An absence: a specific "no history" code, or an empty list with an `emptyReason` | A "no" is stored as if it were a "yes", or lost |

SNOMED CT can also put this context inside the code, with concepts such as `700190003 |Family history of pre-eclampsia|` and `161807003 |Past pregnancy history of severe pre-eclampsia|`. Their semantic tag, `situation`, marks the **situation with explicit context** hierarchy (`243796009`). The guide's teaching codes, which are invented, have made-up names and are not SNOMED CT ([How to use this guide](../#the-teaching-codes)), have one concept of this sort, `T-5100` *Family history of example disorder A*, under `T-5000` *Example situations*. Is it a kind of *Example disorder A*? Ask the local server:

```bash
curl -s -H "Accept: application/fhir+json" \
  "http://localhost:8080/fhir/CodeSystem/\$subsumes?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&codeA=T-1211&codeB=T-5100" \
  | python3 -m json.tool
```

<!-- check-output dir=examples/terminology run='curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$subsumes?system=https://healthdataguides.com/terminology/CodeSystem/teaching-codes&codeA=T-1211&codeB=T-5100" | python3 -m json.tool' -->
```json
{
    "resourceType": "Parameters",
    "parameter": [
        {
            "name": "outcome",
            "valueCode": "not-subsumed"
        }
    ]
}
```

`not-subsumed`: a family history of a disorder is not the disorder. So a rule for "A and every kind of A" leaves such a concept out, which is right, while a value set built by searching names for the disorder's name would take it in, which is wrong.

The two ways of saying the same thing can also collide. A `Condition` coded *family history of pre-eclampsia* with `verificationStatus` *refuted* is a double negative that few readers, human or machine, will get right. Three rules keep this manageable:

- **Put context in the FHIR elements built for it** (`verificationStatus`, `clinicalStatus`, `FamilyMemberHistory`, `AllergyIntolerance`, dates), and use situation codes only where an implementation guide you follow asks for them.
- **Check context in every rule and every count**, as the capstone's CQL does with `verificationStatus`. A value set selects the codes; it cannot say which records are true.
- **Keep situation concepts out of value sets for conditions** unless you mean them, and test with records that use them.

The FHIR guide covers `Condition` and its statuses ([FHIR guide, Part 3](../../fhir/anatomy-of-a-resource/)), and the International Patient Summary's rules for recording absence ([FHIR guide, Part 29](../../fhir/patient-summaries/)).

## Languages and local names

[Part 1](../why-terminology-matters/#free-text-is-not-enough) raised a national system that holds Bangla, French and English text for the same diagnosis. Codes solve the matching; the names shown to people still have to be in their language.

**Ask the server for a language.** `$lookup`, `$expand` and `$validate-code` take a `displayLanguage` parameter. tx.fhir.org holds LOINC's translations, its *linguistic variants*, in eight languages, and answers in Mexican Spanish when asked:

```bash
curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup" \
  --data-urlencode "system=http://loinc.org" --data-urlencode "code=8480-6" \
  --data-urlencode "displayLanguage=es-MX" \
  | python3 -c "import json,sys; print([p['valueString'] for p in json.load(sys.stdin)['parameter'] if p['name'] == 'display'])"
```

<!-- check-output dir=examples/terminology run='curl -s -G -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$lookup" --data-urlencode "system=http://loinc.org" --data-urlencode "code=8480-6" --data-urlencode "displayLanguage=es-MX" | python3 -c "import json,sys; print([p['"'"'valueString'"'"'] for p in json.load(sys.stdin)['"'"'parameter'"'"'] if p['"'"'name'"'"'] == '"'"'display'"'"'])"' live='^\[.*\]$' -->
```text
['Sistólica intravascular:Sistema arterial :Punto temporal:Pres:Cuantitativo:']
```

Ask for a language the server does not have, such as `fr-FR` for this code, and you get the English display, without an error. Check what came back before you show it.

**Add your own names as designations.** A FHIR `CodeSystem` can give each concept extra names, `designation`, each with a `language`. For your own code systems, add them directly:

```json
{ "code": "MR", "display": "Measles-rubella vaccine",
  "designation": [{ "language": "bn", "value": "হাম-রুবেলা টিকা" }] }
```

Loaded into the workbench's HAPI FHIR server, a `$lookup` of `MR` returns the Bangla name as a designation with `language` `bn`, but keeps `display` in English even with `displayLanguage=bn` (HAPI 9.0.0, December 2026). So an application that wants local names should read the designations and pick by language, not trust `display`.

For a code system you do not own, such as SNOMED CT or ICD-11, local names go in a **CodeSystem supplement**: a separate `CodeSystem` with `content` `supplement` that adds designations to another code system's concepts without changing it. Servers differ in whether they use supplements; test yours.

**Translations have licences too.** SNOMED CT translations are published as national extensions, and using them needs an Affiliate Licence like the rest of SNOMED CT beyond the Global Patient Set ([Part 4](../snomed-ct-in-practice/#licensing)). ICD-11 translations need a written agreement with WHO; WHO publishes the ones it has approved, and the ICD-API container serves them with `include` ([Part 6](../icd-10-and-icd-11/#licence)). LOINC's linguistic variants come from Regenstrief under the LOINC licence. Names you write for your own codes are yours.

## Indicators: counting the same thing every time

An indicator such as “proportion of children with a measles test result confirmed by the laboratory” depends on value sets for its numerator and denominator. If a value set's expansion changes, the indicator changes, even when nothing changed in the population.

The capstone's measles confirmation test value set is written as a rule over LOINC parts ([Part 8](../value-set-design/)). Expanded against two LOINC versions, the same rule gives different lists:

Run from `examples/terminology/`:

```python
import json, tx
vs = json.load(open("capstone/valuesets/measles-confirmation-tests.json"))
for version in ["2.77", "2.83"]:
    e = tx.expand(vs, **{"system-version": "http://loinc.org|" + version})
    print(version, e["expansion"]["total"])
```

<!-- check-output dir=examples/terminology run='python3 -c "import json, tx; vs = json.load(open('"'"'capstone/valuesets/measles-confirmation-tests.json'"'"')); [print(version, tx.expand(vs, **{'"'"'system-version'"'"': '"'"'http://loinc.org|'"'"' + version})['"'"'expansion'"'"']['"'"'total'"'"']) for version in ['"'"'2.77'"'"', '"'"'2.83'"'"']]"' live='(?<= )\d+$' -->
```text
2.77 21
2.83 28
```

LOINC added seven measles test codes between the two versions. A laboratory that starts using one of the new codes is counted under the 2.83 expansion and missed under the 2.77 one. Neither answer is wrong. What is wrong is comparing two years of an indicator without knowing which expansion produced each.

For indicators:

- **Pin the expansion for each reporting period**, and record the code system versions used (the `used-codesystem` parameters of the expansion) with the results.
- **Review value sets before each reporting period**, not after a surprising number appears.
- **When a value set must change, say so** in the indicator's metadata, and if you can, recalculate the previous period with the new expansion so the trend stays comparable.

In DHIS2, coded data is usually aggregated before it reaches the indicator: a data element counts cases, and the coding happens upstream, in the facility system or the integration ([DHIS2 guide, Part 7](../../dhis2/indicators/)). The value set decisions are still there. They have moved into the integration, where they are easy to forget. WHO SMART Guidelines indicators are written as FHIR `Measure` resources with CQL, so their value sets are visible in the logic ([WHO SMART Guidelines guide, Part 8](../../smart/indicators/)).

## Validation in a data pipeline

Data arriving from other systems should be checked before it is used. Checking codes is a large part of that, and a terminology server does most of the work ([Part 10](../terminology-server-operations/#validate-code-is-this-code-valid-here)). For each coded element, check:

1. **The code system is one you expect.** An unknown system URI is often a typo, such as `http://snomed.info/sct/` with a trailing slash, or `http://loinc.org/` instead of `http://loinc.org`.
2. **The code exists** in that system, in the version you support.
3. **The code is active**, or, if it is inactive, whether a replacement exists ([Part 4](../snomed-ct-in-practice/#inactive-concepts)). Old records keep inactive codes. New records should not use them.
4. **The display matches the code.** A record with code `35276-5` and display “Measles virus IgG” has a mistake in one of the two, and you cannot tell which. Treat it as a warning to investigate, not as a choice between them.
5. **The code is in the element's value set**, if the element has one.
6. **Units are valid UCUM**: `mm[Hg]`, not `mmHg` ([Part 7](../other-code-systems/#ucum-units-of-measure)).

Decide in advance what each failure does. Rejecting the whole record loses good data along with the bad. Accepting everything hides problems until analysis. A common middle way: reject records whose codes do not exist, flag wrong displays and inactive codes for review, and count each kind of failure by source system. A sudden rise in failures from one source usually means its configuration changed.

The capstone's `validate.py` makes checks 2, 4 and 5 on its sample records, online with `$validate-code` (which also reports inactive codes), and checks membership offline from stored code lists, answering *not checked* for SNOMED CT codes, whose lists it does not keep ([Part 13, step 2](../capstone/#step-2-validate-coded-records)). Cache the server's answers: in most data, the same few hundred codes appear again and again.

## Analytics: grouping by hierarchy

Analysis rarely wants each code counted separately. It wants groups: all pre-eclampsia, severe pre-eclampsia of any kind. A terminology with a hierarchy makes these groups reliable, because “all kinds of X” is a query, not a list someone typed. (The [analytics guide](../../analytics/) builds a whole pipeline around value sets like these; its [Part 5](../../analytics/research-data-models/) shows how OMOP stores standard concepts for research.)

Grouping by SNOMED CT's hierarchy uses its relationships, which are outside the free Global Patient Set ([Part 4](../snomed-ct-in-practice/#licensing)), so the example folder's `rollup.py` works on the guide's teaching codes, which are invented, have made-up names and are not SNOMED CT ([How to use this guide](../#the-teaching-codes)), on the local HAPI FHIR server. It defines each reporting group as "this concept and every kind of it", an `is-a` filter, expands each group once, and counts seven diagnosis records:

```python
GROUPS = {
    "Any example disorder A": "T-1211",       # Example disorder A
    "Severe form of A (any kind)": "T-1213",  # Severe form of example disorder A
    "Example disorder B": "T-1230",           # Example disorder B
}
```

With the teaching codes loaded, run it from the `examples/terminology` folder:

```bash
python3 rollup.py
```

<!-- check-output dir=examples/terminology run='python3 rollup.py' -->
```text
T-1213   Any example disorder A, Severe form of A (any kind)
T-1214   Any example disorder A, Severe form of A (any kind)
T-1212   Any example disorder A
T-1211   Any example disorder A
T-1213   Any example disorder A, Severe form of A (any kind)
T-1230   Example disorder B
T-1200   (no group)

Any example disorder A           5
Severe form of A (any kind)      3
Example disorder B               1
```

Four things are worth noticing.

- **`T-1214` *Example syndrome S* counts as a severe form of A.** Its name does not say so, but the code system places it under *Severe form of example disorder A*. A group made by searching names for “severe” would miss it.
- **B is not in “Any example disorder A”.** The code system places it beside A, not under it. In a real code system, check where each concept you care about sits: if your report needs a neighbour too, say so in the group's definition, as the capstone does for eclampsia. Do not assume a hierarchy matches your report's intention.
- **The groups nest, so the counts do not add up.** Five records of A include the three severe ones. Present nested groups as nested, or define groups that do not overlap.
- **Some codes fall outside every group.** `T-1200` *Example group Q* is an ancestor of A, two levels up. The record says less than the groups need, and no grouping can add detail that was never recorded. Report these as “unspecified” rather than dropping them.

Other code systems group differently. ICD-10 groups by code structure: everything starting with O14 is pre-eclampsia, and chapters and blocks give larger groups ([Part 6](../icd-10-and-icd-11/#icd-10)). ICD-11 has chapters and blocks too, but its post-coordinated clusters mean a code can carry detail that a simple prefix test ignores. LOINC groups through its parts and its hierarchy ([Part 5](../loinc/)). When data arrives in several systems, map to one system before grouping ([Part 9](../mapping/)), or define each group in every system you receive.

Two practical points for analytics:

- **Expand once, then join.** Expand each group on the server, store the codes in a table, and join your data to it in the database. Calling the server for each record is slow and unnecessary.
- **Grouping by SNOMED CT hierarchy needs a licence.** The Global Patient Set gives codes and terms, not the hierarchy ([Part 4](../snomed-ct-in-practice/#licensing)). In a non-member country, check your licence before building analytics on SNOMED CT relationships.

## Things to try

1. Remove the `where` clause from `examples/terminology/capstone/cql/PreeclampsiaCheck.cql`, so the definition reads `exists [Condition: "Pre-eclampsia"]`, and run `node decision.mjs` in the capstone folder. Undo with `git checkout cql/PreeclampsiaCheck.cql`.

   <details><summary>What you should see</summary>

   `pt-5 ... Has pre-eclampsia: true`, and `1 patient(s) did not get the expected answer.` The refuted diagnosis now counts, because the value set selects codes and nothing checks whether the diagnosis is true ([Codes and the record around them](#codes-and-the-record-around-them)).

   </details>

2. In `examples/terminology/rollup.py`, add a group `"Mild form of A": "T-1212",` (the teaching code *Mild form of example disorder A*) and run `python3 rollup.py`. How many of the seven records fall in it? Undo with `git checkout rollup.py`.

   <details><summary>What you should see</summary>

   One: the record coded `T-1212`, which now shows `Any example disorder A, Mild form of A`, and a new last line, `Mild form of A`, with the count 1. The other records of A are severe, *Example syndrome S* or plain `T-1211`, and a record that says only “example disorder A” cannot be counted as mild or severe.

   </details>

## Sources

- HL7, *Structured Data Capture* implementation guide, terminology binding, `answerValueSet` and `answerExpression` ([hl7.org/fhir/uv/sdc](https://hl7.org/fhir/uv/sdc/)); extension `sdc-questionnaire-preferredTerminologyServer`, marked deprecated in favour of the core `preferredTerminologyServer` extension ([hl7.org](https://hl7.org/fhir/uv/sdc/en/StructureDefinition-sdc-questionnaire-preferredTerminologyServer.html)).
- HL7, FHIR R4, `Questionnaire` ([hl7.org/fhir/R4/questionnaire.html](https://hl7.org/fhir/R4/questionnaire.html)) and `ValueSet/$expand`, `filter` parameter ([hl7.org/fhir/R4/valueset-operation-expand.html](https://hl7.org/fhir/R4/valueset-operation-expand.html)).
- HL7, *Clinical Quality Language* specification, terminology and value sets ([cql.hl7.org](https://cql.hl7.org/)).
- CSIRO, *Smart Forms* documentation, terminology binding ([smartforms.csiro.au](https://smartforms.csiro.au/docs/sdc/terminology)).
- SNOMED International, *Data Analytics with SNOMED CT* ([docs.snomed.org](https://docs.snomed.org/snomed-ct-practical-guides/snomed-ct-data-analytics-guide)).
- Results from tx.fhir.org (FHIRsmith 1.2.4 on 26 December 2026; SNOMED CT International Edition 20260701; LOINC 2.77 and 2.83; ICD-11 MMS 2026-01), from HAPI FHIR v9.0.0 with the guide's invented teaching codes, and from the CQL reference tools used in the CQL guide, December 2026.
