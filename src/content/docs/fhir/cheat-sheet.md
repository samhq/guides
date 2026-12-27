---
title: "Cheat sheet"
description: "Cheat sheet for the FHIR guide."
sidebar:
  order: 31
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
SEARCH         GET    [base]/Observation?patient=123&code=http://loinc.org|4548-4&status=final,amended,corrected&_sort=-date&_count=50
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
Modifiers: :exact :contains :missing :not :text :in :not-in :above :below :of-type :identifier
```

## SMART App Launch ([Part 22](../smart-app-launch/))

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

## Forms, v2, summaries, consent ([Part 27](../forms/) to [Part 30](../consent-and-provenance/))

```text
FORM        Questionnaire.item: linkId, type, code, required, enableWhen, answerOption | answerValueSet
SDC         initialExpression (%patient), observationLinkPeriod, variable + calculatedExpression (%resource),
            observationExtract | definition | templateExtract | StructureMap
VALIDATE    POST [base]/QuestionnaireResponse/$validate     (the server needs the Questionnaire)
V2          MSH|^~\&|...  segments \r, fields |, repetitions ~, components ^, subcomponents &; PID-5.1 = family name
MLLP        0x0B message 0x1C 0x0D; reply ACK with MSA-1 AA (stored) | AE (error) | AR (rejected)
IPS         GET|POST [base]/Patient/[id]/$summary  → document Bundle, Composition type LOINC 60591-5
            required sections: allergies, medications, problems (when empty: emptyReason, or a SNOMED CT "no known" entry)
CONSENT     provision (R4): root has no type; nested rules: type permit|deny, actor, action, purpose, period, class, securityLabel
PROVENANCE  target, recorded, activity, agent (who, onBehalfOf), entity; find it: ?_revinclude=Provenance:target
```

## Matching, subscriptions, bulk data, server care ([Part 15](../beyond-basic-rest/), [Part 19](../your-own-server/), [Part 20](../subscriptions-and-bulk-data/))

```text
MATCH       POST [base]/Patient/$match  (Parameters: resource, onlyCertainMatches, count) → search.score + match-grade
SUBSCRIBE   POST [base]/Subscription  criteria=<search>, channel.type=rest-hook, endpoint, payload, header; status requested → active
EXPORT      GET  [base]/$export?_type=...&_since=...  Prefer: respond-async → 202 + Content-Location
            poll Content-Location: 202 (Retry-After) … 200 manifest → output[].url → NDJSON
REINDEX     POST [base]/$reindex  (HAPI; after a new SearchParameter)
EXPUNGE     POST [base]/Patient/[id]/$expunge  (HAPI; removes deleted resources and history for good)
```

## Offline sync ([Part 31](../offline-first-apps/))

```text
FIRST SYNC  GET [base]/Patient?_tag=<catchment>&_count=50  (Cache-Control: no-cache; follow next on the same server)
            marker = the first page's Bundle.meta.lastUpdated  (the server's clock, never the device's)
DOWNLOAD    never overwrite a record the outbox has an unsent change for: keep the device copy and its base
UPLOAD      POST [base] transaction, one per visit; every new resource: urn:uuid fullUrl + device identifier + ifNoneExist
UPDATE      PUT  [base]/Patient/[id]  If-Match: W/"<base version>"  → 409/412: read, three-way merge, retry
CHANGES     GET  [base]/Patient?_tag=<catchment>&_lastUpdated=gt<marker>  (changed only; no deletes)
DELETES     GET  [base]/Patient?_id=<held ids>&_elements=id; read each id missing from it: 410 Gone = deleted
            (Patient/_history?_since= sees deletes too, but returns every patient on the server: a trusted backend's tool)
```

## Securing a server ([Part 23](../securing-a-server/))

```text
EVERY REQUEST   token present → active (introspection or signature) → not expired, right audience
                → scopes cover the interaction (r s c u d) → resources in the token's patient compartment
SEARCH          an allow-list of parameters per type; _include, _revinclude, _has, chains reach other patients
REFUSE          batches, operations, history unless checked; someone else's id → 404, not 403
WRITES          every reference to a patient in the body is the token's patient, in every form the server accepts
TOOLS           HAPI AuthorizationInterceptor (rules) and consent interceptor (filtering); a gateway in front
401             WWW-Authenticate: Bearer (+ error="invalid_token" only when a token was sent)
AUDIT           who, what, answer; reviewed by a person
```

## Writing an IG ([Part 12](../writing-an-ig/))

```text
NEW PROJECT    sushi init MyIG                      (sushi-config.yaml, ig.ini, input/fsh, input/pagecontent; delete _build.sh and _build.bat)
COMPILE        sushi .                              (writes fsh-generated/resources/)
VALIDATE       validator ex.json -version 4.0.1 -ig fsh-generated/resources   (workbench; else java -jar validator_cli.jar)
FULL BUILD     publisher -ig .    (workbench; else java -jar input-cache/publisher.jar; needs Jekyll; writes output/)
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
