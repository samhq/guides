"""Make a copy of the synthetic data with known faults, to test the quality checks (Part 7).

    python3 make_faulty.py

Synthea's records are cleaner than real ones. This copies data/synthea to data/faulty and
adds the kinds of fault real health data has, each a known number of times, with a fixed
random seed. It also gives every immunization a `recorded` date, as a reporting system
would, so that timeliness can be measured; most are recorded within two days, some late.

Faults added (children unless noted):
  resent_month    every immunization for Essex County in March 2026 sent twice, the copies with new ids
  no_birth_date   15 patients without a birth date
  unknown_city    20 patients whose city is misspelled
  before_birth     5 measles doses dated a year before the child was born
  missing_month   every immunization for Worcester County in July 2026 removed (a batch never sent)
  late            about 1 in 10 immunizations recorded 31 to 120 days after it was given
  implausible_bp  10 blood pressure readings in adults: 6 with an extra digit, 4 with the numbers swapped
"""
import copy
import json
import random
import shutil
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import viewrun

HERE = Path(__file__).resolve().parent
SRC = HERE / "data" / "synthea"
DST = HERE / "data" / "faulty"
MEASLES = {"03", "04", "05", "94"}


def load(line):
    """A resource from one NDJSON line, with decimals exactly as written, not as floats."""
    return json.loads(line, parse_float=Decimal)


def read(path):
    return sorted((load(line) for line in open(path)), key=lambda r: r["id"])


def write(path, resources):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in resources:
            f.write(viewrun.dumps(r) + "\n")


def main():
    rnd = random.Random(7)
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC / "adults", DST / "adults")

    patients = read(SRC / "children/fhir/Patient.ndjson")
    imms = read(SRC / "children/fhir/Immunization.ndjson")
    city_of = {p["id"]: p["address"][0]["city"] for p in patients}
    birth_of = {p["id"]: p["birthDate"] for p in patients}

    # Patients: missing birth dates and misspelled cities.
    for p in rnd.sample(patients, 15):
        del p["birthDate"]
    for p in rnd.sample([p for p in patients if "birthDate" in p], 20):
        city = p["address"][0]["city"]
        p["address"][0]["city"] = city[:-1] if len(city) > 4 else city + "e"

    county_of = {line.split(",")[0]: line.split(",")[1] for line in open(HERE / "geography.csv")}

    def district_month(i):
        city = city_of[i["patient"]["reference"].split("/")[-1]]
        return county_of.get(city), i["occurrenceDateTime"][:7]

    # A district-month that never arrived: Worcester County, July 2026.
    imms = [i for i in imms if district_month(i) != ("Worcester County", "2026-07")]

    # Doses dated before birth.
    measles = [i for i in imms if i["vaccineCode"]["coding"][0]["code"] in MEASLES]
    for i in rnd.sample(measles, 5):
        born = birth_of[i["patient"]["reference"].split("/")[-1]]
        i["occurrenceDateTime"] = f"{int(born[:4]) - 1}{born[4:]}T10:00:00+00:00"

    # Recorded dates: mostly within two days, about 1 in 10 late.
    for i in imms:
        given = datetime.fromisoformat(i["occurrenceDateTime"])
        late = rnd.random() < 0.1
        delay = timedelta(days=rnd.randint(31, 120) if late else rnd.randint(0, 2), hours=rnd.randint(0, 8))
        i["recorded"] = (given + delay).isoformat()

    # A batch sent twice: Essex County, March 2026. The copies get new ids, as they would
    # if a second system re-sent them.
    dups = []
    for i in imms:
        if district_month(i) == ("Essex County", "2026-03"):
            d = copy.deepcopy(i)
            d["id"] = "resent-" + i["id"]
            dups.append(d)
    imms += dups

    write(DST / "children/fhir/Patient.ndjson", patients)
    write(DST / "children/fhir/Immunization.ndjson", imms)

    # Adults: implausible blood pressure readings.
    obs_path = DST / "adults/fhir/Observation.ndjson"
    obs = [load(line) for line in open(obs_path)]
    bp = sorted((o for o in obs if o["code"]["coding"][0]["code"] == "85354-9"), key=lambda o: o["id"])
    chosen = rnd.sample(bp, 10)
    for k, o in enumerate(chosen):
        comps = {c["code"]["coding"][0]["code"]: c for c in o["component"]}
        s, d = comps["8480-6"]["valueQuantity"], comps["8462-4"]["valueQuantity"]
        if k < 6:
            s["value"] = s["value"] * 10          # 128 typed as 1280
        else:
            s["value"], d["value"] = d["value"], s["value"]
    write(obs_path, obs)

    print(f"wrote {DST}: {len(patients)} patients, {len(imms)} immunizations ({len(dups)} duplicates), "
          f"{len(chosen)} implausible blood pressure readings")


if __name__ == "__main__":
    main()
