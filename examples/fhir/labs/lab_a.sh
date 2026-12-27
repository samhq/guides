#!/usr/bin/env bash
# Lab A from the FHIR guide ("Hands-on labs: curl"): every step, run against a FHIR server, with checks.
#
#   bash labs/lab_a.sh [base URL, default http://localhost:8080/fhir]
#
# Needs curl and jq. Run it on your own server ("Running your own server"), not a public one.
set -euo pipefail
BASE=${1:-http://localhost:8080/fhir}
JSON='Content-Type: application/fhir+json'
ACCEPT='Accept: application/fhir+json'
ID_SYSTEM=http://example.org/yourname/id
HERE=$(cd "$(dirname "$0")" && pwd)
fail=0
check() {  # check NAME EXPECTED ACTUAL
  if [ "$2" = "$3" ]; then echo "ok   $1: $3"; else echo "FAIL $1: expected $2, got $3"; fail=1; fi
}

# A0. Start clean: the checks below count results, so remove the Amina Rahman patients and
# the transaction's patient that earlier runs (of this lab or Lab B) left, with the resources
# that refer to them. HAPI reuses identical searches for a minute; no-cache asks for fresh ones.
FRESH='Cache-Control: no-cache'
for search in "family=rahman&given=amina" "identifier=http://example.org/national-id|1988123456789"; do
  for id in $(curl -s -H "$ACCEPT" -H "$FRESH" "$BASE/Patient?$search&_count=100&_elements=id" | jq -r '.entry[]?.resource.id'); do
    for type in Observation Condition Encounter MedicationStatement MedicationDispense MedicationRequest; do
      for rid in $(curl -s -H "$ACCEPT" -H "$FRESH" "$BASE/$type?subject=Patient/$id&_count=200&_elements=id" | jq -r '.entry[]?.resource.id'); do
        curl -s -o /dev/null -X DELETE "$BASE/$type/$rid"
      done
    done
    curl -s -o /dev/null -X DELETE "$BASE/Patient/$id"
  done
done

# A1. Capabilities
check "A1 fhirVersion" 4.0.1 "$(curl -s -H "$ACCEPT" "$BASE/metadata" | jq -r .fhirVersion)"

# A2. Create a patient
out=$(curl -s -D /tmp/lab_a_headers -X POST "$BASE/Patient" -H "$JSON" -H "$ACCEPT" \
  -H 'Prefer: return=representation' \
  -d '{
    "resourceType": "Patient",
    "identifier": [{ "system": "http://example.org/yourname/id", "value": "P-0001" }],
    "name": [{ "family": "Rahman", "given": ["Amina"] }],
    "gender": "female",
    "birthDate": "1988-04-12"
  }')
PID=$(echo "$out" | jq -r .id)
check "A2 create returns 201" 201 "$(head -1 /tmp/lab_a_headers | cut -d' ' -f2)"
grep -qi '^location:' /tmp/lab_a_headers && echo "ok   A2 Location header present"

# A3. Read it back
check "A3 read" "Rahman" "$(curl -s -H "$ACCEPT" "$BASE/Patient/$PID" | jq -r '.name[0].family')"

# A4. Search by name and by identifier
check "A4 search by name" 1 "$(curl -s -H "$ACCEPT" -H "$FRESH" "$BASE/Patient?family=rahman&given=amina&_count=5" | jq '.entry | length')"
check "A4 search by identifier" "$PID" \
  "$(curl -s -H "$ACCEPT" -H "$FRESH" "$BASE/Patient?identifier=$ID_SYSTEM|P-0001" | jq -r '.entry[0].resource.id')"

# A5. Add an HbA1c result
code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$BASE/Observation" -H "$JSON" -H "$ACCEPT" -d "{
  \"resourceType\": \"Observation\",
  \"status\": \"final\",
  \"category\": [{ \"coding\": [{ \"system\": \"http://terminology.hl7.org/CodeSystem/observation-category\", \"code\": \"laboratory\" }] }],
  \"code\": { \"coding\": [{ \"system\": \"http://loinc.org\", \"code\": \"4548-4\", \"display\": \"Hemoglobin A1c/Hemoglobin.total in Blood\" }] },
  \"subject\": { \"reference\": \"Patient/$PID\" },
  \"effectiveDateTime\": \"2026-11-03T09:30:00+06:00\",
  \"valueQuantity\": { \"value\": 7.2, \"unit\": \"%\", \"system\": \"http://unitsofmeasure.org\", \"code\": \"%\" }
}")
check "A5 create observation" 201 "$code"

# A6. Search observations with the patient included
modes=$(curl -s -H "$ACCEPT" "$BASE/Observation?subject=Patient/$PID&code=http://loinc.org|4548-4&status=final,amended,corrected&_include=Observation:subject" \
  | jq -r '[.entry[].search.mode] | sort | join(",")')
check "A6 one match and one include" "include,match" "$modes"

# A7. Update safely with If-Match
check "A7 version before update" 'W/"1"' "$(curl -s -I -H "$ACCEPT" "$BASE/Patient/$PID" | grep -i '^etag' | cut -d' ' -f2 | tr -d '\r')"
update() {
  curl -s -o /dev/null -w '%{http_code}' -X PUT "$BASE/Patient/$PID" -H "$JSON" -H "$ACCEPT" -H 'If-Match: W/"1"' -d "{
  \"resourceType\": \"Patient\", \"id\": \"$PID\",
  \"identifier\": [{ \"system\": \"http://example.org/yourname/id\", \"value\": \"P-0001\" }],
  \"name\": [{ \"family\": \"Rahman\", \"given\": [\"Amina\"] }],
  \"gender\": \"female\", \"birthDate\": \"1988-04-12\",
  \"telecom\": [{ \"system\": \"phone\", \"value\": \"+8801700000000\" }]
}"
}
check "A7 update with the current version" 200 "$(update)"
second=$(update)
case "$second" in 409|412) echo "ok   A7 update with an old version is refused: $second";;
  *) echo "FAIL A7 update with an old version: got $second"; fail=1;; esac

