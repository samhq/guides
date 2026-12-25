"""Turn the November 2026 MCV1 counts into a DHIS2 data value set, ready to send to an HMIS.

    python3 snippets/dhis2_payload.py

Sends inputs, not results: counts, so DHIS2 can calculate the percentage at every level of its
hierarchy itself. This indicator is register-based (analytics guide, Part 6): its denominator is
the children in the register, which DHIS2 does not have, so both counts are sent, as two data
elements of a data set the HMIS team would create for it. For a population-based indicator, such
as the DHIS2 guide's measles coverage, only the count of doses is sent; the ministry's
population estimate is the denominator. The synthetic data has districts, not facilities, so the
values are per district; a real HMIS stores them at the level it uses, usually the facility.
Uses codes, not DHIS2 identifiers (send with idScheme=CODE); the codes are examples.
Writes data/out/datavalueset_mcv1_2026-11.json. It does not send anything.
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

payload = {"dataSet": "MCV1_REGISTER_MONTHLY", "period": "202611", "dataValues": values}
out = HERE / "data" / "out" / "datavalueset_mcv1_2026-11.json"
out.write_text(json.dumps(payload, indent=2) + "\n")
print(f"wrote {out.relative_to(HERE)}: {len(values)} data values")
print(json.dumps({**payload, "dataValues": values[:4] + ["…"]}, indent=2))
