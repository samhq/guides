# OMOP examples

Code from the "OMOP in depth" parts of the [health data analytics and privacy guide](https://healthdataguides.com/analytics/omop-tables/).

```bash
python3 run.py            # first, from examples/analytics: the capstone makes data/views
python3 omop/run.py       # fetch the samples, run the queries, the ETL and the checks
python3 omop/verify.py    # compare the outputs with omop/expected/ (--update accepts new ones)
```

| File | What it is | Guide part |
|---|---|---|
| `fetch.py` | downloads two OHDSI sample databases from a fixed commit of [EunomiaDatasets](https://github.com/OHDSI/EunomiaDatasets) and checks their SHA-256 | all |
| `load.py` | loads GiBleed (CDM 5.5) into `data/omop/gibleed.duckdb`, and builds the small vocabulary used by the ETL in `data/omop/vocab.duckdb` | all |
| `sql/tables_*.sql` | people, observation periods, one person's records, records outside observation, source and standard codes, eras | The tables in practice |
| `sql/vocab_*.sql` | concepts, "Maps to", descendants, rolling drugs up to ingredients, `source_to_concept_map` | Vocabularies in practice |
| `etl/0*.sql`, `etl/report.sql` | an ETL from the capstone's FHIR views into OMOP, and a report on what it loaded, mapped and left out | ETL: from records to OMOP |
| `checks.sql` | nine data quality checks in the style of the Data Quality Dashboard, run on both databases | ETL; Cohorts and quality |
| `sql/cohort_*.sql` | new users of two drugs, bleeding during the following year, and who is in each cohort | Cohorts, characterisation and quality |
| `run.py`, `verify.py`, `expected/` | runs everything; compares the 23 outputs exactly | all |

## Licences

Code: MIT. The sample databases come from OHDSI's EunomiaDatasets (Apache 2.0) and are
downloaded when you run the examples; nothing from them is committed here. They contain codes and
terms from SNOMED CT, LOINC, RxNorm, CVX and ICD-10-CM, which keep their own licences: the
hierarchy table (`concept_ancestor`) in particular is SNOMED CT content beyond its free Global
Patient Set. See the guide's Sources page and [`NOTICE`](../../../NOTICE).

The sample vocabularies are small subsets, so the ETL leaves many codes unmapped that a full
vocabulary from [Athena](https://athena.ohdsi.org/) would map. The results are examples, not
evidence about any drug.
