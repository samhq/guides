-- Part: OMOP tables in practice. How long each person is observed for.
-- database: gibleed
with periods as (
  select person_id,
         count(*) as periods,
         sum(datediff('day', observation_period_start_date, observation_period_end_date)) as days
  from observation_period
  where person_id in (select person_id from person)
  group by person_id
)
select count(*)                          as persons,
       max(periods)                      as most_periods_per_person,
       round(min(days) / 365.25, 1)      as shortest_years,
       round(median(days) / 365.25, 1)   as median_years,
       round(max(days) / 365.25, 1)      as longest_years
from periods;
