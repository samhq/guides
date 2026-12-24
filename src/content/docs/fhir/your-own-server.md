---
title: "Running your own server and getting test data"
description: "A local FHIR server takes one Docker command, and realistic synthetic patients take one more. With both, you can experiment freely without touching anyone’s real data."
sidebar:
  order: 19
  label: "19. Your own server"
---

A local FHIR server takes one Docker command, and realistic synthetic patients take one more. With both, you can experiment freely without touching anyone’s real data.

## A local HAPI FHIR server in two minutes

```bash
docker run -d --name fhir -p 127.0.0.1:8080:8080 hapiproject/hapi:v9.0.0-1
```

:::note[In the workbench]
The `fhir` profile already runs this server, with IPS installed; skip this command. See [running the examples](../../run-the-examples/).
:::

Wait about a minute for it to start, then:

```bash
curl -s http://localhost:8080/fhir/metadata | head -c 300
```

The tag pins a version (HAPI FHIR 9.0.0), which is what this guide's labs, Part 13 and the capstone were tested with; `latest` changes under you. Your base URL is `http://localhost:8080/fhir`. There is also a simple web interface at `http://localhost:8080`. By default this image uses an embedded H2 database inside the container, so the data disappears when you remove the container. For anything longer-lived, configure PostgreSQL through the [hapi-fhir-jpaserver-starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter) project, which documents every setting.

## Other servers worth knowing

| Server | Notes |
| --- | --- |
| HAPI FHIR JPA Server | Open source, Java. The most common choice for learning and many production systems. |
| Blaze | Open source, focused on fast search and CQL evaluation; popular in research |
| Medplum | Open source, TypeScript; a developer platform with apps, auth and workflows on top of FHIR |
| Microsoft FHIR Server | Open source, .NET; the engine behind Azure’s managed service |
| Firely Server | Commercial, .NET; strong validation and profile support |
| Aidbox | Commercial, with a free development licence; supports R4, R5 and R6 ballot versions |
| Google Cloud Healthcare API, Azure Health Data Services, AWS HealthLake | Managed cloud FHIR stores |

All of them speak the same REST API, but they differ in search coverage, conditional operations, Subscriptions, validation and security. Read each one’s CapabilityStatement and documentation before choosing.

## Synthetic patients with Synthea

[Synthea](https://github.com/synthetichealth/synthea) generates realistic but fake patient histories: births, diseases, visits, medications and lab results over a lifetime. It outputs FHIR R4 transaction Bundles, one per patient.

```bash
# Requires Java
curl -L -O https://github.com/synthetichealth/synthea/releases/download/master-branch-latest/synthea-with-dependencies.jar
java -jar synthea-with-dependencies.jar -p 20
```

The Bundles appear in `output/fhir/`. Load them into your server. Load the `hospitalInformation*` and `practitionerInformation*` files first, because the patient Bundles reference them:

```bash
for f in output/fhir/hospitalInformation*.json output/fhir/practitionerInformation*.json; do
  curl -s -X POST http://localhost:8080/fhir -H 'Content-Type: application/fhir+json' --data @"$f" > /dev/null
done
for f in output/fhir/[A-Z]*_*.json; do
  curl -s -X POST http://localhost:8080/fhir -H 'Content-Type: application/fhir+json' --data @"$f" > /dev/null
done
```

Synthea’s default population is American, with US codes such as RxNorm. That is fine for learning the API. For local realism, you would generate data that matches your own country’s profiles and terminology. Synthea's software is Apache 2.0 and the project describes the generated records as public domain; the SNOMED CT, LOINC and RxNorm codes inside them still carry their own terms ([terminologies guide](../../terminology/)).

## Testing tools

- **The HL7 validator** ([Part 11](../validation-and-fhirpath/)) for checking the data you produce.
- **Inferno**, an open-source test suite, best known for testing US Core and SMART App Launch conformance.
- **Touchstone**, a hosted testing platform used at Connectathons.
- **Connectathons**: HL7’s regular testing events, where implementers test their systems against each other. They are the fastest way to learn how real systems behave.
