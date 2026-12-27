#!/bin/sh
# The StructureMap of the FHIR guide's forms part: turn a form's answers into an Observation with the HL7 validator's
# transform command, and check the result.     sh forms/map/run.sh    (from examples/fhir)
cd "$(dirname "$0")"
validator transform https://healthdataguides.com/ig/clinic/StructureMap/weight-from-form response.json \
  -version 4.0.1 -ig weight.map -output weight-observation.json > /dev/null 2>&1
python3 - <<'P'
import json, sys
from decimal import Decimal
o = json.load(open("weight-observation.json"), parse_float=Decimal)
ok = (o["resourceType"], o["code"]["coding"][0]["code"], o["subject"]["reference"], str(o["valueQuantity"]["value"]),
      o["valueQuantity"]["code"]) == ("Observation", "29463-7", "Patient/laila", "68.0", "kg")
print(("ok   " if ok else "FAIL ") + "the map made an Observation: body weight 68.0 kg for Patient/laila, at " + o.get("effectiveDateTime", "?"))
sys.exit(0 if ok else 1)
P
