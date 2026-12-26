-- Part: OMOP vocabularies in practice. Condition records of "Sinusitis" alone, and of "Sinusitis"
-- with every concept below it in the hierarchy. Counts only: for conditions the hierarchy is
-- SNOMED CT's, and the site does not print or commit lists of codes worked out from it.
-- database: gibleed
select count(*) filter (where co.condition_concept_id = a.concept_id) as records_for_concept,
       count(*) as records_with_descendants
from concept a
join concept_ancestor ca on ca.ancestor_concept_id = a.concept_id
join condition_occurrence co on co.condition_concept_id = ca.descendant_concept_id
where a.concept_name = 'Sinusitis' and a.vocabulary_id = 'SNOMED';
