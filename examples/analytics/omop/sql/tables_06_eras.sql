-- Part: OMOP tables in practice. Occurrences against eras: how many separate records and how
-- many eras each of the most common conditions has, across everyone.
-- database: gibleed
with occ as (
  select condition_concept_id, count(*) as occurrences from condition_occurrence group by 1
), era as (
  select condition_concept_id, count(*) as eras, sum(condition_occurrence_count) as occurrences_in_eras
  from condition_era group by 1
)
select c.concept_name, occ.occurrences, era.eras, era.occurrences_in_eras
from occ
join era using (condition_concept_id)
join concept c on c.concept_id = occ.condition_concept_id
order by occ.occurrences desc
limit 6;
