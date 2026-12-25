"""The same linkage with Splink 5, an open-source record-linkage library, on DuckDB.

    python3 linkage/with_splink.py

Splink does what by_hand.py does, at scale: blocking rules, comparisons with levels, u from
random sampling, m from expectation maximisation (EM) instead of anchors, then scoring and
clustering. Writes out/linkage/splink_clusters.csv and out/linkage/splink_model.json.
"""
from __future__ import annotations

import csv
import logging
from pathlib import Path

import duckdb
import splink.comparison_library as cl
from splink import DuckDBAPI, Linker, SettingsCreator, block_on

from evaluate import clusters_to_pairs, report, scores, true_pairs, truth
from standardise import load

OUT = Path(__file__).resolve().parent.parent / "out" / "linkage"
THRESHOLD = 0.8


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = load()
    standardised = OUT / "standardised.csv"
    columns = ["record_id", "facility", "local_id", "first", "last", "name", "dob", "sex", "phone", "nid", "village"]
    with open(standardised, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    con = duckdb.connect()
    # Empty fields must be NULL, not "": Splink treats NULL as "no evidence".
    con.execute(f"""create table records as
        select record_id, facility, local_id, sex,
               nullif(first, '') as first, nullif(last, '') as last, nullif(name, '') as name,
               nullif(dob, '') as dob, nullif(phone, '') as phone, nullif(nid, '') as nid,
               nullif(village, '') as village
        from read_csv('{standardised}', all_varchar = true)""")
    db = DuckDBAPI(connection=con)

    settings = SettingsCreator(
        link_type="dedupe_only",
        unique_id_column_name="record_id",
        blocking_rules_to_generate_predictions=[
            block_on("phone"),
            block_on("nid"),
            block_on("dob"),
            block_on("first", "sex", "substr(dob, 1, 4)"),
            block_on("last", "village", "sex"),
        ],
        comparisons=[
            cl.NameComparison("first", jaro_winkler_thresholds=[0.92, 0.8]),
            cl.NameComparison("last", jaro_winkler_thresholds=[0.92, 0.8]),
            cl.DateOfBirthComparison("dob", input_is_string=True, datetime_metrics=["year", "year"],
                                     datetime_thresholds=[1, 2]),
            cl.ExactMatch("sex"),
            cl.ExactMatch("phone"),
            cl.ExactMatch("nid"),
            cl.JaroWinklerAtThresholds("village", [0.9]),
        ],
        retain_intermediate_calculation_columns=True,
    )
    linker = Linker(db.register("records"), settings, log_level=logging.WARNING)

    # The prior, from a strict rule, as by_hand.py does (here assuming the rule finds 60% of matches).
    linker.training.estimate_probability_two_random_records_match(
        [block_on("nid"), block_on("first", "dob", "sex")], recall=0.6)
    linker.training.estimate_u_using_random_sampling(max_pairs=5_000_000, seed=7)
    # EM finds m without labels. Each run holds some fields fixed by blocking on them and learns
    # the rest; two runs between them cover every field.
    linker.training.estimate_parameters_using_expectation_maximisation(block_on("dob"))
    linker.training.estimate_parameters_using_expectation_maximisation(block_on("phone"))
    model = linker.misc.save_model_to_json(str(OUT / "splink_model.json"), overwrite=True)
    exact = {c["output_column_name"]: next(l for l in c["comparison_levels"] if not l.get("is_null_level"))
             for c in model["comparisons"]}
    print("m for exact agreement, learned by EM: " + ", ".join(f"{f} {lv['m_probability']:.3f}" for f, lv in exact.items()))

    pairs = linker.inference.predict(threshold_match_probability=0.01)
    clusters = linker.clustering.cluster_pairwise_predictions_at_threshold(pairs, threshold_match_probability=THRESHOLD)

    actual = true_pairs(truth())
    scored = con.execute(f"select record_id_l, record_id_r, match_probability from {pairs.physical_name}").fetchall()
    print(f"Splink kept {len(scored)} pairs above probability 0.01")
    for t in (0.1, 0.5, 0.8, 0.95, 0.99):
        found = {tuple(sorted((a, b))) for a, b, p in scored if p >= t}
        report(f"  probability >= {t}", scores(found, actual))
    assignment = dict(con.execute(f"select record_id, cluster_id from {clusters.physical_name}").fetchall())
    report(f"clusters at {THRESHOLD}", scores(clusters_to_pairs(assignment), actual))
    print(f"clusters: {len(set(assignment.values()))} for {len(set(truth().values()))} real people")

    # The vetoes from Part 7: no pair is joined across birth dates years apart, different sexes,
    # or different national IDs. gamma_<field> is the comparison level; 0 is "all other comparisons".
    con.execute(f"""create or replace table vetoed_pairs as select * from {pairs.physical_name}
        where gamma_dob <> 0 and gamma_sex <> 0 and gamma_nid <> 0""")
    vetoed = db.register("vetoed_pairs")
    clusters = linker.clustering.cluster_pairwise_predictions_at_threshold(vetoed, threshold_match_probability=THRESHOLD)
    assignment = dict(con.execute(f"select record_id, cluster_id from {clusters.physical_name}").fetchall())
    report(f"clusters at {THRESHOLD}, with the vetoes", scores(clusters_to_pairs(assignment), actual))

    with open(OUT / "splink_clusters.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["record_id", "cluster"])
        w.writerows(sorted(assignment.items()))

    nasrin = con.execute(f"""select match_weight, match_probability from {pairs.physical_name} p
        join records l on l.record_id = p.record_id_l join records r on r.record_id = p.record_id_r
        where (l.local_id, r.local_id) in (('CN-000512', 'DH-80431'), ('DH-80431', 'CN-000512'))""").fetchone()
    print(f"\nCN-000512 and DH-80431: match weight {nasrin[0]:+.1f} bits, probability {nasrin[1]:.4f}")


if __name__ == "__main__":
    main()
