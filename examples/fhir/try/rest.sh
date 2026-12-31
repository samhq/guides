#!/bin/sh
# The "Run it" steps of the FHIR guide's parts on the REST API, search and transactions, as the pages show them.
# Run from examples/fhir against an empty or busy local server: every step makes its own data.
#   sh try/rest.sh [FHIR base URL, default http://localhost:8080/fhir]
set -e
B=${1:-http://localhost:8080/fhir}
H='Content-Type: application/fhir+json'

echo "== The REST API: create, read, update"
# Create a patient. The server answers 201 Created and says where it put it, in Location;
# -D - prints the response headers, and sed takes the id out of the Location header.
ID=$(curl -s -o /dev/null -D - -X POST "$B/Patient" -H "$H" \
  -d '{"resourceType":"Patient","name":[{"family":"Rahman","given":["Amina"]}],"birthDate":"1988-04-12"}' \
  | sed -n 's|^[Ll]ocation: .*/Patient/\([^/]*\)/.*|\1|p')
echo "created Patient/$ID"
curl -s "$B/Patient/$ID" | python3 -c "import json,sys; p=json.load(sys.stdin); print('read it back: version', p['meta']['versionId'], p['name'][0]['given'])"
# Update it, saying which version you read: version 1
curl -s -o /dev/null -w "update with If-Match W/\"1\": %{http_code}\n" -X PUT "$B/Patient/$ID" -H "$H" -H 'If-Match: W/"1"' \
  -d "{\"resourceType\":\"Patient\",\"id\":\"$ID\",\"name\":[{\"family\":\"Rahman\",\"given\":[\"Amina\",\"Begum\"]}],\"birthDate\":\"1988-04-12\"}"
# The same update again, still claiming version 1: someone (you) changed it in between
curl -s -o /dev/null -w "update with If-Match W/\"1\" again: %{http_code}\n" -X PUT "$B/Patient/$ID" -H "$H" -H 'If-Match: W/"1"' \
  -d "{\"resourceType\":\"Patient\",\"id\":\"$ID\",\"name\":[{\"family\":\"Rahman\",\"given\":[\"Amina\"]}],\"birthDate\":\"1988-04-12\"}"

echo "== The REST API: conditional create, twice"
N=try-$(date +%s)-$$
for attempt in first second; do
  curl -s -i -X POST "$B/Patient" -H "$H" -H "If-None-Exist: identifier=http://example.org/national-id|$N" \
    -d "{\"resourceType\":\"Patient\",\"identifier\":[{\"system\":\"http://example.org/national-id\",\"value\":\"$N\"}]}" \
    | grep -i -E '^HTTP|^content-length' | tr -d '\r' | paste -sd ' ' | sed "s/^/$attempt: /"
done

echo "== Search"
curl -s "$B/Patient?identifier=http://example.org/national-id|$N&_summary=count" -H 'Cache-Control: no-cache' \
  | python3 -c "import json,sys; print('patients with that identifier:', json.load(sys.stdin)['total'])"
curl -s -o /dev/null -w "a misspelled parameter (familly): %{http_code}\n" "$B/Patient?familly=Rahman"
curl -s "$B/Patient?familly=Rahman" | python3 -c "import json,sys; print(json.load(sys.stdin)['issue'][0]['diagnostics'][:80])"

echo "== Transactions: post the transaction Bundle twice"
for attempt in first second; do
  curl -s -X POST "$B" -H "$H" --data @transaction-bundle.json \
    | python3 -c "import json,sys; print('$attempt:', [e['response']['status'] for e in json.load(sys.stdin)['entry']])"
done