# A8. History
check "A8 two versions in the history" 2 "$(curl -s -H "$ACCEPT" "$BASE/Patient/$PID/_history" | jq '.entry | length')"

# A9. A transaction, twice
r1=$(curl -s -X POST "$BASE" -H "$JSON" -H "$ACCEPT" --data @"$HERE/../transaction-bundle.json")
r2=$(curl -s -X POST "$BASE" -H "$JSON" -H "$ACCEPT" --data @"$HERE/../transaction-bundle.json")
check "A9 first time: patient and observation created" "201 Created,201 Created" "$(echo "$r1" | jq -r '[.entry[].response.status] | join(",")')"
check "A9 second time: patient found, observation created again" "200 OK,201 Created" "$(echo "$r2" | jq -r '[.entry[].response.status] | join(",")')"

# A10. Everything for the patient
check "A10 \$everything: the patient and the observation" "Observation,Patient" \
  "$(curl -s -H "$ACCEPT" "$BASE/Patient/$PID/\$everything" | jq -r '[.entry[].resource.resourceType] | unique | join(",")')"

# A11. Clean up
# safety-ok: clean-up deletes every reading of the test patient, whatever its status
curl -s -o /dev/null -X DELETE "$BASE/Observation?subject=Patient/$PID"
curl -s -o /dev/null -X DELETE "$BASE/Patient/$PID"
check "A11 deleted patient is gone" 410 "$(curl -s -o /dev/null -w '%{http_code}' -H "$ACCEPT" "$BASE/Patient/$PID")"
TX='http://example.org/national-id|1988123456789'
# safety-ok: clean-up must find every reading, whatever its status
for id in $(curl -s -H "$ACCEPT" -H "Cache-Control: no-cache" "$BASE/Observation?subject:Patient.identifier=$TX&_elements=id" | jq -r '.entry[]?.resource.id'); do
  curl -s -o /dev/null -X DELETE "$BASE/Observation/$id"
done
curl -s -o /dev/null -X DELETE "$BASE/Patient?identifier=$TX"
check "A11 the transaction's patient is gone too" 0 "$(curl -s -H "$ACCEPT" -H "$FRESH" "$BASE/Patient?identifier=http://example.org/national-id|1988123456789&_summary=count" | jq '.total')"

exit $fail
