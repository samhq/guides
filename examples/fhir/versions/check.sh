#!/bin/sh
# An exercise of the FHIR guide's "Versions in practice": the same MedicationStatement in R4 and in R5, validated as each version.
#   sh versions/check.sh       (from examples/fhir; needs `validator` and internet access)
cd "$(dirname "$0")"
fail=0
result() { validator "$1" -version "$2" 2>&1 | grep -E '^\*FAILURE\*|^Success' ; }
expect() { case "$2" in *"$3"*) echo "ok   $1: $2";; *) echo "FAIL $1: $2"; fail=1;; esac; }
expect "the R4 resource is valid R4" "$(result medicationstatement-r4.json 4.0.1)" "Success: 0 errors"
expect "the R4 resource is not valid R5" "$(result medicationstatement-r4.json 5.0)" "*FAILURE*: 6 errors"
expect "the hand-converted R5 resource is valid R5" "$(result medicationstatement-r5.json 5.0)" "Success: 0 errors"
exit $fail
