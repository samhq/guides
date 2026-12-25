-- Layer 1: staging. One clean row per thing, with the columns analysis needs.
-- Reads the Parquet files that load.py wrote from the SQL-on-FHIR views.

CREATE OR REPLACE TABLE geography AS
SELECT city, county FROM read_csv('geography.csv', header = true);

-- One row per patient. Synthea writes the same city names as the census file,
-- so a plain join finds the county (the "district" in this guide).
CREATE OR REPLACE TABLE stg_patient AS
SELECT
    p.patient_id,
    p.gender,
    p.birth_date,
    CAST(p.deceased_at AS DATE) AS deceased_on,
    p.city,
    -- A city with no district stays visible as 'Unknown', so the people in it are still counted
    -- in the indicators and the state totals (data quality check: Part 7).
    coalesce(g.county, 'Unknown') AS district
FROM read_parquet('data/views/patient.parquet') AS p
LEFT JOIN geography AS g USING (city);

-- Measles-containing vaccines, by CVX code: MMR, M/R, measles alone, MMRV.
CREATE OR REPLACE TABLE ref_measles_vaccine AS
SELECT * FROM (VALUES ('03', 'MMR'), ('04', 'M/R'), ('05', 'measles'), ('94', 'MMRV')) AS t(cvx_code, name);

-- Doses given. Only completed immunizations count; entered-in-error and not-done do not.
CREATE OR REPLACE TABLE stg_measles_dose AS
SELECT i.immunization_id, i.patient_id, CAST(i.occurred_at AS DATE) AS given_on, i.cvx_code
FROM read_parquet('data/views/immunization.parquet') AS i
JOIN ref_measles_vaccine USING (cvx_code)
WHERE i.status = 'completed';

-- Essential hypertension (SNOMED CT 59621000), with when it started and ended.
CREATE OR REPLACE TABLE stg_hypertension AS
SELECT patient_id,
       min(CAST(onset_at AS DATE)) AS onset_on,
       -- still active if any record of it has no end date
       CASE WHEN bool_or(abated_at IS NULL) THEN NULL ELSE max(CAST(abated_at AS DATE)) END AS abated_on
FROM read_parquet('data/views/condition.parquet')
WHERE snomed_code = '59621000'
GROUP BY patient_id;

-- Blood pressure readings with both numbers. Final, amended and corrected readings only,
-- and only plausible ones: the quality checks (quality.py) report the rest.
CREATE OR REPLACE TABLE stg_blood_pressure AS
SELECT observation_id, patient_id, measured_at, systolic_mmhg, diastolic_mmhg
FROM read_parquet('data/views/blood_pressure.parquet')
WHERE status IN ('final', 'amended', 'corrected')
  AND systolic_mmhg BETWEEN 50 AND 300
  AND diastolic_mmhg BETWEEN 20 AND 200
  AND diastolic_mmhg < systolic_mmhg;
