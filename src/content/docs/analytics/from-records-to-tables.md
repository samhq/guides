---
title: "From records to tables"
description: "Getting health records into tables you can analyse: extract, load and transform; keeping raw data; incremental updates with MERGE; files or databases; NDJSON, CSV and Parquet; and when to use DuckDB, PostgreSQL or Spark."
sidebar:
  order: 2
  label: "2. From records to tables"
---

Analysis needs tables: rows and columns, one type per column. Health records arrive as nested documents, messages, exports and database dumps. This part covers the plumbing between the two: how data gets out of the source systems, where you keep it, how you update it, and which file formats and engines to use.

## Extract, load, transform

The steps have three names, and the order matters:

- **Extract**: get the data out of the source system.
- **Load**: put it somewhere you control.
- **Transform**: reshape it into the tables analysis needs.

The older pattern, **ETL**, transforms before loading: data is reshaped on the way in, and only the result is kept. The pattern most teams use now, **ELT**, loads the data as it arrived and transforms it afterwards, inside the analytical database. For health data, ELT has a decisive advantage: you keep the raw records. When you find a mistake in a transformation (and you will), or when an indicator's definition changes, you rebuild from the raw data instead of asking every source to send it again.

So the first rule of a health data pipeline: **keep the raw records exactly as received**, with when and where each batch came from. Treat that layer as read-only. Everything else is derived from it and can be thrown away and rebuilt.

That rule has a cost, and it is a privacy cost. The raw layer is the most identifying store in the whole pipeline: whole `Patient` records with names, addresses and identity numbers. "Exactly as received" means unchanged, not unlimited, so protect it like the source system it copies:

