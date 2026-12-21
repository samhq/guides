-- ETL step 4: observation periods and condition eras.
-- Our views have no encounters, so each person's single observation period runs from their
-- first to their last recorded event (or death). This is a common choice for EHR data, and a
-- weak one: a quiet stretch looks like healthy time. 32817 = "EHR".
create or replace table observation_period as
with events as (
  select person_id, condition_start_date as d from condition_occurrence
  union all select person_id, observation_date from observation
  union all select person_id, drug_exposure_start_date from drug_exposure
  union all select person_id, measurement_date from measurement
  union all select person_id, death_date from death
)
select row_number() over (order by person_id) as observation_period_id,
       person_id, min(d) as observation_period_start_date, max(d) as observation_period_end_date,
       32817 as period_type_concept_id
from events group by person_id;

-- Condition eras: records of the same condition less than 30 days apart join into one era
-- (the CDM's standard 30-day persistence window). Unmapped records (concept 0) are left out.
create or replace table condition_era as
with c as (
  select person_id, condition_concept_id, condition_start_date as s,
         coalesce(condition_end_date, condition_start_date) as e
  from condition_occurrence where condition_concept_id <> 0
), flagged as (
  select *, case when s <= max(e) over w + interval 30 day then 0 else 1 end as new_era
  from c
  window w as (partition by person_id, condition_concept_id order by s, e rows between unbounded preceding and 1 preceding)
), grouped as (
  select *, sum(new_era) over (partition by person_id, condition_concept_id order by s, e rows unbounded preceding) as era
  from flagged
)
select row_number() over (order by person_id, condition_concept_id, min(s)) as condition_era_id,
       person_id, condition_concept_id, min(s) as condition_era_start_date, max(e) as condition_era_end_date,
       count(*) as condition_occurrence_count
from grouped group by person_id, condition_concept_id, era;
