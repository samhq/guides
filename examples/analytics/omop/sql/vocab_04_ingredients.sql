-- Part: OMOP vocabularies in practice. Drug exposures rolled up from products to ingredients
-- through the hierarchy, for five pain relievers.
-- database: gibleed
select a.concept_name                 as ingredient,
       count(distinct de.drug_concept_id) as products,
       count(distinct de.person_id)   as persons,
       count(*)                       as exposures
from drug_exposure de
join concept_ancestor ca on ca.descendant_concept_id = de.drug_concept_id
join concept a on a.concept_id = ca.ancestor_concept_id
where a.concept_class_id = 'Ingredient'
  and a.concept_id in (1112807, 1118084, 1124300, 1115008, 1177480)
group by a.concept_name
order by persons desc;
