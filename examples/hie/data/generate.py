"""Make the Northbrook district's synthetic patient records, with duplicates planted on purpose.

    python3 data/generate.py

About 2,000 imaginary people live in the district. Each is registered at one, two or three of
its facilities, and every registration was typed by a different clerk: names are spelled
differently, birth dates are wrong in the ways real ones are wrong, phone numbers change, and
only some records carry the national ID. A few people were registered twice at the same place.
Some pairs of different people look alike on purpose: twins, fathers and sons with the same name,
and namesakes.

Writes, under data/out/:
  records.csv     every registration, as the three facilities hold them (no hint of who is who)
  truth.csv       which person each registration belongs to: for measuring, never for matching
  patients/       one FHIR Patient per registration, as JSON, ready to send to the client registry

The same seed gives the same people every time. Nobody here is real; any likeness to a real
person, phone number or ID number is chance.
"""
from __future__ import annotations

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SEED = 20261223
PEOPLE = 2000
TODAY = date(2026, 12, 1)

# Identifier systems: the clinic's from the FHIR guide; the others belong to imaginary organisations.
CLINIC_NUMBER = "https://healthdataguides.com/ig/clinic/sid/clinic-number"
NATIONAL_ID = "https://nid.example/sid/national-id"
FACILITIES = {
    # code: (name, identifier system for its patients, prefix, digits, share of people registered there)
    "RIVERSIDE": ("Riverside Clinic", CLINIC_NUMBER, "CN-", 6, 0.55),
    "NORTHBROOK-DH": ("Northbrook District Hospital", "https://northbrook-dh.example/sid/mrn", "DH-", 5, 0.50),
    "SOUTHFIELD-GH": ("Southfield General Hospital", "https://southfield-gh.example/sid/mrn", "SG-", 5, 0.35),
}
ORG_SYSTEM = "https://healthdataguides.com/ig/clinic/sid/organization"

MALE = ["Abdul Karim", "Rafiqul", "Kamal", "Jamal", "Shahidul", "Aminul", "Mizanur", "Habibur", "Anwar",
        "Shafiqul", "Rakib", "Tanvir", "Sohel", "Babul", "Ripon", "Hasan", "Imran", "Arif", "Faruk", "Monir",
        "Sujon", "Shamim", "Alamgir", "Nazrul", "Jahangir", "Belal", "Masud", "Selim", "Ratan", "Sanjoy",
        "Bikash", "Gopal", "Pradip", "Subrata", "Abdur Rahim", "Kawsar", "Shakil", "Rubel", "Mamun", "Liton"]
FEMALE = ["Nasrin", "Farida", "Shirin", "Rokeya", "Salma", "Rahima", "Shahana", "Ayesha", "Fatema", "Jesmin",
          "Shapla", "Rina", "Mitu", "Laila", "Nasima", "Moni", "Taslima", "Sumi", "Ruma", "Parvin", "Mita",
          "Rupa", "Shikha", "Anjali", "Kalpana", "Sharmin", "Nazma", "Rehana", "Kulsum", "Hasina", "Morjina",
          "Tania", "Sabina", "Shilpi", "Bilkis", "Asma", "Sathi", "Lipi", "Popy", "Khadija"]
FAMILY_M = ["Islam", "Rahman", "Hossain", "Ahmed", "Ali", "Uddin", "Miah", "Sarker", "Chowdhury", "Haque",
            "Alam", "Sheikh", "Mondal", "Talukder", "Karim", "Molla", "Biswas", "Khan", "Bhuiyan", "Akand"]
FAMILY_F = ["Akter", "Begum", "Khatun", "Islam", "Rahman", "Sultana", "Parvin", "Yasmin", "Hossain", "Chowdhury"]
HINDU_M = {"Ratan", "Sanjoy", "Bikash", "Gopal", "Pradip", "Subrata"}
HINDU_F = {"Mita", "Rupa", "Shikha", "Anjali", "Kalpana"}
FAMILY_HINDU = ["Das", "Saha", "Roy", "Paul", "Ghosh", "Dey", "Sarker", "Biswas", "Mondal"]
VILLAGES = ["Kalibari", "Shantinagar", "Char Kamal", "Shibpur", "Madhupur", "Notun Para", "Boro Bazar",
            "Kashipur", "Rampur", "Dakshin Para", "Uttar Para", "Gopalpur", "Hatkhola", "Nayabari",
            "Purbo Char", "Kumarpara", "Dighirpar", "Bilpar", "Sonatola", "Moddho Para"]

