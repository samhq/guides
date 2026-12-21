-- Part: cohorts. New users of celecoxib and of diclofenac: the first drug era of the
-- ingredient, with at least 365 days of observation before it. In this sample each
-- prescription is a single day, so instead of "while on the drug", each person stays in the
-- cohort for a fixed 365 days after the first use, or until their observation ends.
-- database: gibleed
create or replace temp table cohort as
with first_era as (
  select person_id, drug_concept_id, min(drug_era_start_date) as start_date
  from drug_era
  where drug_concept_id in (1118084, 1124300)   -- celecoxib, diclofenac (ingredients)
  group by person_id, drug_concept_id
)
select case f.drug_concept_id when 1118084 then 1 else 2 end as cohort_definition_id,
       f.person_id as subject_id,
       f.start_date as cohort_start_date,
       least(f.start_date + interval 365 day, op.observation_period_end_date)::date as cohort_end_date
from first_era f
join observation_period op
  on op.person_id = f.person_id
 and f.start_date between op.observation_period_start_date and op.observation_period_end_date
where datediff('day', op.observation_period_start_date, f.start_date) >= 365
  and f.person_id in (select person_id from person);

select cohort_definition_id,
       case cohort_definition_id when 1 then 'celecoxib new users' else 'diclofenac new users' end as cohort,
       count(*) as persons,
       round(median(datediff('day', cohort_start_date, cohort_end_date)), 0) as median_days_in_cohort
from cohort
group by cohort_definition_id
order by cohort_definition_id;
