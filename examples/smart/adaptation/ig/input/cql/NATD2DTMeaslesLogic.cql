/*
 * Library: NATD2DTMeaslesLogic (NAT.D2.DT.Measles)
 * The national measles decision logic for an example country that gives MCV1 at 9 months
 * and MCV2 at 18 months. Adapted from WHO's IMMZ.D2.DT.Measles.Ongoing transmission
 * (immunizations IG 1.0.0), which gives MCV2 at 15 months; WHO's recommendation allows
 * MCV2 at 15-18 months.
 * What changed: the MCV2 age, in the national inputs below and in three outputs and their
 * guidance. Everything else uses WHO's elements unchanged.
 *
 * Licence: CC BY-NC-SA 3.0 IGO (https://creativecommons.org/licenses/by-nc-sa/3.0/igo/), because
 * it adapts WHO's content: source copyright World Health Organization. Not MIT, unlike the rest
 * of this repository. This is an adaptation of WHO's SMART Guidelines immunizations IG 1.0.0.
 * It was not created by the World Health Organization (WHO); WHO is not responsible for its
 * content or accuracy and does not endorse it.
 */
library NATD2DTMeaslesLogic

using FHIR version '4.0.1'
include FHIRHelpers version '4.0.1'

include IMMZEncounterElements called Encounter
include IMMZD2DTMeaslesEncounterElements called WHO

parameter Today Date default Today()

context Patient

/*
@input: Client's age is less than 18 months (national; replaces WHO's 15 months)
*/
define "Client's age is less than 18 months":
  Encounter."Current Patient Age In Months" < 18

/*
@input: Client's age is more than or equal to 18 months (national; replaces WHO's 15 months)
*/
define "Client's age is more than or equal to 18 months":
  Encounter."Current Patient Age In Months" >= 18

/*
@dynamicValue: Guidance
*/
define "Guidance":
  case
    when "Client is not due for first dose of measles-containing vaccine (MCV1)" then "Client is not due for first dose of measles-containing vaccine (MCV1) Guidance"
    when "Client is due for MCV1" then "Client is due for MCV1 Guidance"
    when "Client is not due for MCV1" then "Client is not due for MCV1 Guidance"
    when "Client is not due for second dose of measles-containing vaccine (MCV2)" then "Client is not due for second dose of measles-containing vaccine (MCV2) Guidance"
    when "Client is due for MCV2" then "Client is due for MCV2 Guidance"
    when "Client is not due for MCV2" then "Client is not due for MCV2 Guidance"
    when "Measles primary series is complete" then "Measles primary series is complete Guidance"
    else ''
  end

define "Has Guidance":
  "Guidance" is not null and "Guidance" != ''

// MCV1: unchanged from WHO

define "Client is not due for first dose of measles-containing vaccine (MCV1)":
  WHO."Client's age is less than 9 months"

define "Client is not due for first dose of measles-containing vaccine (MCV1) Guidance":
  'Should not vaccinate client as client\'s age is less than 9 months.
Check for any vaccines due and inform the caregiver of when to come back for MCV1.'

define "Client is due for MCV1":
  WHO."No measles primary series doses were administered"
    and WHO."Client's age is more than or equal to 9 months"
    and WHO."No live vaccine was administered in the last 4 weeks"

define "Client is due for MCV1 Guidance":
  'Should vaccinate client with MCV1 as no measles doses were administered, client is within appropriate age range and no live vaccine administered in the past 4 weeks.
Check for contraindications.'

define "Client is not due for MCV1":
  WHO."No measles primary series doses were administered"
    and WHO."Client's age is more than or equal to 9 months"
    and WHO."Live vaccine was administered in the last 4 weeks"

define "Client is not due for MCV1 Guidance":
  'Should not vaccinate client with MCV1 as live vaccine was administered in the past 4 weeks.
Check for any vaccines due and inform the caregiver of when to come back for MCV1.'

// MCV2: national, at 18 months

define "Client is not due for second dose of measles-containing vaccine (MCV2)":
  WHO."MCV1 was administered"
    and "Client's age is less than 18 months"

define "Client is not due for second dose of measles-containing vaccine (MCV2) Guidance":
  'Should not vaccinate client with MCV2 as client\'s age is less than 18 months.
Check for any vaccines due and inform the caregiver of when to come back for MCV2.'

define "Client is due for MCV2":
  WHO."MCV1 was administered"
    and "Client's age is more than or equal to 18 months"
    and WHO."No live vaccine was administered in the last 4 weeks"

define "Client is due for MCV2 Guidance":
  'Should vaccinate client with MCV2 as client is within appropriate age range and no live vaccine administered in the past 4 weeks.
Check for contraindications.'

define "Client is not due for MCV2":
  WHO."MCV1 was administered"
    and "Client's age is more than or equal to 18 months"
    and WHO."Live vaccine was administered in the last 4 weeks"

define "Client is not due for MCV2 Guidance":
  'Should not vaccinate client with MCV2 as live vaccine was administered in the past 4 weeks.
Check for any vaccines due and inform the caregiver of when to come back for MCV2.'

// Unchanged from WHO

define "Measles primary series is complete":
  WHO."MCV2 was administered"

define "Measles primary series is complete Guidance":
  'Measles primary series is complete. Two measles primary series doses were administered.
Check if a measles supplementary dose is appropriate for the client.'
