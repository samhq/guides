-- Layer 2: a patient-level cohort, one row per adult with hypertension per month.
--
-- Hypertension control, as at the end of each month:
--   eligible:    adults alive on the last day of the month, aged 18 to 85 on that day,
--                with essential hypertension that started on or before that day and had not ended
--   denominator: eligible adults with at least one blood pressure reading in the 12 months
--                up to and including that day
--   numerator:   those whose most recent reading in that window was below 140/90
CREATE OR REPLACE TABLE cohort_hypertension AS
WITH eligible AS (
    SELECT pe.period, pe.month_start, pe.month_end, p.patient_id, p.district, p.gender
    FROM period AS pe
    JOIN stg_patient AS p
      ON p.birth_date + INTERVAL 18 YEAR <= pe.month_end
     AND p.birth_date + INTERVAL 86 YEAR > pe.month_end
     AND (p.deceased_on IS NULL OR p.deceased_on > pe.month_end)
    JOIN stg_hypertension AS h
      ON h.patient_id = p.patient_id
     AND h.onset_on <= pe.month_end
     AND (h.abated_on IS NULL OR h.abated_on > pe.month_end)
),
latest AS (
    SELECT e.period, e.patient_id, b.systolic_mmhg, b.diastolic_mmhg,
           row_number() OVER (PARTITION BY e.period, e.patient_id ORDER BY b.measured_at DESC, b.observation_id) AS rn
    FROM eligible AS e
    JOIN stg_blood_pressure AS b
      ON b.patient_id = e.patient_id
     -- the 12 calendar months ending with this one; counting back from the month start avoids
     -- day-of-month surprises (28 February minus 12 months plus a day is 29 February in a leap year)
     AND b.measured_at >= e.month_start - INTERVAL 11 MONTH
     AND b.measured_at < e.month_end + INTERVAL 1 DAY
)
SELECT e.period, e.patient_id, e.district, e.gender,
       l.patient_id IS NOT NULL AS has_reading,
       coalesce(l.systolic_mmhg < 140 AND l.diastolic_mmhg < 90, false) AS controlled
FROM eligible AS e
LEFT JOIN latest AS l ON l.period = e.period AND l.patient_id = e.patient_id AND l.rn = 1;