# Romanised spellings of the same Bengali names: each list is one name, written as clerks write it.
VARIANTS = [
    ["Nasrin", "Nasreen", "Nasrin"], ["Akter", "Akhter", "Aktar", "Akhtar"], ["Hossain", "Hossen", "Hussain", "Hosain"],
    ["Rahman", "Rahaman", "Rohman"], ["Rafiqul", "Rafikul", "Rofiqul"], ["Shahidul", "Shohidul", "Sahidul"],
    ["Farida", "Fareeda", "Forida"], ["Shirin", "Sirin", "Shireen"], ["Rokeya", "Rokeia", "Rokaya"],
    ["Fatema", "Fatima", "Fatama"], ["Jesmin", "Jasmin", "Josmin", "Jasmine"], ["Parvin", "Parveen", "Perveen"],
    ["Taslima", "Toslima", "Taslema"], ["Chowdhury", "Choudhury", "Chowdhuri", "Chaudhury"], ["Haque", "Hoque", "Huq"],
    ["Uddin", "Udin", "Uddeen"], ["Miah", "Mia", "Mea"], ["Sarker", "Sarkar", "Sorkar"], ["Mondal", "Mandal", "Mondol"],
    ["Molla", "Mollah", "Mullah"], ["Begum", "Begam", "Begom"], ["Khatun", "Khatoon", "Khaton"], ["Ahmed", "Ahmad", "Ahammed"],
    ["Islam", "Eslam", "Islam"], ["Shafiqul", "Shafikul", "Sofiqul"], ["Mizanur", "Mijanur", "Mizanoor"],
    ["Habibur", "Hobibur", "Habibour"], ["Aminul", "Aminool", "Amenul"], ["Sohel", "Shohel", "Sohail"],
    ["Rahima", "Rohima", "Raheema"], ["Shahana", "Sahana", "Shahna"], ["Ayesha", "Aysha", "Aisha"],
    ["Salma", "Shalma", "Salmaa"], ["Sharmin", "Sarmin", "Sharmeen"], ["Nazma", "Najma", "Nazmah"],
    ["Rehana", "Rahana", "Reyhana"], ["Kulsum", "Kolsum", "Kulsoom"], ["Morjina", "Marjina", "Morjena"],
    ["Bilkis", "Bilqis", "Belkis"], ["Khadija", "Khodeja", "Khadiza"], ["Nasima", "Nasema", "Naseema"],
    ["Hasina", "Hasena", "Haseena"], ["Alamgir", "Alomgir", "Alamgeer"], ["Jahangir", "Jahangeer", "Jahongir"],
    ["Nazrul", "Najrul", "Nazrool"], ["Abdul", "Abdool", "Abdul"], ["Karim", "Kareem", "Korim"], ["Rahim", "Raheem", "Rohim"],
    ["Bhuiyan", "Bhuiya", "Bhuyan"], ["Talukder", "Talukdar", "Taluqdar"], ["Sultana", "Sultena", "Sultanaa"],
    ["Yasmin", "Yeasmin", "Yasmeen"], ["Sheikh", "Shekh", "Seikh"], ["Biswas", "Bishwas", "Biswash"],
    ["Kawsar", "Kausar", "Kowsar"], ["Shakil", "Sakil", "Shakeel"], ["Mamun", "Mamoon", "Mamun"],
]
VARIANT_OF = {}
for group in VARIANTS:
    for spelling in group:
        VARIANT_OF[spelling] = group

