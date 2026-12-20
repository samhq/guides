"""Turn the November 2026 MCV1 counts into a DHIS2 data value set, ready to send to an HMIS.

    python3 snippets/dhis2_payload.py

Sends inputs, not results: the numerator and denominator as two data elements per district,
so DHIS2 can calculate the percentage at every level of its hierarchy itself. Uses codes, not
DHIS2 identifiers, for data elements and organisation units (send with idScheme=CODE).
Writes data/out/datavalueset_mcv1_2026-11.json. It does not send anything. (To mark the
data set complete as well, a payload also needs the data set's identifier and a top-level
orgUnit, which this example leaves out.)
"""
import json
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent.parent
con = duckdb.connect(str(HERE / "data" / "analytics.duckdb"), read_only=True)
values = []
for district, numerator, denominator in con.execute("""
        SELECT district, numerator, denominator FROM indicator_mcv1
        WHERE period = '2026-11' ORDER BY district""").fetchall():
    org = district.upper().replace(" COUNTY", "").replace(" ", "_")
    values.append({"dataElement": "MCV1_CHILDREN_12_23M", "orgUnit": org, "value": str(denominator)})
    values.append({"dataElement": "MCV1_VACCINATED_12_23M", "orgUnit": org, "value": str(numerator)})

payload = {"period": "202611", "dataValues": values}
out = HERE / "data" / "out" / "datavalueset_mcv1_2026-11.json"
out.write_text(json.dumps(payload, indent=2) + "\n")
print(f"wrote {out.relative_to(HERE)}: {len(values)} data values")
print(json.dumps({**payload, "dataValues": values[:4] + ["…"]}, indent=2))
