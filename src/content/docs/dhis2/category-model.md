---
title: "The category model: concepts"
description: "Categories are how DHIS2 splits a number into parts: by age, by sex, by fixed site or outreach. This part builds the category model one layer at a time, from categories to attribute option combos."
sidebar:
  order: 5
  label: "5. The category model: concepts"
---

A count is rarely just a count. “Measles doses given” is useful, but the immunisation programme wants to know how many were given to children under one (that drives coverage) and how many at outreach sessions (that shows whether remote communities are reached). DHIS2 handles this kind of split, called **disaggregation**, with the **category model**.

The category model has five layers. Each is simple on its own. They become confusing only when you meet them all at once, so this part builds them up one at a time, using Measles doses given as the example throughout. [Part 6](../category-model-in-practice/) then shows how integrations get them wrong.

## Layer 1: category options

A **category option** is one value of a split. For our data element there are four:

| Category option | UID | Code |
|---|---|---|
| Fixed | `qkPbeWaFsnU` | `FIXED` |
| Outreach | `wbrDrL2aYEc` | `OUTREACH` *(see [Part 6](../category-model-in-practice/#example-1-a-typo-in-a-code))* |
| <1y | `btOyqprQ9e8` | `<1y` |
| >1y | `GEqzEKCHoGA` | `>1y` |

“Fixed” means the dose was given at the facility itself; “Outreach” means a health worker took vaccines out to a village or school. “<1y” and “>1y” are age groups: under one year, and one year or older.

## Layer 2: categories

A **category** groups the options of one split. Options in a category must be mutually exclusive, and together they should cover every case:

| Category | Code | Options |
|---|---|---|
| Location Fixed/Outreach (`fMZEcRHuamy`) | `LOC_FIX_OUTREACH` | Fixed, Outreach |
| EPI/nutrition age (`YNZyaJHiHYq`) | `EPI_NUTR_AGE` | <1y, >1y |

Every dose was either fixed or outreach, never both. Every child was either under one or not. That is what makes the parts add up to the total.

Options can be shared between categories. The demo's “<1y” is used by other immunisation and nutrition data elements too, which is what lets analysis compare them.

## Layer 3: category combinations

A data element is split by one or more categories at once. The set of categories is a **category combination**, or **category combo**:

```bash
curl -sg -u $AUTH "$DHIS2/api/categoryCombos/dzjKKQq0cSO?fields=id,name,dataDimensionType,categories[name]" | python3 -m json.tool
```

```json
{
    "name": "Location and age group",
    "dataDimensionType": "DISAGGREGATION",
    "categories": [
        { "name": "Location Fixed/Outreach" },
        { "name": "EPI/nutrition age" }
    ],
    "id": "dzjKKQq0cSO"
}
```

The data element points to its combo (`categoryCombo` on the data element, which you saw in [Part 4](../data-elements-data-sets-and-periods/#data-elements)). The **order** of the categories in the combo matters for naming, as you will see in a moment.

## Layer 4: category option combinations

Two categories with two options each make four cells: every pairing of one option from each category. Each cell is a **category option combination**, or **category option combo**, almost always shortened to **COC**. DHIS2 generates the COCs automatically from the combo:

```mermaid
flowchart LR
  DE["Data element<br/>Measles doses given"] --> CC["Category combo<br/>Location and age group"]
  CC --> C1["Category<br/>Location Fixed/Outreach"]
  CC --> C2["Category<br/>EPI/nutrition age"]
  C1 --> O1["Fixed"] & O2["Outreach"]
  C2 --> O3["<1y"] & O4[">1y"]
  O1 & O3 -.-> COC1["COC Fixed, <1y<br/>Prlt0C1RF0s"]
  O2 & O3 -.-> COC2["COC Outreach, <1y<br/>V6L425pT3A0"]
  O1 & O4 -.-> COC3["COC Fixed, >1y<br/>psbwp3CQEhs"]
  O2 & O4 -.-> COC4["COC Outreach, >1y<br/>hEFKSsPV5et"]
```

As a grid, which is how the data entry form shows it:

| | **<1y** | **>1y** |
|---|---|---|
| **Fixed** | `Prlt0C1RF0s` (COC_292) | `psbwp3CQEhs` (COC_291) |
| **Outreach** | `V6L425pT3A0` (COC_290) | `hEFKSsPV5et` (COC_289) |

A data value is stored against **one cell**. So “Ngelehun CHC gave 9 measles doses at the facility to children under one in November 2026” is a value for data element `YtbsuPPo010` with COC `Prlt0C1RF0s`. The total for the data element is the sum of its four cells; DHIS2 computes it when you ask, and never stores it.

Each COC is an object with its own UID, and it records which options it combines:

```bash
curl -sg -u $AUTH "$DHIS2/api/categoryOptionCombos/Prlt0C1RF0s?fields=id,code,name,categoryCombo[name],categoryOptions[name,code]" | python3 -m json.tool
```

```json
{
    "code": "COC_292",
    "name": "Fixed, <1y",
    "categoryCombo": { "name": "Location and age group" },
    "categoryOptions": [
        { "code": "FIXED", "name": "Fixed" },
        { "code": "<1y", "name": "<1y" }
    ],
    "id": "Prlt0C1RF0s"
}
```

The COC's **name** is built by joining the option names in category order, “Fixed, <1y”. Its **categoryOptions** list is what the COC *means*. [Part 6](../category-model-in-practice/#example-3-matching-cocs-by-name) explains why you should identify COCs by their options, never by their names.

The number of COCs grows fast: a combo of sex (2 options) × age (6 options) × location (2 options) has 24 cells. In December 2026 the demo had 25 category combos and 237 COCs (the demo changes now and then, so yours may differ by a few). National instances have thousands.

## The default combo

Most data elements are not split at all. DHIS2 still needs every data value to have a COC, so there is a built-in **default** combo with a single default category, a single default option and a single default COC:

| Object | Name | UID on the demo |
|---|---|---|
| Category combo | default | `bjDvmb4bfuf` |
| Category | default | `GLevLNI9wkl` |
| Category option | default | `xYerKDKCefk` |
| Category option combo | default | `HllvX50cXC0` |

If you send a data value without a `categoryOptionCombo`, DHIS2 assumes the default COC. For an unsplit data element that is exactly right. For Measles doses given it is wrong, and [Part 6](../category-model-in-practice/) shows what 2.43 does about it. The default UIDs are the same in every new DHIS2 instance, but very old databases can differ, so on someone else's server do not hard-code them: look them up with `GET /api/categoryOptionCombos?filter=name:eq:default`.

## Layer 5: attribute categories and attribute option combos

Everything so far splits *what was counted*. Sometimes the same numbers must also be tagged with *who they are reported for*: which donor-funded project, which implementing partner, whether the figure is a target or a result. DHIS2 uses the same machinery for this, but attaches it to the **data set** instead of the data element.

A category whose `dataDimensionType` is `ATTRIBUTE` is an **attribute category**. In December 2026 the demo had three: Implementing Partner, Project, and Target vs Result. A data set can have an **attribute combo** made of attribute categories, and its cells are **attribute option combos** (**AOCs**).

The demo's *EPI Stock* data set (`TuL8IOPzpHh`) uses the Project combo. Every stock report must say which project it belongs to:

| Attribute option combo | UID |
|---|---|
| Improve access to clean water | `pO5CEqK6c1s` |
| Improve access to medicines | `sSeEjeQ0Rgt` |
| Provide access to primary health care | `BqblOcSwGey` |
| Provide access to basic education | `oawMLLH7OjA` |

Where a COC applies to one data value, an AOC normally applies to **a whole report**: every value in one data set report shares it. (The API also accepts an `attributeOptionCombo` on each value, which is how one batch can carry several reports.) When a data set's attribute combo is “default”, as for Child Health, the AOC is the default COC `HllvX50cXC0` and you can leave it out.

Attribute options have two extra features that catch integrations out:

- **Start and end dates.** An option can be valid only for a time window. “Provide access to primary health care” ends on 1 October 2016, so reporting for that project in 2026 is refused.
- **Org unit restrictions.** An option can be limited to the org units where a project runs.

## The full key of a data value

You can now write down the complete identity of an aggregate data value. DHIS2 stores at most one value for each combination of:

```
data element  +  period  +  org unit  +  category option combo  +  attribute option combo
```

Send a second value with the same five coordinates and it replaces the first. Change any one coordinate and it is a different value. The data set is not part of this key, but it decides which COCs and AOCs are allowed, which is why you should always send it.

For our running example, every coordinate is now known:

| Coordinate | Value | Meaning |
|---|---|---|
| data element | `YtbsuPPo010` | Measles doses given |
| period | `202611` | November 2026 |
| org unit | `DiszpKrYNg8` | Ngelehun CHC |
| category option combo | `Prlt0C1RF0s` | Fixed, <1y |
| attribute option combo | `HllvX50cXC0` | default (Child Health has no attribute combo) |
| *(data set)* | `BfMAe6Itzgt` | Child Health, which allows this COC and AOC |

## Category option groups (briefly)

One more layer exists for analysis, not for data entry. **Category option groups** and **group sets** collect options into broader groups, for example combining fine age bands into “under five” and “five and over”. They change how data can be *viewed*, not how it is stored, so integrations that send data can ignore them.

## Things to try

1. How many category option combos does the combo *Location and age group* (`dzjKKQq0cSO`) have, and why that number?

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/categoryCombos/dzjKKQq0cSO?fields=name,categories[name],categoryOptionCombos~size"
   ```

   ```json
   {"name":"Location and age group","categories":[{"name":"Location Fixed/Outreach"},{"name":"EPI/nutrition age"}],"categoryOptionCombos":4}
   ```

   Four: two locations times two age groups. Every combination of one option from each category is a cell.

   </details>

2. How many data elements use that combo? What does that tell you about a mapping you write for measles?

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/dataElements?filter=categoryCombo.id:eq:dzjKKQq0cSO&fields=id&pageSize=1"
   ```

   The pager's `total` is 31 (December 2026): doses of BCG (Bacillus Calmette-Guerin vaccine), OPV (oral polio vaccine), Penta (the pentavalent vaccine against diphtheria, tetanus, pertussis, hepatitis B and *Haemophilus influenzae* type b), PCV (pneumococcal conjugate vaccine), yellow fever vaccine and more share the same four cells. The option combo part of your measles mapping works for all of them; only the data element changes.

   </details>

## Sources

- DHIS2 2.43 user documentation, *Configure metadata*: categories, category combinations and attribute categories ([docs.dhis2.org](https://docs.dhis2.org/en/use/user-guides/dhis-core-version-243/configuring-the-system/metadata.html)).
- DHIS2 2.43 Web API documentation, *Data*, data value sets with `categoryOptionCombo` and `attributeOptionCombo` ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/data.html)).
- Metadata recorded on the public demo, DHIS2 2.43.3, December 2026: category combo `dzjKKQq0cSO`, data sets `BfMAe6Itzgt` and `TuL8IOPzpHh`.