PREFIXES = ["Md.", "Mohammad", "Mohammed", "Muhammad", "Mohd."]
VILLAGE_TYPOS = {"Shantinagar": "Santinagar", "Char Kamal": "Charkamal", "Notun Para": "Natun Para",
                 "Dakshin Para": "Dokkhin Para", "Uttar Para": "Uttor Para", "Purbo Char": "Purba Char",
                 "Moddho Para": "Madhya Para", "Kumarpara": "Kumar Para", "Boro Bazar": "Bara Bazar"}


def person(rng: random.Random, pid: int, **fixed) -> dict:
    sex = fixed.get("sex") or rng.choice("FM")
    if sex == "M":
        given = fixed.get("given") or rng.choice(MALE)
        hindu = given in HINDU_M
        family = fixed.get("family") or rng.choice(FAMILY_HINDU if hindu else FAMILY_M)
        prefix = "" if hindu or " " in given else rng.choice(["Md.", "Md.", "", ""])
    else:
        given = fixed.get("given") or rng.choice(FEMALE)
        hindu = given in HINDU_F
        family = fixed.get("family") or rng.choice(FAMILY_HINDU if hindu else FAMILY_F)
        prefix = ""
    age_days = rng.randint(0, 85 * 365)
    birth = fixed.get("birth") or TODAY - timedelta(days=age_days)
    has_nid = (TODAY - birth).days >= 18 * 365 and rng.random() < 0.7
    return {
        "person_id": f"P{pid:05d}", "sex": sex, "prefix": fixed.get("prefix", prefix), "given": given,
        "family": family, "birth": birth, "village": fixed.get("village") or rng.choice(VILLAGES),
        "phone": fixed.get("phone") or phone(rng),
        "nid": fixed.get("nid", f"9{rng.randint(0, 999_999_999):09d}" if has_nid else ""),
    }


def phone(rng: random.Random) -> str:
    return f"01{rng.choice('3456789')}{rng.randint(0, 99_999_999):08d}"


def respell(rng: random.Random, word: str, chance: float) -> str:
    if word in VARIANT_OF and rng.random() < chance:
        return rng.choice(VARIANT_OF[word])
    return word


def registration(rng: random.Random, p: dict, facility: str, careful: bool = False) -> dict:
    """One clerk's record of a person: mostly right, wrong in the usual ways."""
    sloppy = 0.0 if careful else 1.0
    given = " ".join(respell(rng, w, 0.35 * sloppy) for w in p["given"].split())
    family = respell(rng, p["family"], 0.35 * sloppy)
    prefix = p["prefix"]
    hindu = p["given"] in HINDU_M | HINDU_F                    # "Md." belongs to Muslim names only
    if p["sex"] == "M" and not careful and rng.random() < 0.3 and not hindu:
        prefix = "" if prefix else rng.choice(PREFIXES)
    elif prefix and not careful and rng.random() < 0.3:
        prefix = rng.choice(PREFIXES)
    if p["sex"] == "F" and not careful and family in ("Akter", "Begum", "Khatun") and rng.random() < 0.08:
        family = rng.choice(["Begum", "Khatun", "Akter"])     # women's second names are often changed or swapped
    given_full = f"{prefix} {given}".strip()
    family_field = family
    if not careful and rng.random() < 0.1:                   # the whole name typed into one box
        given_full, family_field = f"{given_full} {family}", ""

    birth = p["birth"]
    roll = rng.random() * sloppy
    if roll > 0.70 and roll <= 0.75 and birth.day <= 12:
        birth = date(birth.year, birth.day, birth.month)      # day and month the wrong way round
    elif roll > 0.75 and roll <= 0.83:
        birth = date(birth.year, 1, 1)                        # only the year was known
    elif roll > 0.83 and roll <= 0.93:
        birth = date(max(1930, birth.year + rng.choice([-2, -1, 1, 2])), birth.month, min(birth.day, 28))  # age guessed
    elif roll > 0.93:
        birth = date(birth.year, birth.month, max(1, min(28, birth.day + rng.choice([-10, -1, 1, 10]))))  # mistyped day

    tel = p["phone"]
    roll = rng.random() * sloppy
    if roll > 0.9:
        tel = ""
    elif roll > 0.7:
        tel = phone(rng)                                      # a new number, or a relative's

    keeps_nid = {"RIVERSIDE": 0.5, "NORTHBROOK-DH": 0.85, "SOUTHFIELD-GH": 0.6}[facility]
    nid = p["nid"] if p["nid"] and (careful or rng.random() < keeps_nid) else ""
    if nid and not careful and rng.random() < 0.03:
        i = rng.randrange(10)
        nid = nid[:i] + str((int(nid[i]) + rng.randint(1, 9)) % 10) + nid[i + 1:]

    village = p["village"]
    roll = rng.random() * sloppy
    if roll > 0.95:
        village = rng.choice(VILLAGES)
    elif roll > 0.85:
        village = VILLAGE_TYPOS.get(village, village)

    return {"given": given_full, "family": family_field, "sex": p["sex"], "birth_date": birth.isoformat(),
            "phone": tel, "national_id": nid, "village": village}


