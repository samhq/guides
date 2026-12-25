"""Run every snippet after run.py and check the lines the guide quotes.

    python3 tests/check_snippets.py

Each snippet must exit 0 and print each expected line (a substring match, so timings and
other lines that vary are not checked). Run in CI after run.py.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent

EXPECTED = {
    "measure_report.py": ["wrote data/out/measurereport_mcv1_2026-11.json: 14 strata", '"value": 0.8351'],
    "dhis2_payload.py": ["28 data values", '"dataSet": "MCV1_REGISTER_MONTHLY"'],
    "incremental.py": ["day 1: {'INSERT': 60000}", "day 2: {'UPDATE': 3, 'INSERT': 6462}",
                       "[('completed', 66459), ('entered-in-error', 3)]"],
    "extract_vs_table.py": ["Suffolk = 56/60 vaccinated, 4 not",
                            "Berkshire + Franklin + Hampden + Hampshire = 69/87 vaccinated, 18 not"],
    "suppression_demo.py": ["East = total - the rest = 3/4: suppression undone"],
    "hash_attack.py": ["plain hash reversed: 999-93-8227 after 938,228 guesses"],
    "dp_demo.py": ["epsilon = 1.0 per count (noise scale 1)"],
    "intervals.py": ["Berkshire County        12 of 16     75.0%    50.5 to  89.8",
                     "Massachusetts          476 of 570    83.5%    80.2 to  86.3"],
}

failed = 0
for script, lines in EXPECTED.items():
    run = subprocess.run([sys.executable, f"snippets/{script}"], cwd=HERE, capture_output=True, text=True)
    missing = [line for line in lines if line not in run.stdout]
    if run.returncode != 0 or missing:
        failed += 1
        print(f"FAIL {script}: exit {run.returncode}")
        for line in missing:
            print(f"     missing: {line}")
        if run.returncode != 0:
            print(run.stderr[-2000:])
    else:
        print(f"ok   {script}")

listed = set(EXPECTED)
present = {p.name for p in (HERE / "snippets").glob("*.py")}
for name in sorted(present - listed):
    failed += 1
    print(f"FAIL {name}: a snippet with no check here")
sys.exit(1 if failed else 0)
