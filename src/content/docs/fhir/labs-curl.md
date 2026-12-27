---
title: "Hands-on labs: curl"
description: "These labs turn the earlier parts into practice. Lab A uses only curl, so anyone can follow it. Lab B does the same in Python, and Lab C in Java and Kotlin with HAPI FHIR."
sidebar:
  order: 16
  label: "16. Labs: curl"
---

These labs turn the earlier parts into practice. Lab A uses only `curl`, so anyone can follow it. Lab B does the same in Python, and Lab C in Java and Kotlin with HAPI FHIR.

**Which server?** Your own. Start a local HAPI FHIR server with Docker ([Part 19](../your-own-server/)):

```bash
docker run -d --name fhir -p 127.0.0.1:8080:8080 hapiproject/hapi:v9.0.0-1
```

and use `http://localhost:8080/fhir`. On your own server, the results are only yours, nothing you send is public, and the labs give the same results every time. The public HAPI test server at `https://hapi.fhir.org/baseR4` works too, with two warnings: **everything you put there is public**, and it is wiped from time to time. Never use real patient data on it, and invent your own identifier system, such as `http://example.org/<yourname>/id`, to avoid other people's test data.

:::note[In the workbench]
The `fhir` profile already runs this server; skip this command. See [running the examples](../../run-the-examples/).
:::

**Tested.** Every lab in these pages is also a script in `examples/fhir/labs/`, which this guide's CI runs against a local server on every push, twice in a row, so they also work on a server you have used before: `lab_a.sh` for Lab A, and `lab_b1.py`, `lab_b2.py` and `lab_b3.py` for Lab B. Each step is checked, so if a step here stops working, the build fails. To compare with what you get, run them from `examples/fhir` (Lab A also needs `jq`):

```bash
bash labs/lab_a.sh http://localhost:8080/fhir
```

## Lab A: FHIR with curl

Set up a few shell variables:

```bash
BASE=http://localhost:8080/fhir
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

On a shared server, the first would also return other people’s test patients named Amina Rahman; the identifier search returns only yours. That is the difference between a name and an identifier in practice.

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
curl -s -H "$ACCEPT" "$BASE/Observation?subject=Patient/$PID&code=http://loinc.org|4548-4&status=final,amended,corrected&_include=Observation:subject"
```

Look at `entry[].search.mode`: one `match` (the Observation) and one `include` (the Patient). `status=final,amended,corrected` keeps only results that stand: a result marked `entered-in-error` was a mistake, and an app that shows results must never show it ([Part 3](../anatomy-of-a-resource/#modifier-elements-the-ones-you-must-not-ignore) explains why).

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

**A9. Post a transaction.** The transaction Bundle from [Part 9](../bundles-and-transactions/) is `transaction-bundle.json` in `examples/fhir`. From that folder:

```bash
curl -s -X POST "$BASE" -H "$JSON" -H "$ACCEPT" --data @transaction-bundle.json
```

Post it a second time. The `ifNoneExist` on the Patient entry stops a duplicate patient. The Observation, which has no condition, is created again; [Part 9](../bundles-and-transactions/)'s "Things to try" shows how to make it safe to resend.

**A10. Get everything for the patient.**

```bash
curl -s -H "$ACCEPT" "$BASE/Patient/$PID/\$everything"
```

The `$` is escaped so the shell does not treat it as a variable.

**A11. Clean up.** Delete the observations first, then the patient, and the same for the patient from A9's transaction:

```bash
curl -s -X DELETE "$BASE/Observation?subject=Patient/$PID"
curl -s -X DELETE "$BASE/Patient/$PID"
curl -s -i -H "$ACCEPT" "$BASE/Patient/$PID"   # expect 410 Gone
TX='http://example.org/national-id|1988123456789'
for id in $(curl -s -H "$ACCEPT" -H "Cache-Control: no-cache" "$BASE/Observation?subject:Patient.identifier=$TX&_elements=id" | jq -r '.entry[]?.resource.id'); do
  curl -s -X DELETE "$BASE/Observation/$id"
done
curl -s -X DELETE "$BASE/Patient?identifier=$TX"
```

The first line is a **conditional delete**: delete whatever matches. HAPI deletes only one match this way; when a search matches several, as the transaction's two Observations do after A9, it refuses (`HAPI-0962: Failed to DELETE ... because this search matched 2 resources`), so the loop deletes them one id at a time. Its search sends `Cache-Control: no-cache`, because HAPI reuses the results of an identical search for a minute and would list resources already deleted. The patient goes last: HAPI refuses to delete a resource that others still point at.

## Things to try

1. Repeat A2 (create the patient) without `Prefer: return=representation`. What is in the response body? It makes a second patient with the same identifier: delete it afterwards (`curl -s -X DELETE "$BASE/Patient/<its id>"`).

   <details><summary>What you should see</summary>

   HAPI still returns the created resource; the default for HAPI is `representation`. Other servers default to `minimal` and return no body, so code that needs the new resource should either send the header or read it back from `Location`.

   </details>

2. Search for the patient with `?family=rahman` and with `?family:exact=rahman`. Why do the counts differ?

   <details><summary>What you should see</summary>

   Plain string search is case-insensitive and matches the start of the name, so `rahman` finds `Rahman`. `:exact` matches case and whole value, so it finds none ([Part 8](../search/#string-search-in-detail)).

   </details>

## Sources

- HL7 FHIR R4, *RESTful API* ([hl7.org/fhir/R4/http.html](https://hl7.org/fhir/R4/http.html)); curl and jq manuals.
- Run against HAPI FHIR 9.0.0 (`hapiproject/hapi:v9.0.0-1`) with `labs/lab_a.sh`, December 2026.
