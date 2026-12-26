# Setting up DHIS2 from scratch

Code for [Part 15 of the DHIS2 guide](https://healthdataguides.com/dhis2/setting-up-from-scratch/):
a monthly hypertension report configured on an empty DHIS2 from one metadata file.

| File | What it is |
|---|---|
| `metadata.json` | the whole configuration: org units and levels, the category model with fixed option combo UIDs, two data elements, a data set, an indicator type, an indicator and a validation rule |
| `docker-compose.yml` | an empty DHIS2 2.43.3 and its PostGIS database |
| `dhis.conf` | DHIS2's database settings for the compose file |
| `values-202611.json` | the month of data the page enters |
| `setup.py` | imports the metadata, enters the month, runs the validation rule and checks the indicator in analytics |
| `integration_user.py` | sets up a least-privilege integration user, role, group, sharing and token, and shows each refusal it meets |
| `metadata-with-sex.json` | the answer to "Things to try" 2: the configuration with a second category, for a new instance |

Requires Docker and Python 3.11+ (standard library only).

```bash
docker compose up -d            # a few minutes on first start; setup.py waits for it
python3 setup.py                # every step, with checks; exits 1 if any fail
python3 integration_user.py     # then the integration user; safe to run again
docker compose down -v          # remove the instance and its data
```

`setup.py` takes the server as its first argument (default `http://localhost:8080`) and
the login from `DHIS2_AUTH` (default `admin:district`, the empty instance's published
login; change it on anything others can reach).

`python3 setup.py <server> --validate-only` only checks the metadata
(`importMode=VALIDATE`) and changes nothing. Against the public demo it fails on
purpose: the demo already has org unit levels 1 to 3. Part 15 explains why.
Please run nothing else against the shared demo: `setup.py` without `--validate-only` refuses any
server that is not on localhost, and `integration_user.py` refuses the public demo.
The integration user's password is generated on each run and never printed or saved.
