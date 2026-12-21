-- Part: cohorts. Gastrointestinal bleeding during each cohort's time at risk, as a count and
-- an incidence rate per 1,000 person-years. Uses the cohort table built by cohort_01.
-- database: gibleed
with outcome as (
  select distinct co.person_id, c.cohort_definition_id
  from cohort c
  join condition_occurrence co
    on co.person_id = c.subject_id
   and co.condition_start_date between c.cohort_start_date and c.cohort_end_date
  where co.condition_concept_id in (
    select descendant_concept_id from concept_ancestor where ancestor_concept_id = 192671)
)
select case c.cohort_definition_id when 1 then 'celecoxib new users' else 'diclofenac new users' end as cohort,
       count(*) as persons,
       round(sum(datediff('day', c.cohort_start_date, c.cohort_end_date) + 1) / 365.25, 1) as person_years,
       count(o.person_id) as persons_with_bleed,
       round(1000 * count(o.person_id) / (sum(datediff('day', c.cohort_start_date, c.cohort_end_date) + 1) / 365.25), 1)
         as bleeds_per_1000_person_years
from cohort c
left join outcome o on o.person_id = c.subject_id and o.cohort_definition_id = c.cohort_definition_id
group by c.cohort_definition_id
order by c.cohort_definition_id;
