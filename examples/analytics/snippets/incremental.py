"""Incremental loading with MERGE: apply a batch of new and changed records to a raw table.

    python3 snippets/incremental.py

The raw table keeps one row per resource (type and id), with the whole resource as JSON
and its lastUpdated time. A batch, such as the output of a Bulk Data export with _since,
contains new resources and new versions of old ones. MERGE inserts the new and replaces
the changed, but only if the incoming version is newer: a late, older copy is ignored.
"""
import json
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / "data" / "synthea" / "children" / "fhir" / "Immunization.ndjson"

con = duckdb.connect()
con.execute("SET TimeZone = 'UTC'")
con.execute("""
    CREATE TABLE raw_resource (
        resource_type VARCHAR, id VARCHAR, last_updated TIMESTAMPTZ, resource JSON,
        PRIMARY KEY (resource_type, id))""")

lines = sorted(open(SRC), key=lambda l: json.loads(l)["id"])
first, rest = lines[:60000], lines[60000:]


def load(con, batch, when):
    """Stage a batch, then MERGE it into raw_resource."""
    rows = []
    for line in batch:
        r = json.loads(line)
        stamp = r.get("meta", {}).get("lastUpdated", when)
        rows.append((r["resourceType"], r["id"], stamp, json.dumps(r)))
    con.execute("CREATE OR REPLACE TEMP TABLE batch (resource_type VARCHAR, id VARCHAR, last_updated TIMESTAMPTZ, resource JSON)")
    con.executemany("INSERT INTO batch VALUES (?, ?, ?, ?)", rows)
    return con.execute("""
        MERGE INTO raw_resource AS t
        USING batch AS s
        ON t.resource_type = s.resource_type AND t.id = s.id
        WHEN MATCHED AND s.last_updated > t.last_updated THEN UPDATE
            SET last_updated = s.last_updated, resource = s.resource
        WHEN NOT MATCHED THEN INSERT VALUES (s.resource_type, s.id, s.last_updated, s.resource)
        RETURNING merge_action""").fetchall()


def summary(actions):
    counts = {}
    for (a,) in actions:
        counts[a] = counts.get(a, 0) + 1
    return counts


# Day 1: the first 60,000 immunizations arrive.
print("day 1:", summary(load(con, first, "2026-12-01T02:00:00Z")))

# Day 2: the remaining ones arrive, plus three corrected records: marked entered-in-error,
# with a newer lastUpdated. And one stale copy of an old record, with an older lastUpdated.
corrected = []
for line in first[:3]:
    r = json.loads(line)
    r["status"] = "entered-in-error"
    r["meta"] = {**r.get("meta", {}), "lastUpdated": "2026-12-02T09:00:00Z"}
    corrected.append(json.dumps(r))
stale = json.loads(first[3])
stale["status"] = "not-done"
stale["meta"] = {**stale.get("meta", {}), "lastUpdated": "2026-11-15T09:00:00Z"}
print("day 2:", summary(load(con, rest + corrected + [json.dumps(stale)], "2026-12-02T02:00:00Z")))

print(con.execute("""SELECT resource->>'$.status' AS status, count(*) AS n
                     FROM raw_resource GROUP BY ALL ORDER BY n DESC""").fetchall())
