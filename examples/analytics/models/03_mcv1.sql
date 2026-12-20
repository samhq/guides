-- Layer 2: a patient-level cohort, one row per child per month.
--
-- MCV1 coverage, as at the end of each month:
--   denominator: children alive on the last day of the month, aged 12 to 23 months on that day
--                (first birthday on or before it, second birthday after it)
--   numerator:   those with at least one measles-containing vaccine dose given on or after
--                age 9 months and on or before the last day of the month
CREATE OR REPLACE TABLE cohort_mcv1 AS
SELECT
    pe.period,
    p.patient_id,
    p.district,
    p.gender,
    EXISTS (
        SELECT 1 FROM stg_measles_dose AS d
        WHERE d.patient_id = p.patient_id
          AND d.given_on >= p.birth_date + INTERVAL 9 MONTH
          AND d.given_on <= pe.month_end
    ) AS has_mcv1
FROM period AS pe
JOIN stg_patient AS p
  ON p.birth_date + INTERVAL 12 MONTH <= pe.month_end
 AND p.birth_date + INTERVAL 24 MONTH > pe.month_end
 AND (p.deceased_on IS NULL OR p.deceased_on > pe.month_end);
