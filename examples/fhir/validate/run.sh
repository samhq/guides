#!/bin/sh
# The validator commands from the FHIR guide's "Validation and FHIRPath", with their expected results.
#   sh validate/run.sh         (from examples/fhir; needs the HL7 validator as `validator`,
#                               as in the workbench, and internet access for packages)
cd "$(dirname "$0")"
fail=0
expect() {  # expect DESCRIPTION PATTERN -- command...
  name=$1; pattern=$2; shift 3
  full=$("$@" 2>&1)
  out=$(echo "$full" | sed -n '/^\*FAILURE\*\|^Success/,/^Done/p')
  if echo "$out" | grep -q "$pattern"; then echo "ok   $name"; return; fi
  echo "FAIL $name"; fail=1
  # No verdict at all usually means a server could not be reached: show the validator's errors and
  # its last lines, so the error is visible (and CI's hl7-retry can recognise a network error and
  # try again). A Java error's own line comes before its stack frames, so the last lines alone may
  # not include it.
  if [ -n "$out" ]; then echo "$out"; else
    echo "(no verdict; the validator's errors:)"
    echo "$full" | grep -E 'Exception|Error|Caused by' | grep -vE '^[[:space:]]+at ' | tail -10
    echo "(and its last lines:)"; echo "$full" | tail -15
  fi
}
expect "base R4: the example URL is an error" "Example URLs are not allowed in this context (http://example.org/national-id)" -- \
  validator amina.json -version 4.0.1
expect "base R4, example URLs allowed: success" "Success: 0 errors, 0 warnings" -- \
  validator amina.json -version 4.0.1 -allow-example-urls true
expect "the IPS Patient profile: success, with a note on the birthplace extension" "does not match any known slice" -- \
  validator amina.json -version 4.0.1 -allow-example-urls true \
    -ig hl7.fhir.uv.ips#2.0.1 -profile http://hl7.org/fhir/uv/ips/StructureDefinition/Patient-uv-ips
exit $fail
