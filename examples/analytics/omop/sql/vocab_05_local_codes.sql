-- Part: OMOP vocabularies in practice. Mapping a clinic's own codes with source_to_concept_map.
-- The local codes are invented; the targets are standard concepts in the sample.
-- database: gibleed
with source_to_concept_map(source_code, source_vocabulary_id, source_code_description, target_concept_id) as (
  values ('TEMP-O', 'CLINIC_LAB', 'Temperature, oral', 3006322),
  ('HB', 'CLINIC_LAB', 'Haemoglobin', 3000963),
  ('FLU-VAX', 'CLINIC_LAB', 'Seasonal flu jab', 40213154),
  ('XRAY-CH', 'CLINIC_LAB', 'Chest X-ray', 0)
)
select m.source_code, m.source_code_description, m.target_concept_id,
       coalesce(c.concept_name, '(no match)') as target_name,
       coalesce(c.domain_id, '') as domain,
       coalesce(c.standard_concept, '') as standard_concept
from source_to_concept_map m
left join concept c on c.concept_id = m.target_concept_id and m.target_concept_id <> 0
order by m.source_code;
