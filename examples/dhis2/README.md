# DHIS2 examples

Code from the [DHIS2 guide](https://healthdataguides.com/dhis2/).

- `cocmap.py` – list the category option combos a data element accepts in a data set (guide, Part 6)
- `capstone/` – compute first measles doses from FHIR records and report them to DHIS2 (guide, Part 14)
- `setup/` – configure a reporting programme on an empty DHIS2 from one metadata file (guide, Part 15; see `setup/README.md`)

## Capstone

| File | What it is |
|---|---|
| `fhir/records.json` | 18 test children as FHIR R4 Bundles: Patient, Immunization, Encounter, Location |
| `valuesets.json` | the measles-containing vaccine value set (CVX 03, 04, 05, 94) |
| `mapping.json` | the mapping table: session and age group to DHIS2 category option combo, facility code to org unit |
| `MeaslesDosesDHIS2.cql` + `compute_cql.mjs` | the dose logic in CQL, run with the CQL guide's tooling |
| `doses.py` | the same logic in plain Python |
| `build_report.py` | dose rows to a DHIS2 data value set |
| `send.py` | preflight checks, dry run, import, read-back, delete |
| `verify.py` | offline check that both versions give the expected report |

Requires Python 3.10+ (standard library only) and Node.js 22+.

```bash
(cd ../cql && npm ci)                 # once, for the CQL engine
cd capstone
python3 verify.py                     # offline: Python and CQL agree

python3 build_report.py --period 202611 --out out/dvs.json            # Python
python3 build_report.py --period 202611 --engine cql --out out/dvs.json   # or CQL

export DHIS2=https://play.im.dhis2.org/stable-2-43-3
export AUTH=admin:district            # the public demo's published login
python3 send.py out/dvs.json          # preflight and dry run only
python3 send.py out/dvs.json --send   # import and read back
python3 send.py out/dvs.json --delete # tidy up the shared demo afterwards
```

The demo is shared and reset from time to time; its URL changes with each DHIS2
release. Please delete what you send.
