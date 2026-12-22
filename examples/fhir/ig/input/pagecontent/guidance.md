### Recording a reading

Systems that record blood pressure for clinic patients:

* SHALL send each reading as a [Clinic Blood Pressure](StructureDefinition-clinic-blood-pressure.html)
  observation, with systolic and diastolic values in mmHg.
* SHALL reference the patient as a [Clinic Patient](StructureDefinition-clinic-patient.html),
  and the person who took the reading as a Practitioner.
* SHOULD record the patient's position, using the
  [measurement positions](ValueSet-measurement-position.html) value set.

A reading whose systolic value is not higher than its diastolic value is
rejected by invariant `clinic-bp-1`: it is almost always a data entry error,
with the two values swapped.

### Must Support

Elements marked **Must Support** (S) must be filled in when the data is known,
and receiving systems must be able to store and display them.