def population(rng: random.Random) -> list[dict]:
    people: list[dict] = []
    nxt = lambda: len(people) + 1  # noqa: E731

    # The guide's patient. Her namesake, two years younger, lives in another village.
    nasrin = person(rng, nxt(), sex="F", given="Nasrin", family="Akter", birth=date(1994, 3, 12),
                    village="Kalibari", phone="01712345678", nid="9301457726")
    nasrin["hero"] = True
    people.append(nasrin)
    people.append(person(rng, nxt(), sex="F", given="Nasrin", family="Akter", birth=date(1996, 7, 2),
                         village="Shibpur", nid=""))

    for _ in range(15):                                       # twins: same family, birthday, home and phone
        a = person(rng, nxt())
        people.append(a)
        sex = rng.choice("FM")
        names = FEMALE if sex == "F" else MALE
        given = rng.choice([n for n in names if n != a["given"] and " " not in n])
        family = a["family"] if sex == a["sex"] else rng.choice(FAMILY_F if sex == "F" else FAMILY_M)
        hindu = a["given"] in HINDU_M | HINDU_F                # twins share a family's naming tradition
        same = sorted((HINDU_F if sex == "F" else HINDU_M) - {a["given"]}) if hindu else \
            [n for n in names if n not in HINDU_M | HINDU_F and n != a["given"] and " " not in n]
        if given not in same:
            given = same[names.index(given) % len(same)]
        if hindu:
            family = a["family"]
        people.append(person(rng, nxt(), sex=sex, given=given, family=family, birth=a["birth"],
                             village=a["village"], phone=a["phone"], prefix=a["prefix"] if sex == "M" else ""))
    for _ in range(10):                                       # fathers and sons with the same name
        son_birth = TODAY - timedelta(days=rng.randint(20 * 365, 40 * 365))
        son = person(rng, nxt(), sex="M", birth=son_birth)
        people.append(son)
        people.append(person(rng, nxt(), sex="M", given=son["given"], family=son["family"], prefix=son["prefix"],
                             birth=son_birth - timedelta(days=rng.randint(22 * 365, 32 * 365)),
                             village=son["village"], phone=son["phone"]))
    for _ in range(20):                                       # namesakes born the same year, elsewhere
        a = person(rng, nxt())
        people.append(a)
        others = [v for v in VILLAGES if v != a["village"]]
        people.append(person(rng, nxt(), sex=a["sex"], given=a["given"], family=a["family"], prefix=a["prefix"],
                             birth=date(a["birth"].year, rng.randint(1, 12), rng.randint(1, 28)),
                             village=rng.choice(others)))
    while len(people) < PEOPLE:
        people.append(person(rng, nxt()))
    return people


