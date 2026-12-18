---
title: "Cheat sheet"
description: "Cheat sheet for the FHIR guide."
sidebar:
  order: 21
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