- **Cut it at extraction.** Ask the source only for the resource types and elements the pipeline needs. FHIR Bulk Data export ([FHIR guide, Part 15](../../fhir/beyond-basic-rest/#bulk-data-exporting-populations)) takes `_type`, `_typeFilter` and, on servers that support it, `_elements`; what you never extract cannot leak ([Part 8](../privacy-principles/#minimisation)).
- **Restrict who can read it** to the pipeline's own service account. Analysts work on the derived tables, which drop direct identifiers at the first step ([Part 3](../sql-on-fhir/)).
- **Encrypt it at rest, and give it a retention period**: keep each batch as long as you may need to rebuild from it, then delete it.
- **Authorise the extraction properly.** Bulk export by a pipeline is a system-to-system call, authorised with SMART Backend Services, not with a person's login ([FHIR guide, Part 23](../../fhir/securing-a-server/)).

## How data arrives

Common ways to extract health data, roughly from best to worst for analytics:

- **FHIR Bulk Data export.** A FHIR server's `$export` operation writes every resource of the requested types to files, one per type, in **NDJSON** (newline-delimited JSON: one resource per line). It is built for population-level data and supports `_since`, which returns only what changed after a given time. The [FHIR guide](../../fhir/beyond-basic-rest/#bulk-data-exporting-populations) shows how to call it. Synthea writes the same format, which is why this guide uses it.
- **A read-only copy of the source database**, kept up to date by replication. Fast and complete, but tied to that system's internal tables, which change when the software is upgraded.
- **Scheduled CSV or spreadsheet exports.** Common, and fragile: column order changes, types are guessed, codes such as `03` become `3` in a spreadsheet program, and dates are written in whatever format the exporter likes.
- **Messages** (HL7 v2, FHIR messages, or an event stream) consumed as they arrive. Good for timeliness; you have to keep them in order and handle repeats.
- **An HMIS export**, such as DHIS2's API, for data that is already aggregated ([DHIS2 guide](../../dhis2/talking-to-dhis2/)).

Whatever the route, record for every batch: the source, the time it was extracted, the time range it claims to cover, and a checksum of each file. That record is what lets you answer “which data was this number based on?” months later.

## Query JSON, or flatten it first?

Engines such as DuckDB and PostgreSQL can query JSON directly. Here is the number of blood pressure readings per year, read straight from Synthea's Observation file (439 MB of NDJSON), and then from a flattened Parquet table of the same readings:

```sql
SET TimeZone = 'UTC';   -- years, like days and months, depend on the time zone (Part 1)

-- straight from the JSON
SELECT year(CAST(j->>'$.effectiveDateTime' AS TIMESTAMPTZ)) AS year, count(*) AS readings
FROM read_ndjson_objects('data/synthea/adults/fhir/Observation.ndjson') AS t(j)
WHERE j->>'$.code.coding[0].code' = '85354-9' AND year >= 2024
GROUP BY year ORDER BY year;

-- from the flattened table
SELECT year(measured_at) AS year, count(*) AS readings
FROM 'data/views/blood_pressure.parquet'
WHERE year >= 2024
GROUP BY year ORDER BY year;
```

Both return the same answer: 2,157 readings in 2024, 2,394 in 2025 and 2,295 in 2026. The first took 1.6 seconds, the second 0.015 seconds, about a hundred times faster. On real data volumes the gap decides whether a query runs in seconds or in hours.

Speed is the smaller reason. The JSON query also hides a bug: `coding[0]` assumes the LOINC code is the first coding, which happens to be true in Synthea and is not guaranteed anywhere else. Every analyst who writes their own JSON path makes their own choices, and they drift apart. Flatten once, carefully, into documented tables, and let every query use those. [Part 3](../sql-on-fhir/) does that with a standard, portable definition.

Querying JSON directly is still useful for exploring a new source, and for the rare question the flattened tables do not answer.

## Incremental updates

Re-loading everything every night works for a few million records. Beyond that, or when sources are slow to export, you load only what changed. Three things make incremental loading correct:

1. **A key.** Each record needs a stable identity. For FHIR resources that is the resource type plus its `id`.
2. **A version or time.** FHIR resources carry `meta.lastUpdated`. Use it to decide which of two copies is newer.
3. **An upsert.** Insert records you have not seen; replace records you have, but only with newer versions. SQL's `MERGE` statement does exactly this, and DuckDB has supported it since version 1.4.

The guide's [incremental example](https://github.com/samhq/guides/tree/main/examples/analytics/snippets/incremental.py) keeps a raw table with one row per resource. It needs the generated records, so run it after the capstone's `run.py` ([Part 11](../capstone/)), from `examples/analytics`:

```bash
python3 snippets/incremental.py
```

It works in a DuckDB database held in memory, so it writes no files and leaves the capstone's database alone. The table:

```sql
CREATE TABLE raw_resource (
    resource_type VARCHAR, id VARCHAR, last_updated TIMESTAMPTZ, resource JSON,
    PRIMARY KEY (resource_type, id));
```

Each batch is staged in a temporary table and merged in:

```sql
MERGE INTO raw_resource AS t
USING batch AS s
ON t.resource_type = s.resource_type AND t.id = s.id
WHEN MATCHED AND s.last_updated > t.last_updated THEN UPDATE
    SET last_updated = s.last_updated, resource = s.resource
WHEN NOT MATCHED THEN INSERT VALUES (s.resource_type, s.id, s.last_updated, s.resource)
RETURNING merge_action;
```

On day 1 it loads 60,000 immunizations. On day 2 the batch holds the remaining 6,462, three corrections (marked `entered-in-error`, with a newer `lastUpdated`) and one stale copy of an old record with an *older* `lastUpdated`:

```text
day 1: {'INSERT': 60000}
day 2: {'UPDATE': 3, 'INSERT': 6462}
[('completed', 66459), ('entered-in-error', 3)]
```

The corrections replaced the old versions, and the stale copy changed nothing. Without the `s.last_updated > t.last_updated` condition, a late-arriving old copy would silently overwrite a correction.

Two things incremental loading does not handle on its own:

- **Deletions.** The Bulk Data specification lets a server list resources deleted since `_since` in a separate output, but that part is optional and many servers do not provide it. If deletions matter and your server does not report them, you need the server's history, a separate deletion feed, or a periodic full reload to compare against.
- **Changed definitions.** If you fix a transformation, the derived tables need rebuilding from the raw layer, not just from the latest batch. Keep the transformations cheap enough to re-run in full.

## Files or a database?

You can keep analytical data as files (in a folder or object storage) or in a database server. Both are reasonable.

| | Files (Parquet in a folder or bucket) | Database server (such as PostgreSQL) |
|---|---|---|
| Set-up | None: files and an engine that reads them | A server to install, secure, back up and upgrade |
| Many users querying at once | Each user runs their own engine on the files | Built for it |
| Access control | Folder or bucket permissions, all or nothing per file | Users, roles, row-level security |
| Updates | Rewrite files, or use a table format (below) | Transactions, `UPDATE`, `MERGE` |
| Sharing a dataset | Copy the files | Grant access, or export |
| Cost on a small budget | Very low | Low to moderate |

A common split: files for the raw and derived layers, read by an in-process engine for building and testing; a database server for the final tables that dashboards and many users query.

When files need updates and several writers, **table formats** add transactions on top of Parquet files: Apache Iceberg and Delta Lake are the best known, and DuckDB's own DuckLake reached version 1.0 in April 2026. They are worth knowing about when a folder of files stops being enough.

## File formats: NDJSON, CSV and Parquet

The same 66,462 synthetic immunizations, in four forms:

| Form | Size |
|---|---|
| NDJSON, as Synthea wrote it | 47.6 MB |
| Parquet, all fields kept, nested | 1.9 MB |
| CSV, flattened to 6 columns | 7.4 MB |
| Parquet, flattened to 6 columns | 1.85 MB |

**NDJSON** keeps everything and is easy to write and append, one line per record. It is the right format for the raw layer of FHIR data, and a poor one to query: every query re-parses every line.

**CSV** is universal and has no types. Every reader guesses: whether `03` is text or a number, what format a date is in, whether an empty field is empty text or missing. Use it to hand data to people, not between your own steps.

**Parquet** is a **columnar** format: values are stored column by column rather than row by row. A query that needs three columns reads only those three. Similar values sit next to each other, so they compress well: the nested Parquet file above is 25 times smaller than the NDJSON, with nothing lost. Parquet also stores each column's type, so a date stays a date. Use it for every derived table.

## Engines

An **engine** is the software that runs your SQL. Three cover most needs:

| | DuckDB | PostgreSQL | Apache Spark |
|---|---|---|---|
| What it is | An in-process analytical database: a library inside your program | A database server | A distributed engine running on a cluster of machines |
| Current version (December 2026) | 2.0.1, a long-term support release | 19 | 4.2.0 |
| Best for | One machine, data up to hundreds of millions of rows; building and testing pipelines; reading Parquet and JSON files directly | Many users, live data, access control; the final serving layer | Billions of rows, or data that does not fit one machine |
| JSON | Reads NDJSON and JSON; JSON functions | `jsonb` type and functions | Reads JSON; nested types |
| Cost to run | Nothing extra | A server | A cluster, or a managed service |

For a district, a region or most countries' routine health data, DuckDB on one machine is enough, and it is what this guide uses. A national immunization register with tens of millions of children, plus their visits and doses, may still fit; a national hospital record system with billions of observations may need Spark, or a cloud data warehouse. Write the SQL portably and you can move later: most of this guide's SQL runs on PostgreSQL with small changes, and SQL-on-FHIR views ([Part 3](../sql-on-fhir/)) are designed to run on any of them.

Many ministries' real choice is between PostgreSQL, which their teams already run, and a managed cloud warehouse such as BigQuery, Snowflake or Azure Synapse. Moving the capstone to either changes less than it seems: the views and the models are SQL, and the date functions and file reading are what differ. What does change is the setting: where the data physically sits, who operates the machines, and whether health data may leave the country, which can rule a foreign cloud out before any technical question ([Part 8](../privacy-principles/#other-countries)).

## Things to try

1. Compare the size of the children's raw immunization file with its Parquet view: `ls -l data/synthea/children/fhir/Immunization.ndjson data/views/immunization.parquet`.

   <details><summary>What you should see</summary>

   About 47.6 MB of NDJSON against about 1.8 MB of Parquet, roughly 26 times smaller. The view keeps six columns instead of whole resources, and Parquet stores each column compressed, so repeated values such as status and vaccine code take almost no space.

   </details>

2. Query the NDJSON directly, without any view: count the children's immunizations by status.

   ```python
   import duckdb
   print(duckdb.sql("""SELECT status, count(*) AS records
                       FROM read_json_auto('data/synthea/children/fhir/Immunization.ndjson')
                       GROUP BY status"""))
   ```

   <details><summary>What you should see</summary>

   One row: `completed`, 66,462. DuckDB reads JSON well enough for a quick look like this, but every query parses the whole 47 MB file again, and nested fields such as `vaccineCode.coding` need unnesting in every query. That is why the guide flattens once, into views.

   </details>

3. Work on a copy of `snippets/incremental.py`: remove `AND s.last_updated > t.last_updated` from the `MERGE`, and run the copy from `examples/analytics` (for example `cp snippets/incremental.py /tmp/inc.py`, edit it, and change its `HERE` line to `HERE = Path('.').resolve()`).

   <details><summary>What you should see</summary>

   Day 2 now reports `{'UPDATE': 4, 'INSERT': 6462}`, and the statuses become 66,458 `completed`, 3 `entered-in-error` and 1 `not-done`. The stale copy, which the snippet marked `not-done` with an older `lastUpdated`, has overwritten a good record. Without the version test, the last copy to arrive wins, whatever its age.

   </details>

## Sources

- HL7, *FHIR Bulk Data Access* (Flat FHIR), `$export` and the `_since` parameter ([hl7.org/fhir/uv/bulkdata](https://hl7.org/fhir/uv/bulkdata/)); NDJSON ([github.com/ndjson](https://github.com/ndjson/ndjson-spec)).
- Apache Parquet, file format documentation ([parquet.apache.org](https://parquet.apache.org/docs/)).
- DuckDB, `MERGE INTO` ([duckdb.org/docs](https://duckdb.org/docs/stable/sql/statements/merge_into)); *Announcing DuckDB 1.4.0 LTS*, 16 September 2025, introducing `MERGE` ([duckdb.org](https://duckdb.org/2025/09/16/announcing-duckdb-140)); *Announcing DuckDB 2.0.1 LTS*, 20 November 2026 ([duckdb.org](https://duckdb.org/2026/11/20/announcing-duckdb-201)); *Announcing DuckDB 1.5.2*, with DuckLake 1.0, 13 April 2026 ([duckdb.org](https://duckdb.org/2026/04/13/announcing-duckdb-152.html)).
- PostgreSQL Global Development Group, *PostgreSQL 19 Released!*, 19 November 2026 ([postgresql.org](https://www.postgresql.org/about/news/postgresql-19-released-3449/)).
- Apache Spark, *Spark Release 4.2.0* ([spark.apache.org](https://spark.apache.org/releases/spark-release-4-2-0.html)).
- Apache Iceberg ([iceberg.apache.org](https://iceberg.apache.org/)); Delta Lake ([delta.io](https://delta.io/)).
- Timings and sizes from the capstone's synthetic data on one machine with two CPU cores, DuckDB 2.0.1, December 2026.
