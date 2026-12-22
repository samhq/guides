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

### Recording a diagnosis

When hypertension is first diagnosed, systems SHALL send a
[Clinic Hypertension Diagnosis](StructureDefinition-clinic-hypertension.html), with a code
from the [hypertension value set](ValueSet-hypertension.html) and the date of diagnosis.
Systems SHALL NOT send a new diagnosis at every visit: the diagnosis is recorded once,
and its clinical status is updated if it changes.

### Registering patients

Clinic apps SHALL register patients with a conditional create, using the clinic number:
`POST [base]/Patient` with the header `If-None-Exist: identifier=https://healthdataguides.com/ig/clinic/sid/clinic-number|[number]`.
The server creates the patient only if no patient has that clinic number, so a retried
request cannot create a duplicate.
