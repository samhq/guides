-- ETL report: what the ETL produced. Each query below writes one output file, named on the
-- comment line just above it.

-- output: etl_01_row_counts
select 'person' as "table", count(*) as rows from person
union all select 'observation_period', count(*) from observation_period
union all select 'condition_occurrence', count(*) from condition_occurrence
union all select 'observation', count(*) from observation
union all select 'drug_exposure', count(*) from drug_exposure
union all select 'measurement', count(*) from measurement
union all select 'condition_era', count(*) from condition_era
union all select 'death', count(*) from death;

-- output: etl_02_mapping
with uses as (
  select 'SNOMED' as vocabulary_id, source_value as code, concept_id from staged_condition
  union all select 'CVX', drug_source_value, drug_concept_id from drug_exposure
  union all select 'LOINC', measurement_source_value, measurement_concept_id from measurement
)
select vocabulary_id as source_vocabulary,
       count(distinct code) as codes,
       count(distinct code) filter (where concept_id <> 0) as codes_mapped,
       count(*) as records,
       count(*) filter (where concept_id <> 0) as records_mapped,
       round(100.0 * count(*) filter (where concept_id <> 0) / count(*), 1) as percent_records_mapped
from uses group by vocabulary_id order by vocabulary_id;

-- output: etl_03_routing
select domain_id as standard_domain,
       case when concept_id = 0 then 'condition_occurrence (unmapped)'
            when domain_id = 'Condition' then 'condition_occurrence'
            when domain_id = 'Observation' then 'observation'
            else 'not loaded' end as target_table,
       count(distinct source_value) as codes,
       count(*) as records
from staged_condition
group by all order by records desc;

-- output: etl_04_routed_to_observation
select o.observation_source_value as snomed_code, c.concept_name, count(*) as records
from observation o join vocab.concept c on c.concept_id = o.observation_concept_id
group by all order by records desc, snomed_code limit 6;

-- output: etl_05_unmapped
select source_vocabulary, code, records from (
  select 'SNOMED' as source_vocabulary, source_value as code, count(*) as records
  from staged_condition where concept_id = 0 group by all
  union all
  select 'CVX', drug_source_value, count(*) from drug_exposure where drug_concept_id = 0 group by all
) order by records desc, code limit 8;

-- output: etl_06_eras
select count(*) as condition_records_mapped,
       (select count(*) from condition_era) as condition_eras,
       (select sum(condition_occurrence_count) from condition_era) as records_in_eras
from condition_occurrence where condition_concept_id <> 0;

-- output: etl_07_not_loaded
-- Every source row should be accounted for: loaded, or left out for a stated reason.
select 'Condition' as source, 'no SNOMED CT code' as reason, count(*) as records
from src_condition where snomed_code is null
union all
select 'Condition', 'no onset date', count(*) from src_condition where snomed_code is not null and onset_at is null
union all
select 'Immunization', 'status is not completed', count(*) from src_immunization where status <> 'completed'
union all
select 'Blood pressure', 'status is not final, amended or corrected', count(*) from src_blood_pressure where status not in ('final', 'amended', 'corrected');
