-- Part: OMOP tables in practice. Who is in the database: persons by gender, with birth years.
-- database: gibleed
select c.concept_name     as gender,
       count(*)           as persons,
       min(year_of_birth) as born_from,
       max(year_of_birth) as born_to
from person p
join concept c on c.concept_id = p.gender_concept_id
group by c.concept_name
order by c.concept_name;
