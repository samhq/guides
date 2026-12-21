-- Part: cohorts. Who is in each cohort, by sex and age at entry (in ten-year bands). Counts below 5 are shown as
-- "<5", as they would be before sharing (see Part 10, Releasing aggregates).
-- database: gibleed
with members as (
  select c.cohort_definition_id, g.concept_name as sex,
         ((extract(year from c.cohort_start_date) - p.year_of_birth) // 10) * 10 as decade
  from cohort c
  join person p on p.person_id = c.subject_id
  join concept g on g.concept_id = p.gender_concept_id
)
select case cohort_definition_id when 1 then 'celecoxib new users' else 'diclofenac new users' end as cohort,
       sex, cast(decade as varchar) || ' to ' || cast(decade + 9 as varchar) as age_at_entry,
       case when count(*) < 5 then '<5' else cast(count(*) as varchar) end as persons
from members
group by cohort_definition_id, sex, decade
order by cohort_definition_id, sex, decade;
