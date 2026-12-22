### About this guide

This is a small teaching implementation guide, written for Part 12 of the
[Health Data Guides FHIR guide](https://healthdataguides.com/fhir/). It is not
meant for real use.

It defines how clinics in an imaginary network record two things:

* **Patients**, with the clinic number every patient is given at registration
  ([Clinic Patient](StructureDefinition-clinic-patient.html)).
* **Blood pressure readings**, based on the core FHIR blood pressure profile, with
  who took the reading and in what position
  ([Clinic Blood Pressure](StructureDefinition-clinic-blood-pressure.html)).

See [Guidance](guidance.html) for how systems should use them, and
[Artifacts](artifacts.html) for everything the guide defines.

### Dependencies

{% include dependency-table.xhtml %}

### Cross-version analysis

{% include cross-version-analysis.xhtml %}

### Global profiles

{% include globals-table.xhtml %}

### Intellectual property statements

{% include ip-statements.xhtml %}
