-- Part: OMOP tables in practice. One person's records around a gastrointestinal bleed,
-- gathered from four tables. Each row keeps its table, so you can see where an event lands.
-- database: gibleed
with events as (
  select 'condition_occurrence' as tbl, condition_start_date as event_date, condition_concept_id as concept_id,
         condition_type_concept_id as type_concept_id, condition_source_value as source_value
  from condition_occurrence where person_id = 597
  union all
  select 'drug_exposure', drug_exposure_start_date, drug_concept_id, drug_type_concept_id, drug_source_value
  from drug_exposure where person_id = 597
  union all
  select 'procedure_occurrence', procedure_date, procedure_concept_id, procedure_type_concept_id, procedure_source_value
  from procedure_occurrence where person_id = 597
  union all
  select 'measurement', measurement_date, measurement_concept_id, measurement_type_concept_id, measurement_source_value
  from measurement where person_id = 597
)
select e.event_date, e.tbl as "table", e.concept_id, c.concept_name, e.type_concept_id, e.source_value
from events e
left join concept c on c.concept_id = e.concept_id
where e.event_date between date '1986-01-01' and date '1988-12-31'
order by e.event_date, e.tbl, e.concept_id;
