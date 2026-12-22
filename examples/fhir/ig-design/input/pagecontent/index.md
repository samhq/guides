### About this guide

This is a small teaching implementation guide, written for Parts 12 and 13 of the
[Health Data Guides FHIR guide](https://healthdataguides.com/fhir/). It is not
meant for real use.

It defines how clinics in an imaginary network send **hypertension follow-up** data to
a district server, as set out on the [Requirements](requirements.html) page:

* **Patients**, with the clinic number every patient is given at registration
  ([Clinic Patient](StructureDefinition-clinic-patient.html), based on the IPS patient).
* **Blood pressure readings**, based on the core FHIR blood pressure profile, with
  who took the reading and in what position
  ([Clinic Blood Pressure](StructureDefinition-clinic-blood-pressure.html)).
* **Hypertension diagnoses**, based on the IPS condition
  ([Clinic Hypertension Diagnosis](StructureDefinition-clinic-hypertension.html)).
* **What the district server must support**
  ([District server](CapabilityStatement-district-server.html)), including one search
  parameter of its own ([position](SearchParameter-observation-position.html)).

The [logical model](StructureDefinition-HypertensionFollowUp.html) describes the data
as the clinics do, and maps each item to where it lives in FHIR. See
[Guidance](guidance.html) for how systems should use the profiles.
### Dependencies

{% include dependency-table.xhtml %}

### Cross-version analysis

{% include cross-version-analysis.xhtml %}

### Global profiles

{% include globals-table.xhtml %}

### Intellectual property statements

{% include ip-statements.xhtml %}
