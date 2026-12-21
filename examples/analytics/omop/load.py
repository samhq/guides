"""Load the GiBleed sample into DuckDB, with lower-case table and column names.

    python3 omop/load.py      # writes data/omop/gibleed.duckdb

Also builds data/omop/vocab.duckdb, the small vocabulary used by the ETL example: the concepts
of both samples (each once), and their "Maps to" relationships.
"""
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parent.parent / "data" / "omop"


def load_gibleed():
    src = DATA / "GiBleed_5.5"
    db = DATA / "gibleed.duckdb"
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    con.execute("set TimeZone = 'UTC'")
    for csv in sorted(src.glob("*.csv")):
        table = csv.stem.lower()
        con.execute(f"create table {table} as select * from read_csv('{csv}', header = true, all_varchar = false)")
        cols = [r[0] for r in con.execute(f"describe {table}").fetchall()]
        for c in cols:
            if c != c.lower():
                con.execute(f'alter table {table} rename column "{c}" to "{c.lower()}"')
    con.close()
    return db


def load_vocab():
    g, s = DATA / "GiBleed_5.5", DATA / "Synthea27NjParquet"
    db = DATA / "vocab.duckdb"
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    con.execute("set TimeZone = 'UTC'")
    cols = "concept_id, concept_name, domain_id, vocabulary_id, concept_class_id, standard_concept, concept_code"
    # Each concept once: Synthea27Nj's copy (the newer vocabulary release) wins.
    con.execute(f"""
        create table concept as
        select {cols} from '{s}/concept.parquet'
        union all
        select {cols} from read_csv('{g}/CONCEPT.csv', header = true) t(concept_id, concept_name, domain_id,
            vocabulary_id, concept_class_id, standard_concept, concept_code, valid_start_date, valid_end_date, invalid_reason)
        where concept_id not in (select concept_id from '{s}/concept.parquet')
    """)
    con.execute(f"""
        create table concept_relationship as
        select concept_id_1, concept_id_2, relationship_id
        from '{s}/concept_relationship.parquet' where relationship_id = 'Maps to' and invalid_reason is null
        union
        select concept_id_1, concept_id_2, relationship_id
        from read_csv('{g}/CONCEPT_RELATIONSHIP.csv', header = true) t(concept_id_1, concept_id_2, relationship_id,
            valid_start_date, valid_end_date, invalid_reason)
        where relationship_id = 'Maps to' and invalid_reason is null
    """)
    con.close()
    return db


if __name__ == "__main__":
    print(load_gibleed())
    print(load_vocab())
