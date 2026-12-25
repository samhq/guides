-- Layer 3: aggregate indicators, by district and month.
-- Counts only: no patient identifiers leave this layer.
-- Every district appears in every month, with zeros where nobody qualified: a missing
-- row is easy to misread, and in a published table it can itself reveal a zero.
-- 'Unknown' appears only when some patients' city has no district, so they are not lost.
CREATE OR REPLACE TABLE district AS
SELECT DISTINCT county AS district FROM geography
UNION
SELECT DISTINCT district FROM stg_patient WHERE district = 'Unknown';

CREATE OR REPLACE TABLE indicator_mcv1 AS
SELECT pe.period, d.district,
       count(c.patient_id) FILTER (WHERE c.has_mcv1) AS numerator,
       count(c.patient_id) AS denominator,
       round(100.0 * count(c.patient_id) FILTER (WHERE c.has_mcv1) / nullif(count(c.patient_id), 0), 1) AS percent
FROM period AS pe
CROSS JOIN district AS d
LEFT JOIN cohort_mcv1 AS c ON c.period = pe.period AND c.district = d.district
GROUP BY ALL
ORDER BY pe.period, d.district;

CREATE OR REPLACE TABLE indicator_hypertension AS
SELECT pe.period, d.district,
       count(c.patient_id) FILTER (WHERE c.controlled) AS numerator,
       count(c.patient_id) FILTER (WHERE c.has_reading) AS denominator,
       count(c.patient_id) FILTER (WHERE NOT c.has_reading) AS no_reading,
       round(100.0 * count(c.patient_id) FILTER (WHERE c.controlled)
             / nullif(count(c.patient_id) FILTER (WHERE c.has_reading), 0), 1) AS percent,
       -- The standard definition (CMS165, WHO HEARTS): everyone eligible is in the denominator,
       -- and no reading in the 12 months counts as not controlled.
       count(c.patient_id) AS eligible,
       round(100.0 * count(c.patient_id) FILTER (WHERE c.controlled) / nullif(count(c.patient_id), 0), 1)
         AS percent_standard
FROM period AS pe
CROSS JOIN district AS d
LEFT JOIN cohort_hypertension AS c ON c.period = pe.period AND c.district = d.district
GROUP BY ALL
ORDER BY pe.period, d.district;
