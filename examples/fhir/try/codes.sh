#!/bin/sh
# "Finding the right code" in the FHIR guide's terminology part: the commands on the page, run against
# tx.fhir.org (read-only lookups), with the codes the page chooses checked.
#   sh try/codes.sh
TX=https://tx.fhir.org/r4
A='Accept: application/fhir+json'
fail=0
expect() { if echo "$2" | grep -q "$3"; then echo "ok   $1"; else echo "FAIL $1"; echo "$2"; fail=1; fi; }
# tx.fhir.org now and then answers a search with no results for a minute. Say so in a way CI's
# hl7-retry recognises, so the check is tried again rather than failing on the server's hiccup.
empty() { [ -n "$1" ] || echo "EMPTY ANSWER FROM PUBLIC SERVER: $2 returned no results"; }

echo "== HbA1c: search LOINC"
out=$(curl -s "$TX/ValueSet/\$expand?url=http://loinc.org/vs&filter=hemoglobin%20a1c&count=6" -H "$A" \
  | jq -r '.expansion.contains[] | "\(.code)  \(.display)"')
echo "$out"; empty "$out" "the HbA1c search"
expect "4548-4 is among the results" "$out" "^4548-4  Hemoglobin A1c/Hemoglobin.total in Blood"

echo "== HbA1c: look at the one you picked"
out=$(curl -s "$TX/CodeSystem/\$lookup?system=http://loinc.org&code=4548-4" -H "$A" \
  | jq -r '.parameter[] | select(.name=="display" or (.name=="property" and (.part[0].valueCode | IN("CLASS","EXAMPLE_UCUM_UNITS","STATUS")))) | if .name=="display" then "display  \(.valueString)" else "\(.part[0].valueCode)  \(.part[1].valueString // .part[1].valueCoding.code)" end')
echo "$out"
expect "its unit is %" "$out" "EXAMPLE_UCUM_UNITS  %"

echo "== Type 2 diabetes: search SNOMED CT by name"
out=$(curl -s "$TX/ValueSet/\$expand?url=http://snomed.info/sct?fhir_vs&filter=type%202%20diabetes&count=6" -H "$A" \
  | jq -r '.expansion.contains[] | "\(.code)  \(.display)"')
echo "$out"; empty "$out" "the type 2 diabetes search"
expect "44054006 is among the results" "$out" "^44054006  Type 2 diabetes mellitus"

echo "== Body weight: search LOINC"
out=$(curl -s "$TX/ValueSet/\$expand?url=http://loinc.org/vs&filter=body%20weight&count=6" -H "$A" \
  | jq -r '.expansion.contains[] | "\(.code)  \(.display)"')
echo "$out"; empty "$out" "the body weight search"
expect "29463-7 is among the results" "$out" "^29463-7  Body weight"
exit $fail
