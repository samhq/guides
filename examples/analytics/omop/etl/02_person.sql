-- ETL step 2: person. OMOP wants integer ids, so each FHIR patient id gets a number, and the
-- original id is kept in person_source_value. Race and ethnicity are not in our views: 0.
create or replace table person as
select row_number() over (order by patient_id)        as person_id,
       case gender when 'male' then 8507 when 'female' then 8532 else 0 end as gender_concept_id,
       year(birth_date)                               as year_of_birth,
       month(birth_date)                              as month_of_birth,
       day(birth_date)                                as day_of_birth,
       cast(birth_date as timestamp)                  as birth_datetime,
       0                                              as race_concept_id,
       0                                              as ethnicity_concept_id,
       patient_id                                     as person_source_value,
       gender                                         as gender_source_value
from src_patient;

create or replace table person_key as select person_id, person_source_value as patient_id from person;

create or replace table death as
select k.person_id, cast(p.deceased_at as date) as death_date, 32817 as death_type_concept_id
from src_patient p join person_key k using (patient_id)
where p.deceased_at is not null;
