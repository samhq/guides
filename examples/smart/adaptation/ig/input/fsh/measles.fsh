// National measles decision, adapted from WHO's IMMZ.D2.DT.Measles.Ongoing transmission
// (SMART Guidelines immunizations IG 1.0.0, copyright World Health Organization).
// Licence: CC BY-NC-SA 3.0 IGO, like the content it adapts; not MIT, unlike the rest of this
// repository. This is an adaptation of WHO's SMART Guidelines immunizations IG 1.0.0. It was not created by the World Health Organization (WHO); WHO is not responsible for its content or accuracy and does not endorse it.

Alias: $who = http://smart.who.int/immunizations
Alias: $pdtype = http://terminology.hl7.org/CodeSystem/plan-definition-type
Alias: $libtype = http://terminology.hl7.org/CodeSystem/library-type

Instance: NATD2DTMeaslesLogic
InstanceOf: Library
Title: "NAT.D2.DT.Measles logic"
Description: "The national measles decision logic: WHO's ongoing-transmission logic with MCV2 at 18 months."
Usage: #definition
* url = "https://healthdataguides.com/ig/national-immz/Library/NATD2DTMeaslesLogic"
* name = "NATD2DTMeaslesLogic"
* version = "0.1.0"
* status = #draft
* type = $libtype#logic-library
* relatedArtifact[+].type = #derived-from
* relatedArtifact[=].resource = "http://smart.who.int/immunizations/Library/IMMZD2DTMeaslesOngoingTransmissionLogic|1.0.0"
* relatedArtifact[+].type = #depends-on
* relatedArtifact[=].resource = "http://smart.who.int/immunizations/Library/IMMZD2DTMeaslesEncounterElements|1.0.0"
// The IG Publisher replaces this with the CQL in input/cql, translated to ELM.
* content[+].id = "ig-loader-NATD2DTMeaslesLogic.cql"

Instance: NATD2DTMeasles
InstanceOf: PlanDefinition
Title: "NAT.D2.DT.Measles"
Description: "Determine if the client is due for a measles vaccination according to the national schedule: MCV1 at 9 months, MCV2 at 18 months."
Usage: #definition
// The same profiles as WHO's decision tables: a CPG recommendation definition that is
// shareable and publishable under CRMI (Part 7). WHO's plans state their capability with
// cpg-knowledgeCapability, an extension from CPG 1.0.0 that CPG 2.0.0 no longer defines; this
// uses its replacement from the FHIR extensions pack, as WHO's libraries do, and states all
// three capabilities the profiles' rules ask for.
* meta.profile[+] = "http://hl7.org/fhir/uv/cpg/StructureDefinition/cpg-recommendationdefinition"
* meta.profile[+] = "http://hl7.org/fhir/uv/crmi/StructureDefinition/crmi-shareableplandefinition"
* meta.profile[+] = "http://hl7.org/fhir/uv/crmi/StructureDefinition/crmi-publishableplandefinition"
* extension[+].url = "http://hl7.org/fhir/StructureDefinition/cqf-knowledgeCapability"
* extension[=].valueCode = #computable
* extension[+].url = "http://hl7.org/fhir/StructureDefinition/cqf-knowledgeCapability"
* extension[=].valueCode = #shareable
* extension[+].url = "http://hl7.org/fhir/StructureDefinition/cqf-knowledgeCapability"
* extension[=].valueCode = #publishable
* url = "https://healthdataguides.com/ig/national-immz/PlanDefinition/NATD2DTMeasles"
* name = "NATD2DTMeasles"
* version = "0.1.0"
* status = #draft
* experimental = false
* publisher = "Health Data Guides"
* description = "Determine if the client is due for a measles vaccination according to the national schedule: MCV1 at 9 months, MCV2 at 18 months."
* type = $pdtype#eca-rule
* relatedArtifact[+].type = #derived-from
* relatedArtifact[=].resource = "http://smart.who.int/immunizations/PlanDefinition/IMMZD2DTMeaslesOngoingTransmission|1.0.0"
* relatedArtifact[+].type = #citation
* relatedArtifact[=].citation = "National immunization schedule (example): MCV1 at 9 months, MCV2 at 18 months."
* library = Canonical(NATD2DTMeaslesLogic)

// Every dynamic value WHO's plan sets is carried over, so the requests come out the same way.
* action[+].title = "Determine if the client is due for MCV1."
* action[=].condition[+].kind = #applicability
* action[=].condition[=].expression.language = #text/cql-identifier
* action[=].condition[=].expression.expression = "Client is due for MCV1"
* action[=].definitionCanonical = "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTMR"
* action[=].dynamicValue[+].path = "status"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "'draft'"
* action[=].dynamicValue[+].path = "intent"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "'proposal'"
* action[=].dynamicValue[+].path = "medication"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "Concept { codes: { Code { system: 'http://smart.who.int/immunizations/CodeSystem/IMMZ.Z', code: 'DE9', display: 'Measles-containing vaccines' } }, display: 'Measles-containing vaccines' }"

* action[+].title = "Determine if the client is due for MCV2, at 18 months."
* action[=].condition[+].kind = #applicability
* action[=].condition[=].expression.language = #text/cql-identifier
* action[=].condition[=].expression.expression = "Client is due for MCV2"
* action[=].definitionCanonical = "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTMR"
* action[=].dynamicValue[+].path = "status"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "'draft'"
* action[=].dynamicValue[+].path = "intent"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "'proposal'"
* action[=].dynamicValue[+].path = "medication"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "Concept { codes: { Code { system: 'http://smart.who.int/immunizations/CodeSystem/IMMZ.Z', code: 'DE9', display: 'Measles-containing vaccines' } }, display: 'Measles-containing vaccines' }"

* action[+].title = "Show guidance for the client."
* action[=].condition[+].kind = #applicability
* action[=].condition[=].expression.language = #text/cql-identifier
* action[=].condition[=].expression.expression = "Has Guidance"
* action[=].definitionCanonical = "http://smart.who.int/immunizations/ActivityDefinition/IMMZD2DTCR"
* action[=].dynamicValue[+].path = "status"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "'active'"
* action[=].dynamicValue[+].path = "payload.contentString"
* action[=].dynamicValue[=].expression.language = #text/cql-identifier
* action[=].dynamicValue[=].expression.expression = "Guidance"
* action[=].dynamicValue[+].path = "category.coding"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "Code { system: 'http://terminology.hl7.org/CodeSystem/communication-category', code: 'alert' }"
* action[=].dynamicValue[+].path = "priority"
* action[=].dynamicValue[=].expression.language = #text/cql-expression
* action[=].dynamicValue[=].expression.expression = "Code { system: 'http://hl7.org/fhir/request-priority', code: 'routine' }"
