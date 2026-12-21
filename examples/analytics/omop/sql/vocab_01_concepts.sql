-- Part: OMOP vocabularies in practice. Two concepts for the same idea: the standard SNOMED CT
-- concept, and the ICD-10-CM code that maps to it.
-- database: gibleed
select concept_id, concept_name, domain_id, vocabulary_id, concept_class_id,
       coalesce(standard_concept, '') as standard_concept, concept_code
from concept
where concept_id in (192671, 35208414)
order by concept_id;
