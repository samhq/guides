#!/bin/sh
# Running HAPI for real, in the FHIR guide's "Running your own server": a search parameter of your own, reindexing,
# the search cache, and erasing a resource for good. The commands the page shows, with checks.
#   sh server/admin.sh [FHIR base URL]      (from examples/fhir)
B=${1:-http://localhost:8080/fhir}
H='Content-Type: application/fhir+json'
fail=0
expect() { if [ "$2" = "$3" ]; then echo "ok   $1: $2"; else echo "FAIL $1: got $2, expected $3"; fail=1; fi; }
count() { curl -s -H 'Cache-Control: no-cache' "$B/$1&_summary=count" | python3 -c "import json,sys; print(json.load(sys.stdin).get('total', 'error'))"; }

echo "== A search parameter of your own"
curl -s -o /dev/null -X DELETE "$B/SearchParameter/preferred-script"      # start clean
curl -s -o /dev/null -X POST "$B/Patient" -H "$H" -d '{"resourceType":"Patient","name":[{"family":"Akter","given":["Rina"]}],
  "extension":[{"url":"https://healthdataguides.com/ig/clinic/StructureDefinition/preferred-script","valueCode":"Beng"}]}'
expect "before: the server does not know the parameter" "$(curl -s -o /dev/null -w '%{http_code}' "$B/Patient?preferred-script=Beng")" 400
expect "store the SearchParameter" "$(curl -s -o /dev/null -w '%{http_code}' -X PUT "$B/SearchParameter/preferred-script" -H "$H" \
  --data @server/searchparameter-preferred-script.json)" 201
# HAPI knows the new parameter at once; the patient stored before it is found after the reindex HAPI schedules.
waited=0
until [ "$(count 'Patient?preferred-script=Beng')" -ge 1 ] 2>/dev/null || [ $waited -ge 300 ]; do sleep 5; waited=$((waited+5)); done
expect "within a few minutes the patients already stored are found, with no reindex by hand" \
  "$(count 'Patient?preferred-script=Beng' | sed 's/^[1-9][0-9]*$/found/')" found
expect "\$reindex, to run it by hand, is accepted as a background job" "$(curl -s -X POST "$B/\$reindex" -H "$H" \
  -d '{"resourceType":"Parameters","parameter":[{"name":"url","valueString":"Patient?"}]}' \
  | grep -c 'job has been accepted')" 1

echo "== The search cache"
N=cache-$(date +%s)
curl -s "$B/Patient?family=$N&_summary=count" > /dev/null                 # an empty answer, now cached
curl -s -o /dev/null -X POST "$B/Patient" -H "$H" -d "{\"resourceType\":\"Patient\",\"name\":[{\"family\":\"$N\"}]}"
expect "the same search again, within a minute: the cached answer" \
  "$(curl -s "$B/Patient?family=$N&_summary=count" | python3 -c "import json,sys; print(json.load(sys.stdin)['total'])")" 0
expect "with Cache-Control: no-cache: the new patient" "$(count "Patient?family=$N")" 1

echo "== Erasing for good"
ID=$(curl -s -o /dev/null -D - -X POST "$B/Patient" -H "$H" -d '{"resourceType":"Patient","name":[{"family":"Erase","given":["Me"]}]}' \
  | sed -n 's|^[Ll]ocation: .*/Patient/\([^/]*\)/.*|\1|p')
curl -s -o /dev/null -X DELETE "$B/Patient/$ID"
expect "after a delete, the history still has both versions" "$(curl -s "$B/Patient/$ID/_history" | python3 -c "import json,sys; print(json.load(sys.stdin)['total'])")" 2
expect "\$expunge removes them" "$(curl -s -X POST "$B/Patient/$ID/\$expunge" -H "$H" -d '{"resourceType":"Parameters","parameter":[
  {"name":"expungeDeletedResources","valueBoolean":true},{"name":"expungePreviousVersions","valueBoolean":true}]}' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['parameter'][0]['valueInteger'])")" 2
expect "afterwards the server has never heard of it" "$(curl -s -o /dev/null -w '%{http_code}' "$B/Patient/$ID/_history")" 404
exit $fail
