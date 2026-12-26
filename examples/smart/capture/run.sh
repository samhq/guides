#!/bin/bash
# Data capture to decision (WHO SMART Guidelines guide, Part 9, "Trying it").
# Runs WHO's extraction map IMMZ.D1.QRToBundle on WHO's example measles QuestionnaireResponse with
# the FHIR validator, then the same response with the dose-type answer's display removed, and
# feeds both results to the measles decision. Needs the package from ../capstone/fetch.mjs and the
# validator: in the workbench the `validator` command; elsewhere set VALIDATOR, for example
# VALIDATOR="java -jar /path/to/validator_cli.jar". Writes into out/, which git ignores.
set -euo pipefail
cd "$(dirname "$0")"
VALIDATOR=${VALIDATOR:-validator}
PKG=../capstone/who/package.tgz
EXAMPLE=../capstone/who/package/example/QuestionnaireResponse-Example.IMMZ.D1.QuestionnaireResponse.Measles.json
MAP=http://smart.who.int/immunizations/StructureMap/IMMZ.D1.QRToBundle
mkdir -p out
cp "$EXAMPLE" out/response.json
# The same response, with the display of the "Type of dose" answer removed.
python3 - <<'P'
import json
qr = json.load(open("out/response.json"))
for item in qr["item"]:
    if item["linkId"] == "typeOfDose":
        item["answer"][0]["valueCoding"].pop("display")
json.dump(qr, open("out/response-no-display.json", "w"), indent=2)
P
for name in response response-no-display; do
  echo "transforming out/$name.json"
  $VALIDATOR transform "$MAP" "out/$name.json" -version 4.0.1 -ig "$PKG" -output "out/$name-bundle.json" > "out/$name.log" 2>&1 \
    || { tail -20 "out/$name.log"; exit 1; }
done
node check.mjs
