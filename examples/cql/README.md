# CQL examples

Every CQL example from the [CQL guide](https://healthdataguides.com/cql/), with
the sample patients and value sets they run against.

- `libraries/` – the CQL libraries, plus FHIRHelpers 4.0.1
- `models/` – the System and FHIR R4 model info used by the translator
- `data/` – FHIR Bundles for the test patients (Amina, Karim, Rina, Jamal, Nadia, Salma, Faisal) and value set expansions
- `cases.json` – which library runs against which data
- `snapshots/` – the expected results for each case
- `cql.mjs` – helpers: translate CQL to ELM with the reference translator
  (`@cqframework/cql`), evaluate ELM with `cql-execution` and `cql-exec-fhir`
- `make_library.py` – wrap a `.cql` file, and optionally its ELM, in a FHIR Library resource (guide, Part 15)
- `vscode_layout.py` – copy the libraries, test patients and value sets into the folder layout
  IGs and the VS Code CQL extension use (guide, Part 16)
- `libraries/Exercises.cql` – the answers to every part's "Things to try"
- `testing/` – tests for the Part 15 measure, written from its definition, and mutation testing (guide, Part 16)

## Run

Requires Node.js 22 or later.

```bash
npm install
npm run verify                                         # compile everything and check results against snapshots
npm test                                               # the measure's tests (testing/), with Node's test runner
npm run mutate                                         # break the libraries on purpose; every mistake must fail a test
node run.mjs DiabetesCare amina.json valuesets.json    # run one library and print its results
node run.mjs DiabetesHbA1cPoorControl amina.json,karim.json,rina.json,jamal.json,nadia.json valuesets.json
```

Evaluations use a fixed "now" of 18 December 2026 (+06:00), so results are the same
on every machine.

## Changing an example

1. Edit the library in `libraries/` and the matching code in the guide page.
2. Run `npm run verify`. If results changed on purpose, run `npm run update-snapshots`
   and review the diff of `snapshots/` before committing.

## Notes

- `cql-execution` does not support some CQL features, such as cross-context
  (Unfiltered) references to Patient-context expressions, which the guide mentions where
  it matters. It also follows references inside the test data that a FHIR server's search
  would not (Part 11, pitfall 4).
- `node run.mjs path/to/MyLibrary.cql` runs a library of your own; `node elm.mjs <Library>`
  prints its ELM; `node tally.mjs` counts Part 15's measure; `node cql2.mjs` tries the CQL 2.0
  features of Part 20.
- FHIRHelpers and the model info files come from the
  [reference tooling](https://github.com/cqframework/clinical_quality_language),
  under the Apache License 2.0.
