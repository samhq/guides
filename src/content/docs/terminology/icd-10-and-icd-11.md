---
title: "ICD-10 and ICD-11"
description: "WHO's ICD: what a classification is for, ICD-10's structure, ICD-11's foundation, linearisations, stem and extension codes, the ICD-11 API, ICD-11 codes in FHIR, and ICD next to SNOMED CT."
sidebar:
  order: 6
  label: "6. ICD-10 and ICD-11"
---

The **International Classification of Diseases** (ICD) is WHO's standard for recording and reporting diseases, injuries and causes of death, so that countries can produce comparable statistics. Countries report deaths to WHO in ICD; hospitals report discharges in it; many health insurance schemes pay by it. You will meet it in almost every national health information system.

Two revisions are in use. **ICD-10** has been used since the 1990s; WHO's last version of it is from 2019. **ICD-11** was adopted by the World Health Assembly in May 2019 and came into effect on 1 January 2022. WHO's 2026 fact sheet counts 132 countries implementing it, at different stages; many still report in ICD-10.

## Classification versus terminology

ICD is a **classification**. Its purpose is to sort every case into exactly one category, so that cases can be counted. To make that work:

- **Categories are mutually exclusive and jointly exhaustive.** Each case belongs to one category, and every case belongs to some category. In a classification, a category has one parent.
- **Residual categories catch what does not fit.** *Other specified* and *unspecified* categories make sure every case has a place: `O14.9` *Pre-eclampsia, unspecified* in ICD-10, `JA24.Z` in ICD-11.
- **Rules decide edge cases.** Inclusion and exclusion notes, and coding rules, say where a case goes when it could fit more than one category.

A **terminology** such as SNOMED CT has the opposite aims: to name each meaning precisely, with as many parents as the meaning has, and without residual categories. That is why the two work best together: record clinical detail in a terminology, then classify it into ICD for statistics. A pre-eclampsia record coded in SNOMED CT can say *severe*, *with HELLP syndrome*, *postpartum*; the ICD code it maps to answers the statistical question “how many cases of severe pre-eclampsia?”

ICD-11 narrows the gap: WHO describes it as a statistical classification with an embedded clinical terminology, the **foundation**, which has many parents per entity and far more detail than the classification. But the codes you report are still the classification's.

## ICD-10

ICD-10 is organised in **chapters** (22 in the 2019 version), divided into **blocks** of three-character **categories**, most of which are divided into four-character **subcategories**:

```text
Chapter XV   Pregnancy, childbirth and the puerperium (O00-O99)
  Block      O10-O16  Oedema, proteinuria and hypertensive disorders in pregnancy, childbirth and the puerperium
    O14      Pre-eclampsia
      O14.0  Mild to moderate pre-eclampsia
      O14.1  Severe pre-eclampsia
      O14.2  HELLP syndrome
      O14.9  Pre-eclampsia, unspecified
```

The category `O14` carries an exclusion note: *superimposed pre-eclampsia* is classified to `O11`. A terminology server returns notes like that as properties. Measles is `B05`, with subcategories for its complications (`B05.0` to `B05.9`).

Some things to know about ICD-10 in software:

- **Write codes with the dot**: `O14.1`, not `O141`. HL7 requires it in FHIR.
- **Code to the most detailed level.** Coding rules expect a four-character code where one exists. A value set may still accept `O14`, as the capstone's does, but reporting systems often reject it.
- **Dagger and asterisk codes.** Some conditions need two codes, one for the underlying disease (dagger) and one for the manifestation (asterisk). HL7 recommends sending both in one code, separated by a space.
- **National modifications** add detail: ICD-10-CM in the United States, ICD-10-AM in Australia, ICD-10-GM in Germany, and others. Each is a different code system with its own FHIR URI. WHO's ICD-10 is `http://hl7.org/fhir/sid/icd-10`; ICD-10-CM is `http://hl7.org/fhir/sid/icd-10-cm`. A code such as `O14.10` exists in ICD-10-CM and not in WHO's ICD-10.

WHO's ICD-10 browser is at [icd.who.int/browse10](https://icd.who.int/browse10/2019/en). WHO no longer updates ICD-10.

## ICD-11: foundation and linearisations

ICD-11 is built in two layers:

- The **foundation** is a large collection of **entities**: diseases, disorders, injuries, external causes, signs and symptoms, with their descriptions, synonyms and many parents. Every entity has a permanent URI, such as `http://id.who.int/icd/entity/229121159` for pre-eclampsia.
- A **linearisation** is a classification drawn from the foundation: a selection of entities arranged in a single-parent tree of mutually exclusive categories, each with a code. The main one is **ICD-11 for Mortality and Morbidity Statistics** (MMS), with 28 chapters and around 17,000 categories. Others exist for primary care in low-resource settings, verbal autopsy, and medical specialties.

