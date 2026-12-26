# DHIS2 examples

Code from the [DHIS2 guide](https://healthdataguides.com/dhis2/).

- `cocmap.py` – list the category option combos a data element accepts in a data set (guide, Part 6)
- `periods.py` – turn a date into a DHIS2 period code; the answer to Part 4's writing exercise
- `dryruns/` – every payload the guide says DHIS2 refuses (or accepts), and `run.py`, which sends each one as a dry run or validate-only request and checks the answer (Parts 3, 4, 6 and 9)
- `demo/` – scripts for the workbench's copy of the demo: `prepare.py` builds its analytics tables, `check_pages.py` runs the pages' read requests and compares the answers, `part8_on_copy.py` runs Part 8's writes and checks their outcomes, `capstone_on_copy.py` runs the capstone end to end
- `capstone/` – compute first measles doses from FHIR records and report them to DHIS2 (guide, Part 14)
- `setup/` – configure a reporting programme on an empty DHIS2 from one metadata file (guide, Part 15; see `setup/README.md`)

The public demo is for reading and dry runs only. Everything that writes runs on a DHIS2 of
your own: the workbench's copy of the demo (`docker compose --profile dhis2-demo up -d`, at
`http://localhost:8080`) or the empty instance of Part 15. The scripts that write refuse a
server that is not yours: `prepare.py`, `part8_on_copy.py`, `capstone_on_copy.py` and `setup.py`
(unless `--validate-only`) accept only localhost, and `send.py` (`--send`, `--delete`) and
`integration_user.py` refuse the public demo. `python3 test_guards.py` checks every one of these
refusals, offline.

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
| `test_send.py` | offline tests of `send.py`'s read-back (zeros) and calendar check |

Requires Python 3.11+ (standard library only) and Node.js 22+.

```bash
(cd ../cql && npm ci)                 # once, for the CQL engine
cd capstone
python3 verify.py                     # offline: Python and CQL agree
python3 test_send.py                  # offline: the read-back and calendar check

python3 build_report.py --period 202611 --out out/dvs.json            # Python
python3 build_report.py --period 202611 --engine cql --out out/dvs.json   # or CQL

export AUTH=admin:district            # the demo's published login
DHIS2=https://play.im.dhis2.org/stable-2-43-3 python3 send.py out/dvs.json   # preflight and dry run only

export DHIS2=http://localhost:8080    # your copy of the demo, for anything that writes
python3 send.py out/dvs.json --send   # import and read back
python3 send.py out/dvs.json --delete # remove the values again
```

The public demo's URL changes with each DHIS2 release; the guide's first page shows how to find
the current one.
