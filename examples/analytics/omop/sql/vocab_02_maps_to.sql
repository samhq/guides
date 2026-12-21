-- Part: OMOP vocabularies in practice. Following "Maps to" from a source code to its standard
-- concept. Run on the ETL vocabulary (both samples' concepts).
-- database: vocab
select s.vocabulary_id  as source_vocabulary,
       s.concept_code   as source_code,
       s.concept_name   as source_name,
       t.concept_id     as standard_concept_id,
       t.concept_name   as standard_name,
       t.domain_id      as domain
from concept s
join concept_relationship r on r.concept_id_1 = s.concept_id and r.relationship_id = 'Maps to'
join concept t on t.concept_id = r.concept_id_2
where s.vocabulary_id in ('ICD10CM', 'SNOMED', 'NDC')
  and s.concept_id <> t.concept_id
order by s.vocabulary_id, s.concept_code;