def main() -> None:
    rng = random.Random(SEED)
    people = population(rng)
    counters = {code: 0 for code in FACILITIES}
    numbers = {code: rng.sample(range(10 ** (spec[3] - 1), 10 ** spec[3]), 4000) for code, spec in FACILITIES.items()}
    numbers["NORTHBROOK-DH"] = [n for n in numbers["NORTHBROOK-DH"] if n != 80431]   # kept for Nasrin's record
    records, truth = [], []

    def register(p: dict, code: str, careful: bool = False) -> None:
        name, system, prefix, _digits, _share = FACILITIES[code]
        local = f"{prefix}{numbers[code][counters[code]]}"
        counters[code] += 1
        row = {"facility": code, "local_id": local, **registration(rng, p, code, careful)}
        records.append(row)
        truth.append({"facility": code, "local_id": local, "person_id": p["person_id"]})

    for p in people:
        if p.get("hero"):
            continue
        places = [code for code, spec in FACILITIES.items() if rng.random() < spec[4]] or [rng.choice(list(FACILITIES))]
        for code in places:
            register(p, code)
        if rng.random() < 0.04:                               # registered twice at the same place: a lost card
            register(p, rng.choice(places))

    # Nasrin Akter, written down exactly as the guide tells her story.
    hero = people[0]
    for code, given, family, nid in (("RIVERSIDE", "Nasrin", "Akter", ""), ("NORTHBROOK-DH", "Nasreen", "Akhter", hero["nid"])):
        name, system, prefix, _d, _s = FACILITIES[code]
        local = "CN-000512" if code == "RIVERSIDE" else "DH-80431"
        records.append({"facility": code, "local_id": local, "given": given, "family": family, "sex": "F",
                        "birth_date": hero["birth"].isoformat(), "phone": hero["phone"], "national_id": nid,
                        "village": hero["village"]})
        truth.append({"facility": code, "local_id": local, "person_id": hero["person_id"]})

    order = list(range(len(records)))
    rng.shuffle(order)
    records = [records[i] for i in order]
    truth = [truth[i] for i in order]
    for n, row in enumerate(records, 1):
        row["record_id"] = f"R{n:05d}"
        truth[n - 1]["record_id"] = row["record_id"]

    OUT.mkdir(exist_ok=True)
    fields = ["record_id", "facility", "local_id", "given", "family", "sex", "birth_date", "phone", "national_id", "village"]
    with open(OUT / "records.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(records)
    with open(OUT / "truth.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "facility", "local_id", "person_id"])
        w.writeheader()
        w.writerows(truth)

    patients = OUT / "patients"
    patients.mkdir(exist_ok=True)
    for old in patients.glob("*.json"):
        old.unlink()
    for row in records:
        (patients / f"{row['local_id']}.json").write_text(json.dumps(to_patient(row), indent=2) + "\n")

    persons = len({t["person_id"] for t in truth})
    print(f"{len(people)} people, {persons} with at least one registration, {len(records)} registrations")
    for code in FACILITIES:
        print(f"  {code:14} {sum(r['facility'] == code for r in records):5} registrations")
    print(f"wrote {OUT.relative_to(HERE.parent)}/records.csv, truth.csv and {len(records)} Patient files")


def to_patient(row: dict) -> dict:
    """A registration as a FHIR Patient, the way the facility's system would send it."""
    name, system, _prefix, _d, _s = FACILITIES[row["facility"]]
    identifiers = [{"use": "usual", "system": system, "value": row["local_id"]}]
    if row["national_id"]:
        identifiers.append({"use": "official", "system": NATIONAL_ID, "value": row["national_id"]})
    human = {"use": "official", "given": row["given"].split()}
    if row["family"]:
        human["family"] = row["family"]
    patient = {
        "resourceType": "Patient",
        "identifier": identifiers,
        "active": True,
        "name": [human],
        "gender": {"F": "female", "M": "male"}[row["sex"]],
        "birthDate": row["birth_date"],
        "address": [{"city": row["village"], "district": "Northbrook"}],
        "managingOrganization": {"identifier": {"system": ORG_SYSTEM, "value": row["facility"]}, "display": name},
    }
    if row["phone"]:
        patient["telecom"] = [{"system": "phone", "value": row["phone"], "use": "mobile"}]
    return patient


if __name__ == "__main__":
    main()
