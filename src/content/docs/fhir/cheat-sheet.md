---
title: "Cheat sheet"
description: "Cheat sheet for the FHIR guide."
sidebar:
  order: 25
  label: "Cheat sheet"
---

```
CAPABILITIES   GET    [base]/metadata
READ           GET    [base]/Patient/123
VREAD          GET    [base]/Patient/123/_history/2
CREATE         POST   [base]/Patient                        (body: resource, no id)
COND. CREATE   POST   [base]/Patient   If-None-Exist: identifier=sys|val
UPDATE         PUT    [base]/Patient/123                    (body: whole resource with id)
SAFE UPDATE    PUT    [base]/Patient/123   If-Match: W/"2"
COND. UPDATE   PUT    [base]/Patient?identifier=sys|val
PATCH          PATCH  [base]/Patient/123                    (JSON Patch)
DELETE         DELETE [base]/Patient/123
HISTORY        GET    [base]/Patient/123/_history
SEARCH         GET    [base]/Observation?patient=123&code=http://loinc.org|4548-4&_sort=-date&_count=50
INCLUDE        GET    [base]/Observation?patient=123&_include=Observation:subject
REVERSE CHAIN  GET    [base]/Patient?_has:Observation:patient:code=http://loinc.org|4548-4
CHAIN          GET    [base]/Observation?subject:Patient.identifier=sys|val
TRANSACTION    POST   [base]                                (body: Bundle type=transaction)
EVERYTHING     GET    [base]/Patient/123/$everything
VALIDATE       POST   [base]/Patient/$validate
EXPAND         GET    [base]/ValueSet/$expand?url=...&filter=diab
BULK EXPORT    GET    [base]/Patient/$export   Prefer: respond-async

Headers:  Accept: application/fhir+json   Content-Type: application/fhir+json
Prefixes: eq ne gt lt ge le sa eb ap
Modifiers: :exact :contains :missing :not :text :in :not-in :above :below :identifier
```

## SMART App Launch ([Part 21](../smart-app-launch/))

```text
DISCOVER   GET  [iss]/.well-known/smart-configuration      → authorization_endpoint, token_endpoint, capabilities
AUTHORIZE  browser → authorization_endpoint?response_type=code&client_id&redirect_uri&scope&state&aud=[iss]
                     &code_challenge&code_challenge_method=S256[&launch]     (launch: EHR launch only)
CALLBACK   [redirect_uri]?code&state                       (check state first)
TOKEN      POST token_endpoint  grant_type=authorization_code&code&redirect_uri&client_id&code_verifier
REFRESH    POST token_endpoint  grant_type=refresh_token&refresh_token&client_id
BACKEND    POST token_endpoint  grant_type=client_credentials&scope=system/...
                     &client_assertion_type=urn:ietf:params:oauth:client-assertion-type:jwt-bearer&client_assertion=<JWT>
USE        Authorization: Bearer <access_token>
```

## Forms, v2, summaries, consent (Parts 24–27)

```text
FORM        Questionnaire.item: linkId, type, code, required, enableWhen, answerOption | answerValueSet
SDC         initialExpression (%patient), observationLinkPeriod, variable + calculatedExpression (%resource),
            observationExtract | definition | templateExtract | StructureMap
VALIDATE    POST [base]/QuestionnaireResponse/$validate     (the server needs the Questionnaire)
V2          MSH|^~\&|...  segments \r, fields |, repetitions ~, components ^, subcomponents &; PID-5.1 = family name
MLLP        0x0B message 0x1C 0x0D; reply ACK with MSA-1 AA (stored) | AE (error) | AR (rejected)
IPS         GET|POST [base]/Patient/[id]/$summary  → document Bundle, Composition type LOINC 60591-5
            required sections: allergies, medications, problems (when empty: emptyReason, or a SNOMED CT "no known" entry)
CONSENT     provision: type permit|deny, actor, action, purpose, period, class, securityLabel; nested = exceptions
PROVENANCE  target, recorded, activity, agent (who, onBehalfOf), entity; find it: ?_revinclude=Provenance:target
```

## Writing an IG ([Part 12](../writing-an-ig/))

```text
NEW PROJECT    sushi init MyIG                      (sushi-config.yaml, ig.ini, input/fsh, input/pagecontent)
COMPILE        sushi .                              (writes fsh-generated/resources/)
VALIDATE       java -jar validator_cli.jar ex.json -version 4.0.1 -ig fsh-generated/resources
FULL BUILD     java -jar input-cache/publisher.jar -ig .    (needs Jekyll; writes output/)
```

```text
Profile: MyPatient            Extension: MyExt              CodeSystem: MyCS     ValueSet: MyVS
Parent: Patient               Context: Patient              * #a "A"             * include codes from system MyCS
Id: my-patient                * value[x] only code          * #b "B"
* name 1..* MS
* identifier contains mrn 1..1          (after ^slicing.discriminator / ^slicing.rules)
* extension contains MyExt named myExt 0..1
* gender from MyVS (required)
* obeys my-1                  Invariant: my-1 / Expression: "<FHIRPath>" / Severity: #error

Instance: example-1 / InstanceOf: MyPatient / Usage: #example / * name.family = "Doe"
```

Designing for a setting ([Part 13](../designing-an-ig/)): requirements page (setting, actors, use cases, decisions) → `Logical:` model + `Mapping:` → profiles on a base IG (`dependencies:` in `sushi-config.yaml`) → value sets as rules (`include codes from system $sct where concept is-a #...`) → a CapabilityStatement with `kind = #requirements` (soft indexes `[+]`, `[=]`) → test each use case on a real server.

Choose the package `id`, the `canonical` (a URL you control) and `fhirVersion` first. Read `output/qa.html` before every release; never change a released version.
