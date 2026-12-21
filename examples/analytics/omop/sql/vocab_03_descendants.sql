-- Part: OMOP vocabularies in practice. Everything below "Sinusitis" in the hierarchy, and how
-- many condition records each descendant has.
-- database: gibleed
select ca.min_levels_of_separation as levels_below,
       d.concept_id, d.concept_name,
       (select count(*) from condition_occurrence co where co.condition_concept_id = d.concept_id) as records
from concept_ancestor ca
join concept a on a.concept_id = ca.ancestor_concept_id
join concept d on d.concept_id = ca.descendant_concept_id
where a.concept_name = 'Sinusitis' and a.vocabulary_id = 'SNOMED'
order by levels_below, d.concept_name;
