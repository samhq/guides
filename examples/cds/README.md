# CDS Hooks examples

The code for the [CDS Hooks guide](https://healthdataguides.com/cds-hooks/): a CDS service in
Node.js and a client (a make-believe EHR) in Python, for the imaginary Riverside Clinic.

```
service/          the CDS service (Node.js, no web framework)
  server.mjs      discovery, the service endpoints, feedback, CORS and errors
  jwt.mjs         checking the client's signed token
  data.mjs        prefetch templates, and fetching what the client did not send
  logic.mjs       running the CQL with the CQL guide's engine (../cql/cql.mjs)
  cards.mjs       building cards, suggestions and actions
  services/       bp-follow-up (patient-view), nsaid-kidney (order-sign),
                  bp-follow-up-plandefinition (the same rule as a FHIR PlanDefinition)
  cql/            the CQL libraries behind the rules
  test/           the service's tests (npm test)
client/           the client (Python)
  cds_client.py   discovery, prefetch, signing, calling, applying actions, feedback
  ehr.py          try the services by hand
  seed.py         load the example patients and the PlanDefinition
  run.py          check everything end to end
pages/            CI's run of the guide pages' own commands
  check.py        the capstone's morning, the pages' curl calls and Part 10's token
  service.sh      starts the service in the background for a page's command
solutions/        answers to exercises (potassium: Part 12's own service)
terminology/      the value sets the rules use
plandefinition/   the PlanDefinition the knowledge server runs
```

The rules are teaching examples, not clinical advice.

## Run it

With the [workbench](https://healthdataguides.com/run-the-examples/), everything is installed:

```bash
cd workbench && docker compose --profile cds up -d && docker compose exec tools bash
```

Without it, you need Node.js 22, Python 3.11 or later, and Docker for the FHIR server:

```bash
(cd examples/cql && npm ci)                  # the CQL engine the service uses
pip install -r examples/cds/client/requirements.txt
docker compose -f examples/cds/docker-compose.yml up -d
```

Then, once `http://localhost:8080/fhir/metadata` answers:

```bash
cd examples/cds/client && python3 seed.py    # the patients, value sets and PlanDefinition
cd ../service && npm start                   # the service, on http://localhost:3300
# in a second terminal:
cd examples/cds/client && python3 ehr.py view cds-asha
python3 ehr.py order cds-chen naproxen --accept 1 --sign
```

To check everything at once (stop your own service first; this starts its own):

```bash
cd examples/cds/service && npm test          # the service's tests, no servers needed
cd ../client && python3 run.py               # end to end, against the FHIR server
cd ../pages && python3 check.py              # the pages' own commands, against the FHIR server
```

## The patients

| Patient | What the data shows | What the services say |
|---|---|---|
| `cds-asha` | Last two blood pressures 152/94 and 148/91, no treatment | bp-follow-up: a warning |
| `cds-ben` | Raised readings, on amlodipine | Nothing |
| `cds-chen` | eGFR 24 | nsaid-kidney, for naproxen: critical, and a system action |
| `cds-dara` | eGFR 45 | nsaid-kidney, for naproxen: a warning |
| `cds-eli` | One raised reading, eGFR 85 | Nothing |
| `cds-fay` | Raised readings, on lisinopril recorded by reference to a Medication | Nothing |

`seed.py` sets dates relative to today, and running it again resets the patients.

## Licences

Code: MIT. Value sets use LOINC codes (LOINC licence) and RxNorm codes (public domain, from
the US National Library of Medicine). The ServiceRequest uses one SNOMED CT code; see the
guide's licence notes for SNOMED CT use.
