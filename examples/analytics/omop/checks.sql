-- Data quality checks in the style of OHDSI's Data Quality Dashboard, run on any OMOP
-- database that has the tables used below (the runner provides a "concept" view where needed).
-- Each row: the check, its Kahn category, the table, failing and total rows, and a status
-- against a threshold (0% unless stated).
with results as (
  select 'person_id is unique' as "check", 'Conformance' as category, 'person' as "table",
         (select count(*) - count(distinct person_id) from person) as failing,
         (select count(*) from person) as total, 0.0 as threshold_pct
  union all
  select 'person_id exists in person', 'Conformance', 'observation_period',
         (select count(*) from observation_period where person_id not in (select person_id from person)),
         (select count(*) from observation_period), 0.0
  union all
  select 'person_id exists in person', 'Conformance', 'condition_occurrence',
         (select count(*) from condition_occurrence where person_id not in (select person_id from person)),
         (select count(*) from condition_occurrence), 0.0
  union all
  select 'every person has an observation period', 'Completeness', 'person',
         (select count(*) from person where person_id not in (select person_id from observation_period)),
         (select count(*) from person), 0.0
  union all
  select 'condition concept is standard (or 0)', 'Conformance', 'condition_occurrence',
         (select count(*) from condition_occurrence co join concept c on c.concept_id = co.condition_concept_id
          where co.condition_concept_id <> 0 and c.standard_concept is distinct from 'S'),
         (select count(*) from condition_occurrence), 0.0
  union all
  select 'condition records mapped to a concept', 'Completeness', 'condition_occurrence',
         (select count(*) from condition_occurrence where condition_concept_id = 0),
         (select count(*) from condition_occurrence), 5.0
  union all
  select 'condition starts inside an observation period', 'Plausibility', 'condition_occurrence',
         (select count(*) from condition_occurrence co where not exists (
            select 1 from observation_period op where op.person_id = co.person_id
              and co.condition_start_date between op.observation_period_start_date and op.observation_period_end_date)),
         (select count(*) from condition_occurrence), 0.0
  union all
  select 'condition starts on or after birth', 'Plausibility', 'condition_occurrence',
         (select count(*) from condition_occurrence co join person p using (person_id)
          where year(co.condition_start_date) < p.year_of_birth),
         (select count(*) from condition_occurrence), 0.0
  union all
  select 'blood pressure between 20 and 300 mmHg', 'Plausibility', 'measurement',
         (select count(*) from measurement where measurement_concept_id in (3004249, 3012888)
            and (try_cast(value_as_number as double) < 20 or try_cast(value_as_number as double) > 300)),
         (select count(*) from measurement where measurement_concept_id in (3004249, 3012888)), 0.0
)
select "check", category, "table", failing, total,
       case when total = 0 then null else round(100.0 * failing / total, 2) end as failing_pct,
       case when total = 0 then 'not applicable'
            when 100.0 * failing / total <= threshold_pct then 'pass' else 'fail' end as status
from results;
