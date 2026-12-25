"""A small offline-first FHIR client: what a health worker's app keeps on the device and how it syncs.

The device keeps three tables in SQLite:

- resources: the device's copy of each resource, and `base`, the server's copy when last synced
  (the starting point for a three-way merge);
- outbox: changes made on the device, waiting to be sent, in the order they were made;
- state: the sync marker, the server time of the last successful download.

What this example does not do: encrypt the database (a real app uses an encrypted store such as
SQLCipher, with the key in the phone's keystore), authenticate (a real app sends a short-lived
access token and can be cut off when a phone is lost), sync more than patients and new visits, or
retry with back-off. See the FHIR guide's offline-first part.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from urllib.parse import urlsplit

import requests

from merge import merge

FHIR_JSON = "application/fhir+json"
CATCHMENT = "https://healthdataguides.com/fhir/CodeSystem/catchment"
DEVICE_RECORD = "https://healthdataguides.com/fhir/device-record-id"
LOINC = "http://loinc.org"


class Device:
    def __init__(self, base: str, db: str = ":memory:", clock_skew_seconds: int = 0):
        self.base = base.rstrip("/")
        self.db = sqlite3.connect(db)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS resources (type TEXT, id TEXT, version TEXT, json TEXT, base TEXT,
                                                  PRIMARY KEY (type, id));
            CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, kind TEXT, body TEXT);
            CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS conflicts (type TEXT, id TEXT, elements TEXT, mine TEXT, theirs TEXT);
        """)
        self.skew = clock_skew_seconds
        self.http = requests.Session()
        # HAPI answers an identical search from a copy for up to a minute; a sync must see the
        # server as it is now, and take its marker from a fresh search (FHIR guide, Part 19).
        self.http.headers.update({"Accept": FHIR_JSON, "Cache-Control": "no-cache"})

    # --- talking to the server -------------------------------------------------------------
    def _get(self, url: str, **params) -> dict:
        if urlsplit(url).netloc and urlsplit(url).netloc != urlsplit(self.base).netloc:
            raise ValueError(f"refusing to follow a link to another server: {url}")
        r = self.http.get(url if url.startswith("http") else f"{self.base}/{url}", params=params or None)
        r.raise_for_status()
        return r.json()

    def _pages(self, url: str, **params):
        """Every entry of a search or history, following `next` links on this server only."""
        bundle = self._get(url, **params)
        first_meta = bundle.get("meta", {})
        while True:
            yield from bundle.get("entry", [])
            nxt = next((l["url"] for l in bundle.get("link", []) if l["relation"] == "next"), None)
            if not nxt:
                break
            bundle = self._get(nxt)
        self._last_bundle_meta = first_meta

    # --- the local store -------------------------------------------------------------------
    def _store(self, res: dict, from_server: bool) -> None:
        version = res.get("meta", {}).get("versionId")
        row = self.db.execute("SELECT base FROM resources WHERE type=? AND id=?",
                              (res["resourceType"], res["id"])).fetchone()
        base = json.dumps(res) if from_server else (row[0] if row else None)
        self.db.execute("INSERT OR REPLACE INTO resources VALUES (?,?,?,?,?)",
                        (res["resourceType"], res["id"], version, json.dumps(res), base))

    def local(self, rtype: str, rid: str) -> dict | None:
        row = self.db.execute("SELECT json FROM resources WHERE type=? AND id=?", (rtype, rid)).fetchone()
        return json.loads(row[0]) if row else None

    def count(self, rtype: str) -> int:
        return self.db.execute("SELECT count(*) FROM resources WHERE type=?", (rtype,)).fetchone()[0]

    def outbox_size(self) -> int:
        return self.db.execute("SELECT count(*) FROM outbox").fetchone()[0]

    def marker(self) -> str | None:
        row = self.db.execute("SELECT value FROM state WHERE key='marker'").fetchone()
        return row[0] if row else None

    def _set_marker(self, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO state VALUES ('marker', ?)", (value,))

    # --- sync down -------------------------------------------------------------------------
    def first_sync(self, catchment: str) -> int:
        """Download the worker's patients; remember the server's time as the sync marker."""
        n = 0
        for e in self._pages("Patient", _tag=f"{CATCHMENT}|{catchment}", _count=50):
            self._store(e["resource"], from_server=True)
            n += 1
        self._set_marker(self._last_bundle_meta["lastUpdated"])
        return n

    def device_now_marker(self) -> None:
        """The mistake: take the marker from the device's own clock (which may be wrong)."""
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc) + timedelta(seconds=self.skew)
        self._set_marker(now.isoformat(timespec="milliseconds"))

    def changes_by_search(self, catchment: str) -> tuple[list[str], list[str]]:
        """Changed patients since the marker, with a search on _lastUpdated. Cannot see deletes."""
        changed = []
        for e in self._pages("Patient", _tag=f"{CATCHMENT}|{catchment}", _lastUpdated=f"gt{self.marker()}"):
            self._store(e["resource"], from_server=True)
            changed.append(e["resource"]["id"])
        return changed, []

    def changes_by_history(self) -> tuple[list[str], list[str]]:
        """Changed and deleted patients since the marker, from the type's history.

        History cannot filter by tag, so it returns every patient changed on the server; the
        device keeps only those it already holds (new patients in the catchment come from a search).
        """
        changed, deleted = [], []
        held = {r[0] for r in self.db.execute("SELECT id FROM resources WHERE type='Patient'")}
        newest = {}
        for e in self._pages("Patient/_history", _since=self.marker(), _count=100):
            rid = e["fullUrl"].rstrip("/").split("/")[-1]
            if rid in held and rid not in newest:     # history lists the newest version first
                newest[rid] = e
        for rid, e in sorted(newest.items()):
            if e.get("request", {}).get("method") == "DELETE":
                self.db.execute("DELETE FROM resources WHERE type='Patient' AND id=?", (rid,))
                deleted.append(rid)
            else:
                self._store(e["resource"], from_server=True)
                changed.append(rid)
        self._set_marker(self._last_bundle_meta["lastUpdated"])
        return changed, deleted

    # --- working offline -------------------------------------------------------------------
    def register_visit(self, family: str, given: str, birth: str, systolic: int, diastolic: int,
                       when: str, conditional: bool = True) -> str:
        """A new patient and a blood pressure reading, recorded with no connection.

        Each new resource gets an identifier made on the device. With conditional=True the upload
        creates it only if no resource with that identifier exists yet (ifNoneExist).
        """
        ids = {k: str(uuid.uuid4()) for k in ("patient", "encounter", "reading")}
        def ident(k):
            return [{"system": DEVICE_RECORD, "value": ids[k]}]
        patient = {"resourceType": "Patient", "identifier": ident("patient"),
                   "name": [{"family": family, "given": [given]}], "birthDate": birth}
        encounter = {"resourceType": "Encounter", "identifier": ident("encounter"), "status": "finished",
                     "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "HH",
                               "display": "home health"},
                     "subject": {"reference": f"urn:uuid:{ids['patient']}"}, "period": {"start": when}}
        reading = {"resourceType": "Observation", "identifier": ident("reading"), "status": "final",
                   "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                             "code": "vital-signs"}]}],
                   "code": {"coding": [{"system": LOINC, "code": "85354-9",
                                        "display": "Blood pressure panel with all children optional"}]},
                   "subject": {"reference": f"urn:uuid:{ids['patient']}"},
                   "encounter": {"reference": f"urn:uuid:{ids['encounter']}"}, "effectiveDateTime": when,
                   "component": [self._bp("8480-6", "Systolic blood pressure", systolic),
                                 self._bp("8462-4", "Diastolic blood pressure", diastolic)]}
        entries = []
        for k, res in (("patient", patient), ("encounter", encounter), ("reading", reading)):
            request = {"method": "POST", "url": res["resourceType"]}
            if conditional:
                request["ifNoneExist"] = f"identifier={DEVICE_RECORD}|{ids[k]}"
            entries.append({"fullUrl": f"urn:uuid:{ids[k]}", "resource": res, "request": request})
        self.db.execute("INSERT INTO outbox (kind, body) VALUES ('visit', ?)", (json.dumps(entries),))
        return ids["patient"]

    @staticmethod
    def _bp(code: str, display: str, value: int) -> dict:
        return {"code": {"coding": [{"system": LOINC, "code": code, "display": display}]},
                "valueQuantity": {"value": value, "unit": "mmHg", "system": "http://unitsofmeasure.org",
                                  "code": "mm[Hg]"}}

    def edit_patient(self, rid: str, **changes) -> None:
        """Change the device's copy and queue an update that names the version it started from."""
        res = self.local("Patient", rid)
        res.update(changes)
        self._store(res, from_server=False)
        self.db.execute("INSERT INTO outbox (kind, body) VALUES ('update', ?)",
                        (json.dumps({"type": "Patient", "id": rid}),))

    # --- sync up ---------------------------------------------------------------------------
    def push(self, lose_answer: bool = False) -> dict:
        """Send the outbox, oldest first. Visits go in one transaction; updates with If-Match.

        lose_answer=True simulates a dropped connection: the server receives and processes the
        upload, but the device never sees the answer, so it keeps the outbox and will send again.
        """
        result = {"sent": 0, "updated": 0, "merged": 0, "conflicts": 0}
        visits = [(seq, json.loads(b)) for seq, b in
                  self.db.execute("SELECT seq, body FROM outbox WHERE kind='visit' ORDER BY seq")]
        if visits:
            bundle = {"resourceType": "Bundle", "type": "transaction",
                      "entry": [e for _, entries in visits for e in entries]}
            r = self.http.post(self.base, json=bundle, headers={"Content-Type": FHIR_JSON})
            r.raise_for_status()
            result["sent"] = len(visits)
            if lose_answer:
                return result
            self.db.executemany("DELETE FROM outbox WHERE seq=?", [(s,) for s, _ in visits])
        for seq, body in list(self.db.execute("SELECT seq, body FROM outbox WHERE kind='update' ORDER BY seq")):
            item = json.loads(body)
            outcome = self._send_update(item["type"], item["id"])
            result[outcome] += 1
            self.db.execute("DELETE FROM outbox WHERE seq=?", (seq,))
        return result

    def _send_update(self, rtype: str, rid: str) -> str:
        row = self.db.execute("SELECT json, base FROM resources WHERE type=? AND id=?", (rtype, rid)).fetchone()
        mine, base = json.loads(row[0]), json.loads(row[1])
        version = base["meta"]["versionId"]
        r = self.http.put(f"{self.base}/{rtype}/{rid}", json=mine,
                          headers={"Content-Type": FHIR_JSON, "If-Match": f'W/"{version}"'})
        if r.ok:
            self._store(r.json(), from_server=True)
            return "updated"
        if r.status_code not in (409, 412):   # 412 in the specification; HAPI 9.0.0 answers 409
            r.raise_for_status()
        current = self.http.get(f"{self.base}/{rtype}/{rid}")
        if current.status_code == 410:              # deleted on the server while the device was away
            self.db.execute("INSERT INTO conflicts VALUES (?,?,?,?,?)",
                            (rtype, rid, json.dumps(["deleted on the server"]), json.dumps(mine), "{}"))
            self.db.execute("DELETE FROM resources WHERE type=? AND id=?", (rtype, rid))
            return "conflicts"
        current.raise_for_status()
        theirs = current.json()
        merged, conflicts = merge(base, mine, theirs)
        if conflicts:
            self.db.execute("INSERT INTO conflicts VALUES (?,?,?,?,?)",
                            (rtype, rid, json.dumps(conflicts), json.dumps(mine), json.dumps(theirs)))
            self._store(theirs, from_server=True)      # show the server's copy until a person decides
            return "conflicts"
        r = self.http.put(f"{self.base}/{rtype}/{rid}", json=merged,
                          headers={"Content-Type": FHIR_JSON, "If-Match": f'W/"{theirs["meta"]["versionId"]}"'})
        r.raise_for_status()
        self._store(r.json(), from_server=True)
        return "merged"

    def open_conflicts(self) -> list[tuple[str, list[str], dict, dict]]:
        return [(rid, json.loads(el), json.loads(m), json.loads(t))
                for rid, el, m, t in self.db.execute("SELECT id, elements, mine, theirs FROM conflicts")]
