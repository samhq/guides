"""Check that the clinical terminologies guide's requests still give the results its pages print.

    python3 check_pages.py           # requests to tx.fhir.org (or TX)
    python3 check_pages.py --hapi    # also the local HAPI FHIR server of Part 11 (http://localhost:8080/fhir)
    LIVE_CHECKS=1 python3 check_pages.py --hapi   # also compare counts, displays and versions from tx.fhir.org

Each check names the part it comes from. Exits 1 if any result differs from the page. The pages'
printed output blocks are checked by scripts/check-outputs.py; this script covers results the pages
state in words.
Standard library only; run from examples/terminology.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

import tx

HAPI = "http://localhost:8080/fhir"
SCT, LOINC, UCUM = "http://snomed.info/sct", "http://loinc.org", "http://unitsofmeasure.org"
failures = 0
# Counts, displays, statuses and versions on tx.fhir.org come from its current releases. They are compared
# only with LIVE_CHECKS=1 (the weekly live-outputs workflow); otherwise a check confirms that the request
# works and the answer has the expected shape, so that a release on the public server does not fail CI.
LIVE = os.environ.get("LIVE_CHECKS") == "1"


def rel(got, want):
    """A value from the server's current release: equal to the page's with LIVE_CHECKS=1, present otherwise."""
    return got == want if LIVE else got is not None and type(got) is type(want)


def call(base, path, params=None, body=None, method=None):
    url = f"{base}/{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method or ("POST" if body is not None else "GET"),
                                 headers={"Accept": "application/fhir+json", "Content-Type": "application/fhir+json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


def get(path, **params):
    return tx.parameters(call(tx.TX, path, params))


def total(ecl, **params):
    d = call(tx.TX, "ValueSet/$expand", {"url": f"{SCT}?fhir_vs=ecl/{ecl}", **params})
    return d.get("expansion", {}).get("total")


def one(part, name):
    """tx.parameters gives every value as a list, nested parts too: the first value of a name."""
    return (part.get(name) or [None])[0]


def prop(p, code):
    return next((one(x, "value") for x in p.get("property", []) if one(x, "code") == code), None)


def check(part, ok, text):
    global failures
    print(f"{'ok  ' if ok else 'FAIL'} {part:8} {text}")
    failures += not ok


def main():
    check("Part 1", get("CodeSystem/$validate-code", url=LOINC, code="8480-6", display="Systolic BP")["result"] == [False],
          "8480-6 with the display 'Systolic BP' is not valid")
    for ecl, n, part in [("<< 398254007", 8, "Part 4"), ("< 398254007", 7, "Part 4"), ("<! 398254007", 4, "Part 4"),
                         (">> 398254007", 20, "Part 4"), ("<< 836382004 AND << 1254676002", 4, "Part 4"),
                         ("< 404684003 : 246075003 = 52584002", 16, "Part 4"), ("<< 836382004", 11, "Part 4"),
                         ("< 787859002 : 127489000 = 120997001", 7, "Part 4"), ("< 787859002 : 127489000 = << 120997001", 11, "Part 4"),
                         ("<< 398254007 {{ +HISTORY-MIN }}", 14, "Part 4"), ('<< 398254007 {{ term = "sev" }}', 1, "Part 4"),
                         ("<< 46764007", 3, "Part 4")]:
        check(part, rel(total(ecl), n), f"{ecl} gives {n} concepts")
    isa = call(tx.TX, "ValueSet/$expand", {"url": f"{SCT}?fhir_vs=isa/398254007"}).get("expansion", {}).get("total")
    check("Part 4", rel(isa, 8), "isa/398254007 gives 8 concepts")
    d = call(tx.TX, "ValueSet/$expand", {"url": f"{SCT}?fhir_vs=ecl/<< 64572001", "filter": "measles", "count": 5})
    check("Part 4", rel(d["expansion"].get("total"), 22), "a search for measles among diseases finds 22")
    alt = get("ConceptMap/$translate", url=f"{SCT}?fhir_cm=900000000000530003", system=SCT, code="309794002", target=SCT)
    check("Part 4", bool(alt.get("match")) and rel(one(alt["match"][0], "equivalence"), "inexact"),
          "309794002 has an ALTERNATIVE association, equivalence inexact")
    check("Part 5", rel(prop(get("CodeSystem/$lookup", system=LOINC, code="101721-9", property="STATUS"), "STATUS"), "DEPRECATED"),
          "101721-9 has the status DEPRECATED")
    es = get("CodeSystem/$lookup", system=LOINC, code="8480-6", displayLanguage="es-MX")["display"][0]
    check("Part 5", es.startswith("Sistólica") if LIVE else bool(es),
          "8480-6 has a Mexican Spanish display")
    check("Part 6", get("CodeSystem/$validate-code", url="http://hl7.org/fhir/sid/icd-10", code="O141")["result"] == [False],
          "ICD-10 O141 without the dot is not valid")
    check("Part 6", rel(get("CodeSystem/$lookup", system="http://hl7.org/fhir/sid/icd-10", code="O11")["display"],
                        ["Pre-eclampsia superimposed on chronic hypertension"]), "ICD-10 O11 is pre-eclampsia superimposed on chronic hypertension")
    for unit, ok in [("mm[Hg]", True), ("mmHg", False), ("Cel", True), ("°C", False), ("Mg", True), ("[iU]/L", True), ("IU/L", False)]:
        check("Part 7", get("CodeSystem/$validate-code", url=UCUM, code=unit)["result"] == [ok], f"UCUM {unit} is {'valid' if ok else 'not valid'}")
    cvx = get("CodeSystem/$lookup", system="http://hl7.org/fhir/sid/cvx", code="05", property="*")
    check("Part 7", rel(prop(cvx, "vaccine-status"), "Inactive") and rel(prop(cvx, "inactive"), False),
          "CVX 05: vaccine-status Inactive, inactive false")
    unknown = get("CodeSystem/$validate-code", url="https://loinc.org", code="8480-6")
    check("Part 10", unknown["result"] == [False] and "x-caused-by-unknown-system" in unknown,
          "a wrong LOINC system URI gives x-caused-by-unknown-system")
    caps = call(tx.TX, "metadata", {"mode": "terminology"})
    loinc = next((c for c in caps.get("codeSystem", []) if c["uri"] == LOINC), {})
    versions = [v.get("code") for v in loinc.get("version", [])]
    check("Part 10", caps.get("resourceType") == "TerminologyCapabilities" and ("2.83" in versions if LIVE else bool(versions)),
          "metadata?mode=terminology lists LOINC 2.83")
    page = call(tx.TX, "ValueSet/$expand", {"url": f"{SCT}?fhir_vs=ecl/<< 836382004", "count": 5, "offset": 5})["expansion"]
    check("Part 10", rel(page.get("total"), 11) and len(page.get("contains", [])) == 5, "paging: total 11, a page of 5")

    if "--hapi" in sys.argv:
        cs = json.load(open("capstone/local/codesystem.json"))
        cm = json.load(open("capstone/local/conceptmap.json"))
        call(HAPI, "CodeSystem/riverside-clinic", body=cs, method="PUT")
        call(HAPI, "ConceptMap/riverside-clinic-to-standard", body=cm, method="PUT")
        t = tx.parameters(call(HAPI, "ConceptMap/$translate", {"url": cm["url"], "system": cs["url"], "code": "DX-PIH"}))
        check("Part 11", one(t["match"][0], "equivalence") == "narrower" and one(t["match"][0], "concept")["code"] == "48194001",
              "HAPI translates DX-PIH to 48194001, narrower")
        v = tx.parameters(call(HAPI, "CodeSystem/$validate-code", {"url": cs["url"], "code": "MX"}))
        check("Part 11", v["result"] == [False], "HAPI rejects the mistyped code MX")
        bn = json.loads(json.dumps(cs))
        next(c for c in bn["concept"] if c["code"] == "MR")["designation"] = [{"language": "bn", "value": "হাম-রুবেলা টিকা"}]
        call(HAPI, "CodeSystem/riverside-clinic", body=bn, method="PUT")
        lk = tx.parameters(call(HAPI, "CodeSystem/$lookup", {"system": cs["url"], "code": "MR", "displayLanguage": "bn"}))
        check("Part 11", lk["display"] == ["Measles-rubella vaccine"] and one(lk["designation"][0], "value") == "হাম-রুবেলা টিকা",
              "HAPI returns the Bangla designation but keeps the English display")
        call(HAPI, "CodeSystem/riverside-clinic", body=cs, method="PUT")
        found = call(HAPI, "CodeSystem", {"_elements": "url,version"})
        check("Part 11", LOINC not in [e["resource"].get("url") for e in found.get("entry", [])], "the local server holds no LOINC")

    print(f"\n{failures} check(s) failed" if failures else "\nThe pages' requests still give the printed results."
          if LIVE else "\nThe pages' requests work (release-dependent values compared only with LIVE_CHECKS=1).")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
