---
title: "SQL-on-FHIR"
description: "Flattening FHIR data with SQL-on-FHIR ViewDefinitions: columns, FHIRPath, constants, where, forEach and forEachOrNull, unionAll, resource and reference keys, what views cannot do, and three ways to run them, checked against the official test suite."
sidebar:
  order: 3
  label: "3. SQL-on-FHIR"
---

[Part 2](../from-records-to-tables/#query-json-or-flatten-it-first) argued for flattening FHIR records into tables once, carefully, instead of every analyst writing their own JSON paths. **SQL on FHIR** is the standard way to write those flattening rules. Its central idea is the **ViewDefinition**: a small JSON document that says which columns to take from one type of FHIR resource. Any engine that understands ViewDefinitions turns the same definition into the same table.

This part teaches ViewDefinitions on the capstone's four views, then runs them three ways. You need only a little FHIR: a **resource** is one record, such as a `Patient` or an `Immunization`; it has a `resourceType` and an `id`; and it refers to other resources with **references** such as `"Patient/123"`. The [FHIR guide](../../fhir/the-big-picture/) explains these properly, and its part on [Bulk Data and SQL on FHIR](../../fhir/beyond-basic-rest/#sql-on-fhir-analytics-on-fhir-data) introduces the idea; the site's [FHIR for the other guides](../../fhir-primer/) puts the FHIR ideas on one page.

## Where views sit

The specification describes three layers:

- **The data layer**: the FHIR resources, stored however you like. NDJSON files, a JSON column in a database, Parquet files holding whole resources.
- **The view layer**: ViewDefinitions, and **view runners** that apply them to the data layer to produce flat tables.
- **The analytics layer**: whatever you do with the tables. SQL, dashboards, statistics. The specification deliberately leaves this to you.

The split is the point. ViewDefinitions are portable because they say nothing about the database. And they stay simple because they leave everything else (joins, aggregation, sorting) to SQL.

The guide uses **SQL on FHIR 2.0.0**, the published release, dated 9 October 2024. A version 3.0.0 has gone to HL7 ballot; [the end of this part](#whats-changing-in-version-3) lists what changes.

## A first view

Here is the capstone's immunisation view, from `examples/analytics/views/immunization.json`:

```json
{
  "resourceType": "https://sql-on-fhir.org/ig/StructureDefinition/ViewDefinition",
  "name": "immunization",
  "status": "active",
  "resource": "Immunization",
  "constant": [{ "name": "cvx", "valueUri": "http://hl7.org/fhir/sid/cvx" }],
  "select": [
    {
      "column": [
        { "name": "immunization_id", "path": "getResourceKey()", "type": "string" },
        { "name": "patient_id", "path": "patient.getReferenceKey(Patient)", "type": "string" },
        { "name": "status", "path": "status", "type": "code" },
        { "name": "cvx_code", "path": "vaccineCode.coding.where(system = %cvx).code.first()", "type": "code" },
        { "name": "occurred_at", "path": "occurrence.ofType(dateTime)", "type": "dateTime" },
        { "name": "recorded_at", "path": "recorded", "type": "dateTime" }
      ]
    }
  ]
}
```

Reading it from the top:

- `resource` names the one resource type the view reads. Every `Immunization` produces rows; nothing else does.
- `constant` defines a named value, used in expressions as `%cvx`. Constants keep long URIs out of the paths and in one place.
- `select` holds the columns. Each `column` has a `name` (which must be a valid SQL name: a letter, then letters, digits or underscores), a `path`, and a `type`.

Each `path` is a **FHIRPath** expression: a small language for navigating FHIR resources, a little like a file path with filters. `status` takes the `status` element. `vaccineCode.coding.where(system = %cvx).code.first()` goes into the vaccine code, keeps only codings from the CVX system, takes their codes, and keeps the first. `occurrence.ofType(dateTime)` handles a **choice element**: `occurrence` can be a date-time or a string, and stored as `occurrenceDateTime` or `occurrenceString`; `ofType` picks the date-time. The [FHIR guide's FHIRPath part](../../fhir/validation-and-fhirpath/#fhirpath-in-15-minutes) is a 15-minute introduction.

Look at what the view does not do. It does not assume the CVX code is the first coding: it filters by system. It does not guess the field name `occurrenceDateTime`: it asks for the date-time form of `occurrence`. These are exactly the hidden assumptions that hand-written JSON queries make.

The output is one row per immunisation:

```text
immunization_id        patient_id             status     cvx_code  occurred_at              recorded_at
00252581-…-8f1f00dd338a 00252581-…-c47ed5775f4a completed  20        2025-05-16 11:33:15+00  NULL
00252581-…-e0ba65d102e4 00252581-…-c47ed5775f4a completed  08        2025-05-16 11:33:15+00  NULL
00252581-…-686a843cd911 00252581-…-c47ed5775f4a completed  119       2025-02-14 11:33:15+00  NULL
```

`recorded_at` is empty because Synthea does not fill `Immunization.recorded`. The faulty copy in [Part 7](../data-quality/) adds it, to measure timeliness.

## One value per column

A column holds one value. If a path returns several, that is an error, not a silent pick. A patient with two addresses, and a column with path `address.city`:

```text
error: column city: path 'address.city' returned 2 values
```

You have three honest choices: pick one (`address.first().city`, or better, filter: `address.where(use = 'home').first().city`); make one row per address with `forEach` (below); or declare the column a collection with `"collection": true`, which returns an array, and which tabular outputs such as CSV cannot hold. The error is a feature: it forces the choice into the open.

## Filtering rows with `where`

A `where` at the top of the view keeps only the resources for which a FHIRPath expression is true. The blood pressure view reads every `Observation` but keeps only blood pressure panels, then takes each number from the component with the right LOINC code:

```json
{
  "name": "blood_pressure",
  "resource": "Observation",
  "constant": [
    { "name": "loinc", "valueUri": "http://loinc.org" },
    { "name": "bp_panel", "valueCode": "85354-9" },
    { "name": "systolic", "valueCode": "8480-6" },
    { "name": "diastolic", "valueCode": "8462-4" }
  ],
  "where": [{ "path": "code.coding.where(system = %loinc and code = %bp_panel).exists()" }],
  "select": [{
    "column": [
      { "name": "observation_id", "path": "getResourceKey()", "type": "string" },
      { "name": "patient_id", "path": "subject.getReferenceKey(Patient)", "type": "string" },
      { "name": "status", "path": "status", "type": "code" },
      { "name": "measured_at", "path": "effective.ofType(dateTime)", "type": "dateTime" },
      { "name": "systolic_mmhg", "type": "decimal",
        "path": "component.where(code.coding.where(system = %loinc and code = %systolic).exists()).value.ofType(Quantity).value.first()" },
      { "name": "diastolic_mmhg", "type": "decimal",
        "path": "component.where(code.coding.where(system = %loinc and code = %diastolic).exists()).value.ofType(Quantity).value.first()" }
    ]
  }]
}
```

The components are found by code, so their order in the record ([Part 1](../why-health-data-is-hard/#records-are-nested)) does not matter. Of 426,642 synthetic observations, 10,087 pass the `where`.

## One row per item: `forEach` and `forEachOrNull`

To make one row per element of a list, use `forEach`. It applies to the columns and nested selects in the same `select`. With three patients, one with two addresses, one with one, one with none:

```json
"select": [
  { "column": [{ "name": "patient_id", "path": "getResourceKey()" }] },
  { "forEach": "address", "column": [{ "name": "city", "path": "city" }] }
]
```

```text
forEach:       (a, Boston) (a, Quincy) (b, Salem)
forEachOrNull: (a, Boston) (a, Quincy) (b, Salem) (c, NULL)
```

`forEach` is like an inner join: patient `c`, with no address, disappears. `forEachOrNull` is like a left outer join: `c` stays, with a null city. Choose deliberately: a table of addresses wants `forEach`; a table of patients that happens to show an address wants `forEachOrNull`, or every patient without one silently drops out of every count built on it.

The capstone's patient view uses `forEachOrNull` with a filter, to take one home address per patient and keep patients without one:

```json
{ "forEachOrNull": "address.where(use = 'home' or use.empty()).first()",
  "column": [
    { "name": "city", "path": "city", "type": "string" },
    { "name": "state", "path": "state", "type": "string" },
    { "name": "postal_code", "path": "postalCode", "type": "string" }
  ] }
```

Two selects side by side combine as a **product**: every row from one with every row from the other. That is fine when one side produces one row per resource, as here. Two `forEach` siblings over different lists multiply, the same way the unnest did in [Part 1](../why-health-data-is-hard/#records-are-nested).

`unionAll` does the opposite: it stacks the rows of several selects, which must have the same columns. Use it to make one table from two lists of the same shape, such as a patient's own addresses and their contacts' addresses.

## Joins: resource keys and reference keys

A view reads one resource type. It never joins. Instead, views produce **keys** you join on afterwards, in SQL:

- `getResourceKey()`, used on the resource itself, returns a key for the row.
- `getReferenceKey()`, used on a reference, returns the key of the resource it points to. The two are designed to be equal for the same resource, so `immunization.patient_id = patient.patient_id` joins correctly.

`getReferenceKey(Patient)` also checks the type: if the reference points to something other than a `Patient`, it returns empty. The specification requires runners to handle the relative form `Patient/123`. Other forms, such as the conditional references Synthea uses for locations ([Part 1](../why-health-data-is-hard/#records-are-spread-across-systems)), are left to the runner: one may return empty, another something unexpected. `viewrun.py`, asked for `getReferenceKey()` without a type on Synthea's `Location?identifier=https://github.com/synthetichealth/synthea|d1856ad0-…`, returns `synthea|d1856ad0-…`, which matches no location key. Test this with your runner and your data.

With the four views loaded, the join is plain SQL:

```sql
SELECT p.patient_id, p.birth_date, i.cvx_code, i.occurred_at
FROM read_parquet('data/views/immunization.parquet') AS i
JOIN read_parquet('data/views/patient.parquet') AS p USING (patient_id)
WHERE i.cvx_code IN ('03', '04', '05', '94');
```

## What views cannot do

The specification is explicit: a single ViewDefinition does not join resources, and has no sorting, aggregation or limits. Those belong to the analytics layer. In practice, also:

- **No reaching into other resources.** A view of `Immunization` cannot read the patient's birth date. Join later.
- **No terminology.** A view cannot ask “is this code in the measles value set?”. It can compare with a fixed code, as the blood pressure view does, or you join to a value set table in SQL ([Part 4](../modelling/#staging-one-clean-row-per-thing)). The 3.0.0 ballot adds a way to bring terminology in.
- **Only the FHIRPath that runners support.** Every runner must implement two extra functions, `getResourceKey` and `getReferenceKey`. Beyond that, the **ShareableViewDefinition** profile (a **profile** is a set of extra rules that a resource, or here a view, must meet on top of its base definition) defines a subset of FHIRPath that every runner claiming conformance to it must implement: literals, `where`, `exists`, `empty`, `extension`, `ofType`, `first`, the boolean, maths and comparison operators, and indexers; other runners should, if they mean to run shared views. A view that uses only this subset will run on any conforming runner. Functions such as `join`, `lowBoundary` and `highBoundary` are listed as experimental.

The two profiles are worth using as checklists. A **ShareableViewDefinition** must have a `url`, a `name`, the FHIR version, and a `type` on every column, so that another system interprets it the same way. A **TabularViewDefinition** has no collection columns, so its output fits a CSV file or a plain SQL table.

## Running views

### A small runner, to see how it works

The capstone includes [`viewrun.py`](https://github.com/samhq/guides/tree/main/examples/analytics/viewrun.py), a view runner of about 200 lines, written to be read. It uses the open-source **fhirpathpy** library to evaluate FHIRPath, and implements the rest itself. Its heart is one recursive function that turns one select element into rows:

```python
def _select(sel, node, env):
    """Rows produced by one select element (and its nested selects) for one node."""
    for w in sel.get("where", []):
        if _eval(node, w["path"], env) != [True]:
            return []

    loop = next((k for k in ("forEach", "forEachOrNull", "repeat") if k in sel), None)
    if loop:
        nodes = _descendants(node, sel["repeat"], env) if loop == "repeat" else _eval(node, sel[loop], env)
        if not nodes and loop == "forEachOrNull":
            nodes = [None]                     # one row, with nulls for everything below
        inner = {k: v for k, v in sel.items() if k not in (loop, "where")}
        rows = []
        for i, n in enumerate(nodes):
            rows.extend(_select(inner, n if n is not None else {}, {**env, "rowIndex": i}))
        return rows

    parts = []
    if "column" in sel:
        parts.append([_columns(sel, node, env)])
    for child in sel.get("select", []):
        parts.append(_select(child, node, env))
    if "unionAll" in sel:
        parts.append([row for b in sel["unionAll"] for row in _select(b, node, env)])
    return _product(parts)                     # every row of each part with every row of the others
```

(The real function also checks that `where` returns a boolean and that `unionAll` branches have the same columns. One shortcut is worth knowing: inside a `forEach`, fhirpathpy no longer knows the FHIR type of the nodes, so it cannot resolve `ofType()` there. `viewrun.py` rewrites `value.ofType(Quantity)` to the field it names, `valueQuantity`, before evaluating, as the reference implementation does. That works for the choice elements in these views, but it is a shortcut, not a general implementation.)

The SQL on FHIR project publishes a test suite: JSON files, each with sample resources, views and the rows they must produce. Running the suite, pinned to a commit of the `sql-on-fhir.js` repository (the first run clones that repository from GitHub into `data/sql-on-fhir.js`, so it needs the internet once; later runs use the copy):

```bash
python3 tests/test_viewrun.py
```

<!-- check-output dir=examples/analytics run="python3 tests/test_viewrun.py" -->
```text
ok   1.10 comes back as 1.10, is stored as exactly 1.10, and 1.2345 is refused, not rounded
136 passed, 8 failed, of 144 official tests
```

The first line is a check of exact decimals, explained in [Loading the views](#loading-the-views). The eight failures all use `lowBoundary()` and `highBoundary()`, the experimental FHIRPath functions, which fhirpathpy does not implement. The suite also covers `repeat` and `%rowIndex`, from later drafts, which `viewrun.py` supports.

### An independent runner, to check the first

A second, independent implementation catches mistakes that one implementation's tests share. **pysof** is a SQL on FHIR runner written in Rust, with Python bindings. Running every capstone view with both (it took about a minute and a half on a two-core machine):

```bash
python3 tests/compare_runners.py
```

```text
ok   patient         viewrun   4771 rows, pysof   4771 rows
ok   immunization    viewrun  66462 rows, pysof  66462 rows
ok   condition       viewrun  39680 rows, pysof  39680 rows
ok   blood_pressure  viewrun  10087 rows, pysof  10087 rows

pysof 0.2.13: all views agree
```

Same rows, value for value (decimals are compared by value: pysof writes a reading of `1.10` as `1.1`, see [Loading the views](#loading-the-views)). That agreement is the practical meaning of “portable”: you can develop views with one runner and run them in production with another. `load.py --runner pysof` uses pysof for the whole capstone.

### Runners inside servers and engines

Many FHIR servers and analytics platforms run ViewDefinitions themselves, some by translating them into SQL for their own database. The SQL on FHIR site keeps a [list of implementations](https://sql-on-fhir.org/extra/impls.html), with their results on the test suite. Version 3 defines HTTP operations for this: `$sql-run`, which runs a view (or a shared SQL query) and returns the rows directly, and `$sql-export`, which runs them in bulk and writes files such as Parquet. Earlier drafts used the names `$viewdefinition-run` and `$viewdefinition-export`, which were never published but appear in some servers that implemented the drafts. Check which operation names a server's **CapabilityStatement** (the resource in which a FHIR server says what it supports) lists before relying on them.

## Write and run a view of your own

Reading views is one thing; writing one is how they make sense. Here is a new view, written from nothing: one row per patient's official name. Save it as a file in `examples/analytics` (say `my_view.py`) and run it with `python3 my_view.py`, after the capstone's `generate.py`:

```python
import json
import sys

sys.path.insert(0, ".")
import viewrun

view = {
    "resourceType": "https://sql-on-fhir.org/ig/StructureDefinition/ViewDefinition",
    "name": "patient_name",
    "status": "draft",
    "resource": "Patient",
    "select": [
        {"column": [
            {"name": "patient_id", "path": "getResourceKey()"},
            {"name": "gender", "path": "gender"},
        ]},
        {"forEach": "name.where(use = 'official')",
         "column": [
            {"name": "family", "path": "family"},
            {"name": "given", "path": "given.first()"},
        ]},
    ],
}

with open("data/synthea/children/fhir/Patient.ndjson") as f:
    patients = sorted((json.loads(line) for line in f), key=lambda p: p["id"])[:3]

for row in viewrun.run(view, patients):
    print(row)
```

<!-- check-output dir=examples/analytics run="sed -n '/^import json$/,/^    print(row)$/p' ../../src/content/docs/analytics/sql-on-fhir.md | python3 -" -->
```text
{'patient_id': '00252581-8d10-dd1b-ed30-c47ed5775f4a', 'gender': 'male', 'family': 'Schroeder447', 'given': 'Brain142'}
{'patient_id': '00254737-85d0-e2cc-2686-e62c00d3ff5a', 'gender': 'female', 'family': 'Boehm581', 'given': 'Elodia940'}
{'patient_id': '00498127-c2b7-f0c9-dd49-b4933431cd97', 'gender': 'female', 'family': 'Dickinson688', 'given': 'Graciela518'}
```

The script reads every child and keeps the three with the lowest ids. Taking the first three lines of the file would not do: Synthea writes the lines in a different order on each run, so you would get different patients from the page. `viewrun.run(view, resources)` takes the view as a Python dictionary and a list of resources, and returns the rows; `viewrun.run_ndjson(view, path)` does the same over a whole NDJSON file, one row at a time. The view is plain JSON, so the same dictionary saved as a file would run unchanged in pysof or any other runner. (The numbers after the names are Synthea's, to keep its invented names unique.) The [Things to try](#things-to-try) below change this view to see what `forEach` and `forEachOrNull` do to the number of rows.

## Loading the views

The capstone's `load.py` runs each view over the files it needs, gives each column a SQL type from its FHIR type (`dateTime` becomes `TIMESTAMPTZ`, `date` becomes `DATE`, `decimal` becomes `DECIMAL(18, 3)`), sorts the rows, and writes one Parquet file per view:

```text
patient            4771 rows      14.9 MB of NDJSON ->  0.21 MB of Parquet
immunization      66462 rows      47.6 MB of NDJSON ->  1.85 MB of Parquet
condition         39680 rows      39.6 MB of NDJSON ->  1.38 MB of Parquet
blood_pressure    10087 rows     438.7 MB of NDJSON ->  0.41 MB of Parquet
```

Sorting makes the files identical on every run, which lets CI compare outputs exactly ([Part 11](../capstone/)). Decimals keep their exact value all the way to the table. `viewrun.py` reads the JSON numbers as Python `Decimal` values, never as binary floating-point numbers, so a reading written `1.10` comes back from it as `1.10`. pysof keeps the value but not always the way it was written: `1.10` comes back as `1.1`, and `120.0` as the text `"120.0"`, which `load.py` turns back into a number. In the table every decimal has three places (`1.10` is stored as `1.100`), and `load.py` refuses a value with more places rather than round it. Three places is a choice for this data set: Synthea writes blood pressures with at most three, but other Synthea quantities have four or more, so a view over one of them needs a larger `DECIMAL_PLACES` in `load.py`. `tests/test_viewrun.py` checks these rules before it runs the official tests.

Some habits that keep views useful:

- **Keep views close to the source.** A view should flatten, not decide. Choosing which statuses count, which codes mean measles or which readings are plausible belongs in the models ([Part 4](../modelling/)), where the rules are visible together.
- **Filter by system, find by code.** Never by position.
- **Type every column**, and name columns in one style (the capstone uses `snake_case` and units in the name: `systolic_mmhg`).
- **Version views with the code**, and test them on small sample resources, the way the official suite does.

## What's changing in version 3

The 3.0.0 ballot moves SQL on FHIR to HL7. The main changes, from its change log (read from the continuous build, version 3.1.0-draft, generated 24 November 2026):

- **ViewDefinition becomes a FHIR R6 resource.** In 2.0.0 it is a **logical model** (a data structure defined in FHIR's format that is not itself a FHIR resource); in version 3 it is an *additional resource* for FHIR R6, and the guide declares `fhirVersion` `6.0.0-ballot3`. R6 itself is still in ballot.
- A view's `resourceType` becomes plain `ViewDefinition`, instead of the **canonical URL** (the permanent address that identifies a definition) of the logical model that 2.0.0 views use.
- The canonical base moves from `https://sql-on-fhir.org/ig` to `http://hl7.org/fhir/uv/sql-on-fhir`, and the package from `org.sql-on-fhir.ig` to `hl7.fhir.uv.sql-on-fhir`.
- `identifier` changes from 0..1 to 0..*, so in JSON it becomes an array.
- A `select` may carry at most one of `forEach`, `forEachOrNull` and the new `repeat` (for recursive structures such as nested questionnaire items). `%rowIndex`, the position of a row within a `forEach`, is added.
- Two profiles of the FHIR `Library` resource are added: **SQLQuery**, a shareable, parameterised SQL query that runs over the view tables, with variants for SQL dialects; and **SQLView**, which exposes a query's result as a table that other queries can use.
- The operations `$sql-run` and `$sql-export` are defined; 2.0.0 defined none.

Converting a 2.0.0 view is mostly a matter of changing `resourceType` and any canonical URLs, and turning `identifier` into an array, but a system that stores views as FHIR resources has to move to R6 to store version 3 views. The capstone's views stay on 2.0.0, which every runner tested here supports.

## Things to try

1. In the lab [above](#write-and-run-a-view-of-your-own), change `forEach` to run over every name, `"forEach": "name"`, and run the view over all the adults with `viewrun.run_ndjson(view, "data/synthea/adults/fhir/Patient.ndjson")`. Count the rows.

   <details><summary>What you should see</summary>

   2,366 rows for 1,761 adults. `forEach` gives one row per name, and Synthea gives married adults a maiden name as well as their official one. One resource, several rows: the view's grain is now names, not people, and a count of rows is no longer a count of patients.

   </details>

2. Now keep only maiden names, `"forEach": "name.where(use = 'maiden')"`, and run it over the adults. Then change `forEach` to `forEachOrNull` and run it again.

   <details><summary>What you should see</summary>

   605 rows with `forEach`, 1,761 with `forEachOrNull`. `forEach` drops every adult who has no maiden name; `forEachOrNull` keeps them, with nulls in the name columns. Choose `forEachOrNull` when a table must keep one row for everyone, such as a patient list.

   </details>

3. Add a column for the vaccine's name to a copy of `views/immunization.json`: `{"name": "vaccine", "path": "vaccineCode.coding.where(system = %cvx).display.first()"}`. Run it over the first ten immunisations with `viewrun.run`.

   <details><summary>What you should see</summary>

   Each row now carries the display text that Synthea wrote beside the code, such as *Hep B, adolescent or pediatric* for CVX `08`. Display text is for people: it varies between systems and versions, so the models still join on the code.

   </details>

## Sources

- SQL on FHIR, version 2.0.0, 9 October 2024: home page (layers, non-goals) and ViewDefinition, including required functions, unnesting semantics, `getResourceKey` and `getReferenceKey`, and the ShareableViewDefinition and TabularViewDefinition profiles ([sql-on-fhir.org/ig/2.0.0](https://sql-on-fhir.org/ig/2.0.0/)).
- HL7, *SQL on FHIR* version 3, change log in the continuous build, 3.1.0-draft generated 24 November 2026, read 24 December 2026: operations `$sql-run` and `$sql-export`, the R6 additional resource, and the other changes ([build.fhir.org/ig/HL7/sql-on-fhir](https://build.fhir.org/ig/HL7/sql-on-fhir/en/changes.html)); source repository, including the FHIRPath requirements of the ShareableViewDefinition profile ([github.com/FHIR/sql-on-fhir-v2](https://github.com/FHIR/sql-on-fhir-v2)), read 25 December 2026.
- SQL on FHIR test suite and reference implementation, `sql-on-fhir.js`, commit 7fba790 ([github.com/FHIR/sql-on-fhir.js](https://github.com/FHIR/sql-on-fhir.js)); implementations list ([sql-on-fhir.org](https://sql-on-fhir.org/extra/impls.html)).
- Grimes J, Brush R, Rhyzhikov N, et al. SQL on FHIR: tabular views of FHIR data using FHIRPath. *npj Digital Medicine* 2025;8 ([doi.org/10.1038/s41746-025-01708-w](https://doi.org/10.1038/s41746-025-01708-w)).
- fhirpathpy 3.0.3 ([pypi.org/project/fhirpathpy](https://pypi.org/project/fhirpathpy/)); pysof 0.2.13, Python bindings for the Helios SQL on FHIR implementation ([pypi.org/project/pysof](https://pypi.org/project/pysof/)).
- HL7, FHIRPath ([hl7.org/fhirpath](https://hl7.org/fhirpath/)).
- Results from the capstone's views and tests, December 2026.
