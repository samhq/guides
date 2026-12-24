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

In the workbench, Synthea is already installed: run `synthea -p 20`. Elsewhere, with Java, download the release the guide was tested with:

```bash
curl -L -O https://github.com/synthetichealth/synthea/releases/download/v4.0.0/synthea-with-dependencies.jar
java -jar synthea-with-dependencies.jar -p 20
```

`-p 20` asks for 20 living patients. Synthea also keeps the records of anyone who died during their simulated lives, so it reports a few more ("You've just generated 25 patients!" in one run). The Bundles appear in `output/fhir/`. Load them into your server. Load the `hospitalInformation*` and `practitionerInformation*` files first, because the patient Bundles reference them:

```bash
for f in output/fhir/hospitalInformation*.json output/fhir/practitionerInformation*.json; do
  curl -s -X POST http://localhost:8080/fhir -H 'Content-Type: application/fhir+json' --data @"$f" > /dev/null
done
for f in output/fhir/[A-Z]*_*.json; do
  curl -s -X POST http://localhost:8080/fhir -H 'Content-Type: application/fhir+json' --data @"$f" > /dev/null
done
```

Loading 20 patients takes a minute or two and adds about 100 MB to the server's database. Later labs still pass with these patients loaded, but some counts in their output are larger than the pages show, because they now include Synthea's data.

Synthea’s default population is American, with US codes such as RxNorm. That is fine for learning the API. For local realism, you would generate data that matches your own country’s profiles and terminology. Synthea's software is Apache 2.0 and the project describes the generated records as public domain; the SNOMED CT, LOINC and RxNorm codes inside them still carry their own terms ([terminologies guide](../../terminology/)).

## Running HAPI for real

The starter image is configured for trying things out. Four things change when a server holds data someone depends on. `server/admin.sh` in `examples/fhir` runs the commands in this section against the local server, with checks, and CI runs it (from `examples/fhir`: `sh server/admin.sh`; it takes a couple of minutes).

### A real database

The image's H2 database lives inside the container and is meant for testing. For anything else, point HAPI at **PostgreSQL** with environment variables (or the same keys in its `application.yaml`):

```yaml
services:
  fhir:
    image: hapiproject/hapi:v9.0.0-1
    environment:
      spring.datasource.url: jdbc:postgresql://db:5432/hapi
      spring.datasource.username: hapi
      spring.datasource.password: ${HAPI_DB_PASSWORD}
      spring.datasource.driverClassName: org.postgresql.Driver
      spring.jpa.properties.hibernate.dialect: ca.uhn.fhir.jpa.model.dialect.HapiFhirPostgresDialect
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: hapi
      POSTGRES_USER: hapi
      POSTGRES_PASSWORD: ${HAPI_DB_PASSWORD}
    volumes: [hapi-db:/var/lib/postgresql/data]
volumes:
  hapi-db:
```

The password comes from the environment, never from the file. This configuration is not run by the guide's CI, so check it against the starter project's documentation for your version; back the database up as you would any other.

### Search parameters of your own, and reindexing

A server indexes each resource for its search parameters when the resource is stored. Add a **SearchParameter** later and the resources already stored have no index entries for it. `server/searchparameter-preferred-script.json` defines a search on the preferred script extension from [Part 12](../writing-an-ig/):

```bash
curl -s "http://localhost:8080/fhir/Patient?preferred-script=Beng"                     # 400: unknown parameter
curl -s -X PUT "http://localhost:8080/fhir/SearchParameter/preferred-script" \
  -H 'Content-Type: application/fhir+json' --data @server/searchparameter-preferred-script.json
```

HAPI reloads its search parameters about once a minute, and by default then schedules a **reindex** of the resources the new parameter applies to, so the search starts finding existing patients a minute or two later. Other servers, or HAPI with that setting (`hapi.fhir.mark_resources_for_reindexing_upon_search_parameter_change`) off, need the reindex started by hand:

```bash
curl -s -X POST "http://localhost:8080/fhir/\$reindex" -H 'Content-Type: application/fhir+json' \
  -d '{"resourceType":"Parameters","parameter":[{"name":"url","valueString":"Patient?"}]}'
```

It answers that the job has been accepted, with a URL to poll. On a large database a reindex takes hours: plan new search parameters like database migrations.

### The search cache

HAPI keeps the results of a search for a minute and answers an identical search from that copy. That is why the labs send `Cache-Control: no-cache` when they need fresh results:

```text
== The search cache
ok   the same search again, within a minute: the cached answer: 0
ok   with Cache-Control: no-cache: the new patient: 1
```

The setting is `hapi.fhir.reuse_cached_search_results_millis`. A server that applications poll heavily benefits from it; one whose clients must see their own writes at once may not.

### Erasing for good

A delete hides a resource but keeps its history ([Part 7](../the-rest-api/#things-to-try)). For an erasure request, where the law requires the data to be gone, HAPI has **`$expunge`**, which removes deleted resources and old versions from the database:

```bash
curl -s -X POST "http://localhost:8080/fhir/Patient/2721/\$expunge" -H 'Content-Type: application/fhir+json' \
  -d '{"resourceType":"Parameters","parameter":[{"name":"expungeDeletedResources","valueBoolean":true},
       {"name":"expungePreviousVersions","valueBoolean":true}]}'
```

```text
== Erasing for good
ok   after a delete, the history still has both versions: 2
ok   $expunge removes them: 2
ok   afterwards the server has never heard of it: 404
```

`$expunge` cannot be undone, so lock it down: on a real server only an administrator, and only through a recorded process, may call it. It removes the data from the FHIR server only; copies in backups, exports and other systems need their own process. Two related settings matter on a busy server: `hapi.fhir.allow_multiple_delete`, off by default, which is why a conditional delete that matches several resources is refused ([Part 16](../labs-curl/)), and the referential integrity checks that refuse to delete a resource others point at.

## Testing tools

- **The HL7 validator** ([Part 11](../validation-and-fhirpath/)) for checking the data you produce.
- **Inferno**, an open-source test suite, best known for testing US Core and SMART App Launch conformance.
- **Touchstone**, a hosted testing platform used at Connectathons.
- **Connectathons**: HL7’s regular testing events, where implementers test their systems against each other. They are the fastest way to learn how real systems behave.

## Things to try

1. Run `sh server/admin.sh` twice in a row. Does the second run take as long, and why?

   <details><summary>What you should see</summary>

   It is quicker: the SearchParameter already exists and its index entries are there, so the search finds patients at once. On a fresh server, HAPI first has to load the new parameter and reindex. The script's checks pass either way, because they wait for the result rather than for a fixed time.

   </details>

2. After `$expunge`, is the patient gone from everywhere?

   <details><summary>What you should see</summary>

   From the FHIR server's database, yes. Not from backups, exports already made, systems that copied the data, or logs that recorded requests. An erasure process lists all of these, and keeps a record that the erasure happened.

   </details>

## Sources

- HAPI FHIR JPA Server Starter, its Docker image `hapiproject/hapi:v9.0.0-1` and its settings in `application.yaml` ([github.com/hapifhir/hapi-fhir-jpaserver-starter](https://github.com/hapifhir/hapi-fhir-jpaserver-starter)).
- Synthea v4.0.0 ([github.com/synthetichealth/synthea](https://github.com/synthetichealth/synthea)), Apache 2.0.
