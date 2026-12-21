-- Part: OMOP tables in practice. Condition records whose source code differs from the
-- standard concept they were mapped to.
-- database: gibleed
select co.condition_source_value                          as source_value,
       co.condition_source_concept_id                     as source_concept_id,
       s.vocabulary_id                                    as source_vocabulary,
       co.condition_concept_id                            as concept_id,
       c.concept_name,
       c.vocabulary_id                                    as vocabulary,
       count(*)                                           as records
from condition_occurrence co
join concept c on c.concept_id = co.condition_concept_id
left join concept s on s.concept_id = co.condition_source_concept_id
where co.condition_source_concept_id <> co.condition_concept_id
group by all
order by records desc;