WHO's image for this is a shoreline. All entities live in the foundation; the ones that become categories in a linearisation are “above the shoreline”, and get a code. The rest stay searchable as index terms under the category that covers them.

### ICD-11 codes

ICD-11 MMS codes look different from ICD-10 codes:

| Rule | Example |
|---|---|
| The first character is the chapter (`1`–`9`, then `A`–`Z`) | `1F03` *Measles* is in chapter 01, infectious diseases; `JA24` *Pre-eclampsia* in chapter 18, pregnancy |
| The second character is always a letter, so an ICD-11 code is never mistaken for an ICD-10 code | `1F03`, not `1103` |
| The letters O and I are not used, to avoid confusion with 0 and 1 | |
| Codes ending in `Y` are *other specified*, in `Z` *unspecified* | `JA24.Z` *Pre-eclampsia, unspecified* |
| Codes starting with `X` are **extension codes**, never used alone | `XM8TF3` *Measles, combinations with mumps and rubella, live attenuated* |

So *severe pre-eclampsia* is `JA24.1` in ICD-11, and `O14.1` in ICD-10.

### Post-coordination: stem codes, extension codes and clusters

A **stem code** can be used alone. An **extension code** adds detail: laterality, severity, anatomy, a specific medicine or vaccine, and much more. Combining them is **post-coordination**, and the result is a **cluster**:

- `&` attaches an extension code to the stem before it: `NC72.2&XK8G` is *Fracture of neck of femur*, *left*.
- `/` joins two stem codes that describe one condition together: `code1/code2`.

Not every extension code is allowed with every stem code. The rules live in the foundation, and the ICD-11 browser, coding tool and API show which **axes** of post-coordination a stem code allows. A terminology server can check a cluster: tx.fhir.org accepts `NC72.2&XK8G` and displays it as *Fracture of neck of femur [Left]*.

The vaccine extension codes are how WHO's SMART Guidelines for immunisation code vaccines in ICD-11 ([WHO SMART Guidelines guide](../../smart/reading-an-l3-ig/#concept-maps-and-value-sets-connecting-to-standard-terminologies)). In that use, an extension code is used alone, as a vaccine identifier, outside statistical classification.

## Using ICD-11 in software

### The browser and coding tool

WHO's [ICD-11 browser](https://icd.who.int/browse/2026-01/mms/en) shows the MMS and the foundation. The **coding tool**, at [icd.who.int/ct](https://icd.who.int/ct), takes a clinical phrase in plain words and suggests codes, including clusters. Both are free.

### The WHO ICD-11 API

