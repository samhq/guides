-- ETL step 3: clinical events. Each record goes to the table of its standard concept's domain.
-- Codes with no mapping keep concept_id 0 and their source value, in the table their FHIR
-- resource suggests. 32817 = "EHR", 32818 = "EHR administration record" (type concepts).
create or replace table staged_condition as
select k.person_id, m.concept_id, m.source_concept_id, c.snomed_code as source_value,
       coalesce(m.domain_id, 'Condition') as domain_id,
       cast(c.onset_at as date) as start_date, cast(c.abated_at as date) as end_date
from src_condition c
join person_key k using (patient_id)
join code_map m on m.vocabulary_id = 'SNOMED' and m.code = c.snomed_code
where c.onset_at is not null;

create or replace table condition_occurrence as
select row_number() over (order by person_id, start_date, source_value) as condition_occurrence_id,
       person_id, concept_id as condition_concept_id, start_date as condition_start_date,
       end_date as condition_end_date, 32817 as condition_type_concept_id,
       source_value as condition_source_value, source_concept_id as condition_source_concept_id
from staged_condition
where domain_id = 'Condition' or concept_id = 0;

create or replace table observation as
select row_number() over (order by person_id, start_date, source_value) as observation_id,
       person_id, concept_id as observation_concept_id, start_date as observation_date,
       32817 as observation_type_concept_id,
       source_value as observation_source_value, source_concept_id as observation_source_concept_id
from staged_condition
where domain_id = 'Observation' and concept_id <> 0;

create or replace table drug_exposure as
select row_number() over (order by k.person_id, i.occurred_at, i.cvx_code) as drug_exposure_id,
       k.person_id, m.concept_id as drug_concept_id,
       cast(i.occurred_at as date) as drug_exposure_start_date,
       cast(i.occurred_at as date) as drug_exposure_end_date,
       32818 as drug_type_concept_id,
       i.cvx_code as drug_source_value, m.source_concept_id as drug_source_concept_id
from src_immunization i
join person_key k using (patient_id)
join code_map m on m.vocabulary_id = 'CVX' and m.code = i.cvx_code
where i.status = 'completed' and i.occurred_at is not null;

-- One FHIR blood pressure Observation holds two values; OMOP stores one row per value.
-- 8876 = millimetre of mercury (UCUM).
create or replace table measurement as
select row_number() over (order by k.person_id, b.measured_at, v.code) as measurement_id,
       k.person_id, m.concept_id as measurement_concept_id,
       cast(b.measured_at as date) as measurement_date, b.measured_at as measurement_datetime,
       32817 as measurement_type_concept_id,
       v.value as value_as_number, 8876 as unit_concept_id, 'mm[Hg]' as unit_source_value,
       v.code as measurement_source_value, m.source_concept_id as measurement_source_concept_id
from src_blood_pressure b
join person_key k using (patient_id)
cross join lateral (values ('8480-6', b.systolic_mmhg), ('8462-4', b.diastolic_mmhg)) v(code, value)
join code_map m on m.vocabulary_id = 'LOINC' and m.code = v.code
where b.status in ('final', 'amended', 'corrected') and v.value is not null;
