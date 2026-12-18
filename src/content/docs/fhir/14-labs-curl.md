---
title: "Hands-on labs: curl"
description: "These labs turn the earlier parts into practice. Lab A uses only curl, so anyone can follow it. Lab B does the same in Python, and Lab C in Java and Kotlin with HAPI FHIR."
sidebar:
  order: 14
  label: "14. Labs: curl"
---

These labs turn the earlier parts into practice. Lab A uses only `curl`, so anyone can follow it. Lab B does the same in Python, and Lab C in Java and Kotlin with HAPI FHIR.

**Which server?** The public HAPI test server at `https://hapi.fhir.org/baseR4` is free and needs no login. Two warnings: **everything you put there is public**, and it is wiped from time to time. Never use real patient data. If it is slow or down, run your own server in two minutes with Docker ([Part 15](../15-your-own-server/)) and use `http://localhost:8080/fhir` instead.

To avoid clashing with other people’s test data, invent your own identifier system, such as `http://example.org/<yourname>/id`.

## Lab A: FHIR with curl

Set up a few shell variables:

```bash
BASE=https://hapi.fhir.org/baseR4
JSON='Content-Type: application/fhir+json'
ACCEPT='Accept: application/fhir+json'
```

**A1. Look at the server’s capabilities.**

```bash
curl -s -H "$ACCEPT" "$BASE/metadata" | head -c 1500
```

Find `fhirVersion` and scroll through `rest[0].resource` to see the supported types.

**A2. Create a patient.**

```bash
curl -s -i -X POST "$BASE/Patient" -H "$JSON" -H "$ACCEPT" \
  -H 'Prefer: return=representation' \
  -d '{
    "resourceType": "Patient",
    "identifier": [{ "system": "http://example.org/yourname/id", "value": "P-0001" }],
    "name": [{ "family": "Rahman", "given": ["Amina"] }],
    "gender": "female",
    "birthDate": "1988-04-12"
  }'
```

The `-i` flag shows the headers. Note the `Location` header and the `id` in the body. Save the id:

```bash
PID=<the id from the response>
```

**A3. Read it back.**

```bash
curl -s -H "$ACCEPT" "$BASE/Patient/$PID"
```

**A4. Search for it, by name and by identifier.**

```bash
curl -s -H "$ACCEPT" "$BASE/Patient?family=rahman&given=amina&_count=5"
curl -s -H "$ACCEPT" "$BASE/Patient?identifier=http://example.org/yourname/id|P-0001"
```

The first may return other people’s test patients too. The identifier search should return only yours. That is the difference between a name and an identifier in practice.

**A5. Add an HbA1c result.**

```bash
curl -s -X POST "$BASE/Observation" -H "$JSON" -H "$ACCEPT" -d "{
  \"resourceType\": \"Observation\",
  \"status\": \"final\",
  \"category\": [{ \"coding\": [{ \"system\": \"http://terminology.hl7.org/CodeSystem/observation-category\", \"code\": \"laboratory\" }] }],
  \"code\": { \"coding\": [{ \"system\": \"http://loinc.org\", \"code\": \"4548-4\", \"display\": \"Hemoglobin A1c/Hemoglobin.total in Blood\" }] },
  \"subject\": { \"reference\": \"Patient/$PID\" },
  \"effectiveDateTime\": \"2026-11-03T09:30:00+06:00\",
  \"valueQuantity\": { \"value\": 7.2, \"unit\": \"%\", \"system\": \"http://unitsofmeasure.org\", \"code\": \"%\" }
}"
```

The double quotes let the shell insert `$PID`. That is why the inner quotes are escaped.

**A6. Search observations with the patient included.**

```bash
curl -s -H "$ACCEPT" "$BASE/Observation?subject=Patient/$PID&code=http://loinc.org|4548-4&_include=Observation:subject"
```

Look at `entry[].search.mode`: one `match` (the Observation) and one `include` (the Patient).

**A7. Update safely with If-Match.** First check the current version:

```bash
curl -s -I -H "$ACCEPT" "$BASE/Patient/$PID" | grep -i etag
```

Then send the whole resource with a change, and the version you saw:

```bash
curl -s -i -X PUT "$BASE/Patient/$PID" -H "$JSON" -H "$ACCEPT" -H 'If-Match: W/"1"' -d "{
  \"resourceType\": \"Patient\", \"id\": \"$PID\",
  \"identifier\": [{ \"system\": \"http://example.org/yourname/id\", \"value\": \"P-0001\" }],
  \"name\": [{ \"family\": \"Rahman\", \"given\": [\"Amina\"] }],
  \"gender\": \"female\", \"birthDate\": \"1988-04-12\",
  \"telecom\": [{ \"system\": \"phone\", \"value\": \"+8801700000000\" }]
}"
```

Run the same command again without changing `If-Match`. The server should refuse, because the version is now 2. The spec calls for 412 Precondition Failed; HAPI answers 409 Conflict.

**A8. Look at the history.**

```bash
curl -s -H "$ACCEPT" "$BASE/Patient/$PID/_history"
```

**A9. Post a transaction.** Save the transaction Bundle from [Part 9](../09-bundles-and-transactions/) as `tx.json`, change the identifier system to yours, then:

```bash
curl -s -X POST "$BASE" -H "$JSON" -H "$ACCEPT" --data @tx.json
```

Post it a second time. The `ifNoneExist` on the Patient entry stops a duplicate patient. The Observation, which has no condition, is created again. Think about how you would make that idempotent too.

**A10. Get everything for the patient.**

```bash
curl -s -H "$ACCEPT" "$BASE/Patient/$PID/\$everything"
```

The `$` is escaped so the shell does not treat it as a variable.

**A11. Clean up.** Delete the observations first, then the patient:

```bash
curl -s -X DELETE "$BASE/Observation?subject=Patient/$PID"
curl -s -X DELETE "$BASE/Patient/$PID"
curl -s -i -H "$ACCEPT" "$BASE/Patient/$PID"   # expect 410 Gone
```

The first line is a conditional delete. Some servers only allow it to delete one match at a time; if it refuses, delete each Observation by id.