The **ICD-API** gives software access to ICD-11: search, code lookup, entity details and post-coordination. It is free, but needs an account. Register at [icd.who.int/icdapi](https://icd.who.int/icdapi), then get a client ID and secret from your account's API access page. The API uses OAuth 2 client credentials: you exchange the ID and secret for a token, then send the token with each request, with two required headers.

```bash
TOKEN=$(curl -s https://icdaccessmanagement.who.int/connect/token \
  -d grant_type=client_credentials -d scope=icdapi_access \
  -d client_id="$ICD_CLIENT_ID" -d client_secret="$ICD_CLIENT_SECRET" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")

curl -s -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  -H "API-Version: v2" -H "Accept-Language: en" \
  "https://id.who.int/icd/release/11/2026-01/mms/codeinfo/JA24.1"
```

Keep the client secret out of your code and your repository; read it from the environment, as above. The responses are JSON-LD; the next section shows them, from a copy of the API you can run yourself.

### Running the ICD-API yourself

WHO also publishes the ICD-API as a Docker container, which needs no account. Its setting `acceptLicense=true` accepts WHO's ICD-11 licence agreement on your behalf, so read the [ICD-11 licence agreement](https://icd.who.int/en/docs/icd11-license.pdf) first. That one agreement covers both the classification (its section 1) and WHO's classifications software, the ICD-API among it (section 2), and it says that installing or using the software means accepting it. Its conditions are summarised under [Licence](#licence) below. In one line: you may use ICD-11 in any system, with attribution and with code, title and URI kept together, but you may not distribute changed versions, mappings or translations without WHO's written agreement. If you accept it, start the container:

```bash
docker run -d --name icdapi -p 127.0.0.1:8382:80 \
  -e acceptLicense=true -e include=2026-01_en -e saveAnalytics=false \
  whoicd/icd-api:2.6.0
```

:::note[In the workbench]
The `terminology` profile runs the ICD-API at `localhost:8382`, once you accept WHO's licence: start it with `ICD_ACCEPT_LICENSE=true docker compose --profile terminology up -d` and skip this command. See [running the examples](../../run-the-examples/).
:::

Without the setting, the container stops at once (its log says `Accept license is not provided`) and `localhost:8382` does not answer: that is expected, not a fault. If you would rather accept nothing and register for nothing, skip the ICD-API requests and read their printed answers; the request to tx.fhir.org under [ICD-11 in FHIR](#icd-11-in-fhir) needs neither.

`acceptLicense=true` is the acceptance; `include` chooses the release and languages, such as `2026-01_en` or `2026-01_ar-en`; `saveAnalytics=false` stops the container sending anonymous search statistics to WHO. On its first start the container downloads the chosen release from WHO, so it needs internet access once; after that it runs offline. The local API needs no token, and the browser and coding tool run locally too, at `/browse` and `/ct`. This is how a national system can use ICD-11 inside a closed network.

The same requests work against it, without the `Authorization` header. Look up a code:

```bash
H="-H Accept:application/json -H API-Version:v2 -H Accept-Language:en"
curl -s $H "http://localhost:8382/icd/release/11/2026-01/mms/codeinfo/JA24.1"
```

```json
{
    "@context": "http://id.who.int/icd/contexts/contextForCodeInfo.json",
    "@id": "http://id.who.int/icd/release/11/2026-01/mms/codeinfo/JA24.1",
    "code": "JA24.1",
    "stemId": "http://id.who.int/icd/release/11/2026-01/mms/479404771"
}
```

The `stemId` is the MMS entity. Fetch it, with `localhost:8382` in place of `id.who.int`, to get the title, parent, definition and index terms:

```bash
curl -s $H "http://localhost:8382/icd/release/11/2026-01/mms/479404771"
```

```json
{
    "@id": "http://id.who.int/icd/release/11/2026-01/mms/479404771",
    "parent": [ "http://id.who.int/icd/release/11/2026-01/mms/229121159" ],
    "code": "JA24.1",
    "source": "http://id.who.int/icd/entity/479404771",
    "classKind": "category",
    "title": { "@language": "en", "@value": "Severe pre-eclampsia" },
    "indexTerm": [
        { "label": { "@language": "en", "@value": "Severe pre-eclampsia" } },
        { "label": { "@language": "en", "@value": "severe PET - [pre-eclamptic toxaemia]" } },
        …
    ],
    …
}
```

`source` is the foundation entity behind this category. The **autocode** endpoint turns free text into the best code, which is useful for suggesting codes as a user types:

```bash
curl -s $H "http://localhost:8382/icd/release/11/2026-01/mms/autocode?searchText=severe%20preeclampsia"
```

```json
{
    "searchText": "severe preeclampsia",
    "matchingText": "Severe pre-eclampsia",
    "theCode": "JA24.1",
    "linearizationURI": "http://id.who.int/icd/release/11/2026-01/mms/479404771",
    "matchScore": 1,
    …
}
```

Autocoding needs checking, as every automatic suggestion does. Asked for “measles mumps rubella vaccine”, it returns `QC03.4` *Need for immunization against measles-mumps-rubella*, from the chapter on factors influencing health status, not the vaccine extension code `XM8TF3`. Both are reasonable answers to different questions; only the person recording knows which question they meant.

### ICD-11 in FHIR

ICD-11 MMS's FHIR system URI is `http://id.who.int/icd/release/11/mms`, and its version is the release, such as `2026-01`. What goes in `Coding.code` is, honestly, still settling:

- **The short code**, `JA24.1`. This is what coders, reports and many implementation guides use, including the WHO SMART Guidelines and the Bangladesh Core FHIR implementation guide.
- **The entity ID**, `479404771`, the last part of the MMS entity's URI. HL7's draft guidance in the FHIR Terminology Ecosystem implementation guide (December 2026) recommends this form, with the short code optionally in an extension, because short codes can change between releases and entity IDs do not. Residual categories have IDs such as `229121159/unspecified`, and clusters are written with entity IDs, such as `398412176&271422288`.

tx.fhir.org follows the HL7 draft. It accepts either form as input, and reports the short code as valid but “not in normal form”:

```bash
curl -s -H "Accept: application/fhir+json" \
  "https://tx.fhir.org/r4/CodeSystem/\$validate-code?url=http://id.who.int/icd/release/11/mms&code=JA24.1" \
  | python3 -m json.tool
```

```json
{ "name": "result", "valueBoolean": true },
{ "name": "normalized-code", "valueCode": "479404771" },
{ "name": "display", "valueString": "Severe pre-eclampsia" },
```

But when it expands a value set, it returns entity IDs, with the short code only in an extension (R4's way of carrying the R5 expansion property `classificationCode`). Software that expects `JA24.1` in an expansion will not find it. The practical advice: follow the implementation guide you are required to follow; accept both forms when you receive data; and when you compare codes, compare both the code and the short code. The capstone's validation script does exactly that ([Part 13](../capstone/)).

## How ICD relates to SNOMED CT

SNOMED International and WHO have worked together formally since 2010:

- **SNOMED CT to ICD-10.** SNOMED International publishes a map from SNOMED CT to WHO's ICD-10, as a map reference set in the International Edition (`447562003 |SNOMED CT to ICD-10 extended map|`). It is maintained with every release: in July 2026, 84 newly mapped concepts were added. Its targets can depend on rules, such as the patient's age or sex, and it comes with map advice ([Part 9](../mapping/#snomed-ct-to-icd-10)).
- **SNOMED CT to ICD-11.** SNOMED International's members named a map from SNOMED CT to ICD-11 MMS as their first priority. SNOMED International has produced an initial automated map, available for review, and in October 2024 WHO and SNOMED International announced that they are exploring a joint, sustainable framework to link the two.
- **ICD-10 to ICD-11.** WHO publishes mapping tables between ICD-10 and ICD-11 in the ICD-11 download area, to help countries move. They come under WHO's terms for the download area; building your own mappings or crosswalks of ICD-11 needs a separate written agreement with WHO (see the licence section below).

The usual design for a country that uses both: record in SNOMED CT where the system is clinical, map to ICD for reporting, and keep ICD as the code system for systems that only report statistics, such as death registration and hospital discharge summaries.

## Causes of death

Mortality statistics are ICD's oldest job, and they have rules of their own. A death certificate lists the chain of conditions that led to death, and the **underlying cause of death**, the one that started the chain, is chosen from it by WHO's coding rules, not by whoever fills in the form. That is the cause that national statistics and WHO's mortality database count. Countries usually code it centrally, by trained coders or with software: WHO's **DORIS** tool (Digital Open Rule Integrated cause of death Selection), free like the other ICD-11 tools, applies ICD-11's digitised mortality rules to a certificate. Where deaths happen outside health facilities, **verbal autopsy** (a structured interview with the family, interpreted by software or a physician) assigns a probable cause, which is then coded in ICD.

This matters for anyone building or using a health information system. Death registration is part of **civil registration and vital statistics** (CRVS), run by a different ministry from the health system in many countries, and its counts of births and deaths are the denominators of many health indicators ([analytics guide, indicators](../../analytics/indicators/)). A cause of death coded in a hospital record is not the same as the underlying cause in the statistics, so do not mix the two in one count.

## Licence

ICD-11 is distributed under the Creative Commons Attribution-NoDerivatives 3.0 IGO licence. You may use it, in commercial and non-commercial systems, with attribution; you may not distribute modified versions of it. WHO's [ICD-11 licence agreement](https://icd.who.int/en/docs/icd11-license.pdf) sets out the details. Three of its conditions matter most for software:

- **Keep code, title and URI together.** A system that shows ICD-11 codes shows each with its WHO title, and keeps the entity's URI, so that a code cannot drift away from its meaning.
- **Mappings, crosswalks and translations need a written agreement with WHO.** A table from your local codes, from ICD-10 or from another code system to ICD-11 that you publish or distribute counts as one, and so does a translation of the titles into another language ([Part 9](../mapping/)).
- **The API is covered by the same agreement.** Its section 2 licenses WHO's classifications software, which includes the ICD-API. Accepting the agreement is what `acceptLicense=true` does in the local container ([Running the ICD-API yourself](#running-the-icd-api-yourself)).

How to request permission for translations and national modifications is in the same agreement. ICD-10 is not under an open licence: it is copyright WHO, and using it in a product or distributing it needs WHO's permission, or a licence from a national body that holds one (the NHS, for example, sublicenses ICD-10 for use in the United Kingdom). National modifications such as ICD-10-CM have their own terms.

## Things to try

1. A hospital system sends the ICD-10 code `O141`. Check it: `curl -s -H "Accept: application/fhir+json" "https://tx.fhir.org/r4/CodeSystem/\$validate-code?url=http://hl7.org/fhir/sid/icd-10&code=O141"`.

   <details><summary>What you should see</summary>

   `result` false: `Unknown code 'O141' in the CodeSystem 'http://hl7.org/fhir/sid/icd-10'`. In FHIR, ICD-10 codes are written with the dot, `O14.1` ([ICD-10](#icd-10)). Many systems store them without it, so an integration has to add it back before sending.

   </details>

2. Look up `O14.9`. What does the fourth character `.9` usually mean in ICD-10?

   <details><summary>What you should see</summary>

   *Pre-eclampsia, unspecified*. `.9` is the usual “unspecified” subdivision: the record says pre-eclampsia, and no more. In statistics it is a real category; in a clinical record it often means detail was lost.

   </details>

## Sources

- WHO, *DORIS* documentation ([icd.who.int/docs/doris](https://icd.who.int/docs/doris/en/)) and the DORIS 1.1 release note of 4 June 2025 ([who.int](https://www.who.int/news/item/04-06-2025-announcing-the-2025-release-of-the-doris-tool-to-strengthen-cause-of-death-coding-and-reporting-using-icd-11)); WHO, *Verbal autopsy standards* and the 2022 instrument ([who.int](https://www.who.int/standards/classifications/other-classifications/verbal-autopsy-standards-ascertaining-and-attributing-causes-of-death-tool)); read 25 December 2026.
- WHO, *Copyright, licensing and permissions*, including permission for commercial use and the licensing of WHO classifications ([who.int](https://www.who.int/copyright)); NHS England TRUD, *ICD-10 licence*, a WHO sublicence for the United Kingdom ([isd.hscic.gov.uk](https://isd.hscic.gov.uk/trud/users/guest/filters/0/licence/22)).
- WHO, *International Classification of Diseases* ([who.int](https://www.who.int/standards/classifications/classification-of-diseases)) and *ICD-11 Fact Sheet 2026* ([icd.who.int](https://icd.who.int/en/docs/ICD11_Fact_Sheet_2026.pdf)).
- WHO, *ICD-11 Reference Guide*: code structure, block codes, stem codes, extension codes and post-coordination, foundation component and tabular lists, chapter structure ([icdcdn.who.int](https://icdcdn.who.int/icd11referenceguide/en/html/index.html); PDF, December 2026).
- WHO ICD-API container 2.6.0 with the 2026-01 English release, run locally in December 2026: `codeinfo`, entity and `autocode` requests as shown.
- WHO, *ICD-API* home page, documentation for API version 2, Docker container installation, local deployment, FHIR support, and licence ([icd.who.int/icdapi](https://icd.who.int/icdapi), [icd.who.int/docs/icd-api](https://icd.who.int/docs/icd-api/APIDoc-Version2/)).
- WHO, *ICD-10 Version 2019* browser ([icd.who.int/browse10](https://icd.who.int/browse10/2019/en)).
- HL7, *Using ICD with HL7 standards* ([terminology.hl7.org](https://terminology.hl7.org/ICD.html)), and the HL7 Terminology naming system for ICD-11 MMS ([terminology.hl7.org](https://terminology.hl7.org/NamingSystem-ICD11MMS.html)).
- HL7, *FHIR Terminology Ecosystem IG*, ICD-11 page, continuous build 1.12.1-SNAPSHOT, December 2026 ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/en/icd-11.html)).
- Bangladesh Core FHIR Implementation Guide, ICD-11 guidance ([fhir.dghs.gov.bd](https://fhir.dghs.gov.bd/core/spec2.html)).
- SNOMED International, *World Health Organization* partnership page ([snomed.org](https://www.snomed.org/our-partnerships/world-health-organization)); WHO, *WHO explores collaboration with SNOMED International for linkage between ICD-11 and SNOMED CT*, 22 October 2024 ([who.int](https://www.who.int/news/item/22-10-2024-who-explores-collaboration-with-snomed-international-for-linkage-between-icd-11-and-snomed-ct)); SNOMED CT July 2026 International Edition release notes ([conf.spaces.snomed.org](https://conf.spaces.snomed.org/wiki/spaces/RMT/pages/972029981/SNOMED+CT+July+2026+International+Edition+-+SNOMED+International+Release+notes)).
- ICD-10 (WHO, 2019) and ICD-11 MMS 2026-01 through tx.fhir.org: `$lookup` of `O14`, `B05`, `1F03`, `JA24`, `XM8TF3`; `$validate-code` of `JA24.1` and `NC72.2&XK8G`; `$expand` of `is-a JA24`, December 2026.
