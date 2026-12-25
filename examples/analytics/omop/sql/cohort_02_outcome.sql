-- Part: cohorts. Gastrointestinal bleeding during each cohort's time at risk, as a count and
-- an incidence rate per 1,000 person-years. Uses the cohort table built by cohort_01.
-- database: gibleed
--
-- A person is at risk of a first bleed only until it happens, so each person's time at risk ends
-- at the earlier of their first bleed and the end of their cohort period. People who had a bleed
-- before they entered the cohort are left out: the outcome is a new bleed.
with bleed as (
  select person_id, condition_start_date
  from condition_occurrence
  where condition_concept_id in (
    select descendant_concept_id from concept_ancestor where ancestor_concept_id = 192671)
),
prior as (
  select distinct c.subject_id, c.cohort_definition_id
  from cohort c
  join bleed b on b.person_id = c.subject_id and b.condition_start_date < c.cohort_start_date
),
first_bleed as (
  select c.subject_id, c.cohort_definition_id, min(b.condition_start_date) as bleed_date
  from cohort c
  join bleed b
    on b.person_id = c.subject_id
   and b.condition_start_date between c.cohort_start_date and c.cohort_end_date
  group by c.subject_id, c.cohort_definition_id
),
at_risk as (
  select c.cohort_definition_id, c.subject_id, f.bleed_date,
         datediff('day', c.cohort_start_date, coalesce(f.bleed_date, c.cohort_end_date)) + 1 as days_at_risk
  from cohort c
  left join first_bleed f on f.subject_id = c.subject_id and f.cohort_definition_id = c.cohort_definition_id
  where not exists (select 1 from prior p
                    where p.subject_id = c.subject_id and p.cohort_definition_id = c.cohort_definition_id)
)
select case cohort_definition_id when 1 then 'celecoxib new users' else 'diclofenac new users' end as cohort,
       (select count(*) from cohort c2 where c2.cohort_definition_id = a.cohort_definition_id) - count(*)
         as excluded_prior_bleed,
       count(*) as persons,
       round(sum(days_at_risk) / 365.25, 1) as person_years_at_risk,
       count(bleed_date) as persons_with_bleed,
       round(1000 * count(bleed_date) / (sum(days_at_risk) / 365.25), 1) as bleeds_per_1000_person_years
from at_risk a
group by cohort_definition_id
order by cohort_definition_id;
