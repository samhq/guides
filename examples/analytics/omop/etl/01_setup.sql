-- ETL step 1: the source (the capstone's flattened views) and the vocabulary.
-- The runner attaches vocab.duckdb as "vocab" and sets ${views} to data/views.
create or replace view src_patient        as select * from '${views}/patient.parquet';
create or replace view src_condition      as select * from '${views}/condition.parquet';
create or replace view src_immunization   as select * from '${views}/immunization.parquet';
create or replace view src_blood_pressure as select * from '${views}/blood_pressure.parquet';

-- Every source code we need to map, with the concept it is in the vocabulary (if any) and the
-- standard concept it maps to. A standard concept maps to itself.
create or replace table code_map as
with source_codes as (
  select distinct 'SNOMED' as vocabulary_id, snomed_code as code from src_condition
  union select distinct 'CVX', cvx_code from src_immunization
  union select 'LOINC', code from (values ('8480-6'), ('8462-4')) t(code)
), source_concepts as (
  select sc.vocabulary_id, sc.code, c.concept_id as source_concept_id, c.standard_concept
  from source_codes sc
  left join vocab.concept c on c.vocabulary_id = sc.vocabulary_id and c.concept_code = sc.code
)
select s.vocabulary_id, s.code,
       coalesce(s.source_concept_id, 0) as source_concept_id,
       coalesce(case when s.standard_concept = 'S' then s.source_concept_id end, t.concept_id, 0) as concept_id,
       coalesce(case when s.standard_concept = 'S' then c0.domain_id end, t.domain_id, c0.domain_id) as domain_id
from source_concepts s
left join vocab.concept c0 on c0.concept_id = s.source_concept_id
left join vocab.concept_relationship r
  on r.concept_id_1 = s.source_concept_id and r.relationship_id = 'Maps to' and s.standard_concept is distinct from 'S'
left join vocab.concept t on t.concept_id = r.concept_id_2 and t.standard_concept = 'S';
