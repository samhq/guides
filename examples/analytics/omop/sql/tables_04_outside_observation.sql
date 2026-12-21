-- Part: OMOP tables in practice. Records dated outside the person's observation periods.
-- The CDM conventions say there should be none; the sample has a few.
-- database: gibleed
with checks as (
  select 'condition_occurrence' as "table", condition_start_date as d, person_id from condition_occurrence
  union all select 'drug_exposure', drug_exposure_start_date, person_id from drug_exposure
  union all select 'measurement', measurement_date, person_id from measurement
  union all select 'procedure_occurrence', procedure_date, person_id from procedure_occurrence
)
select "table",
       count(*) as records,
       count(*) filter (where not exists (
         select 1 from observation_period op
         where op.person_id = checks.person_id
           and checks.d between op.observation_period_start_date and op.observation_period_end_date)) as outside_observation
from checks
group by "table"
order by "table";
