#!/bin/sh
# Checks the answers to "Things to try" in the FHIR guide's parts on the REST API, search and transactions.
#   sh try/exercises.sh [FHIR base URL]      (from examples/fhir; run try/rest.sh first)
set -e
B=${1:-http://localhost:8080/fhir}
H='Content-Type: application/fhir+json'
fail=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1: $2"; else echo "FAIL $1: got $2, expected $3"; fail=1; fi; }

# As after the REST API part's "Run it": a patient created, then updated once
ID=$(curl -s -o /dev/null -D - -X POST "$B/Patient" -H "$H" -d '{"resourceType":"Patient","name":[{"family":"Try"}]}' \
  | sed -n 's|^[Ll]ocation: .*/Patient/\([^/]*\)/.*|\1|p')
curl -s -o /dev/null -X PUT "$B/Patient/$ID" -H "$H" -H 'If-Match: W/"1"' \
  -d "{\"resourceType\":\"Patient\",\"id\":\"$ID\",\"name\":[{\"family\":\"Try\",\"given\":[\"Again\"]}]}"
check "The REST API, 1: delete" "$(curl -s -o /dev/null -w '%{http_code}' -X DELETE "$B/Patient/$ID")" 200
check "The REST API, 1: read after delete" "$(curl -s -o /dev/null -w '%{http_code}' "$B/Patient/$ID")" 410
check "The REST API, 1: history keeps the created and updated versions, and the delete" "$(curl -s "$B/Patient/$ID/_history" | python3 -c "import json,sys; print(json.load(sys.stdin)['total'])")" 3

check "The REST API, 2: a misspelled element is dropped, not refused" "$(curl -s -X POST "$B/Patient" -H "$H" -d '{"resourceType":"Patient","birthdate":"1988-04-12"}' \
  | python3 -c "import json,sys; p=json.load(sys.stdin); print(p['resourceType'], 'birthDate' in p, 'birthdate' in p)")" "Patient False False"

# safety-ok: checks the search modes in an exercise on search syntax; no reading is shown
Q="$B/Observation?subject:Patient.identifier=http://example.org/national-id|1988123456789&_include=Observation:subject&_count=1"
check "Search, 2: _include adds the patient with search mode include" "$(curl -s -H 'Cache-Control: no-cache' "$Q" \
  | python3 -c "import json,sys; print(sorted({(e['resource']['resourceType'], e['search']['mode']) for e in json.load(sys.stdin)['entry']}))")" \
  "[('Observation', 'match'), ('Patient', 'include')]"

python3 - <<'P'
import json
b = json.load(open("transaction-bundle.json"))
obs = b["entry"][1]
obs["resource"]["identifier"] = [{"system": "http://example.org/clinic/observation", "value": "bp-2026-11-03-0930"}]
obs["request"]["ifNoneExist"] = "identifier=http://example.org/clinic/observation|bp-2026-11-03-0930"
json.dump(b, open("/tmp/tx-once.json", "w"), indent=2)
P
curl -s -X POST "$B" -H "$H" --data @/tmp/tx-once.json > /dev/null
check "Transactions, 1: with an identifier and ifNoneExist, a resend creates nothing" "$(curl -s -X POST "$B" -H "$H" --data @/tmp/tx-once.json \
  | python3 -c "import json,sys; print([e['response']['status'] for e in json.load(sys.stdin)['entry']])")" "['200 OK', '200 OK']"

python3 - <<'P'
import json
for kind, number in (("transaction", "1999000000001"), ("batch", "1999000000002")):
    b = json.load(open("transaction-bundle.json"))
    b["type"] = kind
    b["entry"][0]["resource"]["identifier"][0]["value"] = number
    b["entry"][0]["request"]["ifNoneExist"] = f"identifier=http://example.org/national-id|{number}"
    b["entry"][1]["resource"]["subject"] = {"reference": "Patient/does-not-exist"}
    json.dump(b, open(f"/tmp/tx-broken-{kind}.json", "w"), indent=2)
P
check "Transactions, 2: one entry that cannot be processed fails the whole transaction" \
  "$(curl -s -o /dev/null -w '%{http_code}' -X POST "$B" -H "$H" --data @/tmp/tx-broken-transaction.json)" 400
check "Transactions, 2: and the valid patient in it is not stored" "$(curl -s -H 'Cache-Control: no-cache' "$B/Patient?identifier=http://example.org/national-id|1999000000001&_summary=count" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['total'])")" 0
check "Transactions, 2: as a batch, each entry answers for itself" "$(curl -s -X POST "$B" -H "$H" --data @/tmp/tx-broken-batch.json \
  | python3 -c "import json,sys; print([e['response']['status'][0] + 'xx' for e in json.load(sys.stdin)['entry']])")" "['2xx', '4xx']"
check "Transactions, 2: and the batch's patient is stored" "$(curl -s -H 'Cache-Control: no-cache' "$B/Patient?identifier=http://example.org/national-id|1999000000002&_summary=count" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['total'])")" 1
exit $fail
