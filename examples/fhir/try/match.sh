#!/bin/sh
# Patient matching in the FHIR guide's "Beyond basic REST": HAPI's $mdm-match on the HIE guide's client
# registry (the only server in the workbench with matching switched on).
#   docker compose --profile hie up -d --no-deps client-registry     (from workbench/)
#   sh try/match.sh [registry base URL, default http://localhost:8084/fhir]
set -e
CR=${1:-http://localhost:8084/fhir}
H='Content-Type: application/fhir+json'
SID=https://healthdataguides.com/ig/fhir-guide/sid/try-match
fail=0

# Two registered patients, created only if they are not there yet. Nothing else uses them.
for p in "TM-1|Halima|Khatun|female|1932-01-15" "TM-2|Habib|Khatun|male|1932-01-15"; do
  IFS='|' read -r id given family gender born <<END
$p
END
  curl -s -o /dev/null -X POST "$CR/Patient" -H "$H" -H "If-None-Exist: identifier=$SID|$id" -d "{\"resourceType\":\"Patient\",
    \"active\":true,\"identifier\":[{\"system\":\"$SID\",\"value\":\"$id\"}],\"name\":[{\"family\":\"$family\",\"given\":[\"$given\"]}],
    \"gender\":\"$gender\",\"birthDate\":\"$born\"}"
done
sleep 5    # MDM links new patients in the background

# Who is this? A clerk typed the name differently.
curl -s -X POST "$CR/\$mdm-match" -H "$H" -d '{"resourceType": "Parameters", "parameter": [
    {"name": "resourceType", "valueString": "Patient"},
    {"name": "resource", "resource": {"resourceType": "Patient", "name": [{"family": "Khatoon", "given": ["Halimah"]}],
                                      "gender": "female", "birthDate": "1932-01-15"}}]}' > /tmp/match.json
python3 - <<'P'
import json
for e in json.load(open("/tmp/match.json")).get("entry", []):
    r, s = e["resource"], e["search"]
    grade = next(x["valueCode"] for x in s["extension"] if x["url"].endswith("match-grade"))
    golden = any(t.get("code") == "GOLDEN_RECORD" for t in r.get("meta", {}).get("tag", []))
    print(f"{r['name'][0]['given'][0]} {r['name'][0]['family']}  score {s['score']:.2f}  {grade}  {'golden record' if golden else 'source record'}")
P
python3 -c "
import json, sys
found = {(e['resource']['name'][0]['given'][0], next(x['valueCode'] for x in e['search']['extension'] if x['url'].endswith('match-grade'))) for e in json.load(open('/tmp/match.json')).get('entry', [])}
ok = found == {('Halima', 'certain')}
print('ok   Halima, and not Habib, is a certain match' if ok else f'FAIL got {found}')
sys.exit(0 if ok else 1)"
