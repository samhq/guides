# FHIR guide capstone: the clinic app

The capstone of the [FHIR guide](https://healthdataguides.com/fhir/capstone/) (Part 21): a client
for the use cases of the Part 13 IG (`../ig-design`), and a run of a day at the clinic against a
real server.

- `clinic_client.py` – the client: checking the server, registering patients, validating before
  sending, checking codes against a value set, recording visits in transactions, safe updates,
  paged searches and errors. Needs `pip install requests`.
- `run.py` – the scenario, with a check at every step.

## Run it

1. Start HAPI FHIR with the packages the IG builds on (IPS, and the extensions package IPS uses):

   ```bash
   docker run -d --name fhir -p 127.0.0.1:8080:8080 \
     -e hapi.fhir.implementationguides.ips.name=hl7.fhir.uv.ips \
     -e hapi.fhir.implementationguides.ips.version=2.0.1 \
     -e hapi.fhir.implementationguides.ips.installMode=STORE_AND_INSTALL \
     -e hapi.fhir.implementationguides.ext.name=hl7.fhir.uv.extensions.r4 \
     -e hapi.fhir.implementationguides.ext.version=5.3.0 \
     -e hapi.fhir.implementationguides.ext.installMode=STORE_AND_INSTALL \
     hapiproject/hapi:v9.0.0-1
   ```

   The server downloads the two packages from the FHIR package registry as it starts, and
   does not start if the registry is unreachable. To install them from files instead, as CI
   does, download them once with `python3 fetch_packages.py "hl7.fhir.uv.ips#2.0.1"
   "hl7.fhir.uv.extensions.r4#5.3.0"` (from `examples/fhir`; it retries, and tries a second
   registry), then add `-v "$PWD/packages:/packages:ro"` and, for each package, a
   `packageUrl`, such as
   `-e hapi.fhir.implementationguides.ips.packageUrl=file:///packages/hl7.fhir.uv.ips-2.0.1.tgz`.

2. Compile the IG: `cd ../ig-design && sushi .` (or `python3 check_ig.py ig-design` from `examples/fhir`).
3. From `examples/fhir`: `python3 capstone/run.py`. The first validation takes a minute or two
   while the server prepares its validator. It removes what an earlier run left before it starts,
   so you can run it again on the same server.

The diagnosis codes are checked on the public terminology server `tx.fhir.org`, which needs
internet access and is meant for testing, not production.
