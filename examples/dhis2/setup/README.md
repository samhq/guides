# Setting up DHIS2 from scratch

Code for [Part 15 of the DHIS2 guide](https://healthdataguides.com/dhis2/setting-up-from-scratch/):
a monthly hypertension report configured on an empty DHIS2 from one metadata file.

| File | What it is |
|---|---|
| `metadata.json` | the whole configuration: org units and levels, the category model with fixed option combo UIDs, two data elements, a data set, an indicator type, an indicator and a validation rule |
| `docker-compose.yml` | an empty DHIS2 2.43.3 and its PostGIS database |
| `dhis.conf` | DHIS2's database settings for the compose file |
| `setup.py` | imports the metadata, enters a month of data, runs the validation rule and checks the indicator in analytics |

Requires Docker and Python 3.10+ (standard library only).

```bash
docker compose up -d            # wait about a minute for http://localhost:8080
python3 setup.py                # every step, with checks; exits 1 if any fail
docker compose down -v          # remove the instance and its data
```

`setup.py` takes the server as its first argument (default `http://localhost:8080`) and
the login from `DHIS2_AUTH` (default `admin:district`, the empty instance's published
login; change it on anything others can reach).

`python3 setup.py <server> --validate-only` only checks the metadata
(`importMode=VALIDATE`) and changes nothing. Against the public demo it fails on
purpose: the demo already has org unit levels 1 to 3. Part 15 explains why.
Please run nothing else against the shared demo.
