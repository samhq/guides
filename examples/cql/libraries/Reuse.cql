library Reuse version '1.0.0'

// Part 12's examples of functions and fluent functions, kept out of the measure library so that
// packaging the measure does not package them too.

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1' called FHIRHelpers
include DiabetesCare version '1.0.0' called DC

context Patient

define fluent function latest(observations List<Observation>):
  Last(observations O sort by (effective as dateTime).value)

define "Latest HbA1c Via Fluent":
  DC."HbA1c Tests".latest()

define function "Is Above"(value System.Quantity, threshold System.Quantity):
  value > threshold

define "Above 9 Check":
  "Is Above"(DC."Most Recent HbA1c Value", 9 '%')

// Part 13, "Raising a warning or an error": stop with a clear message if the latest HbA1c is not in %
define "Checked HbA1c Value":
  Message(DC."Most Recent HbA1c Value", DC."Most Recent HbA1c Value".unit != '%',
    'HBA1C-UNIT', 'Error', 'The most recent HbA1c is not in %')
