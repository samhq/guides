---
title: "Running a terminology server"
description: "When you need your own terminology server, the main options, running HAPI FHIR with your own code systems and maps, loading SNOMED CT, LOINC and ICD, and working offline."
sidebar:
  order: 11
  label: "11. Running a server"
---

The public servers used in this guide are for learning. A production system needs a terminology service it can depend on: always available, fast, holding the editions and versions your country uses, under licences that cover your use, and inside your own network if the data or the policy requires it. This part covers the options, shows a server running on your own machine, and explains how to work when there is no server at all.

## Do you need your own?

Use a shared national service if your country runs one: many do, or are building one, and it saves you from loading and updating content yourself. Australia's National Clinical Terminology Service, for example, runs a national FHIR terminology server holding the Australian SNOMED CT edition and other national content, and the Bangladesh Core FHIR implementation guide points implementers to a national terminology server for ICD-11 validation. Run your own when:

- there is no national service, or it does not hold what you need, such as your own local code systems and maps;
- the system must keep working when the internet does not;
- you need guaranteed performance, for example type-ahead search in a busy clinic;
- you need to control exactly which versions are in use, and when they change.

In a health information exchange built on the OpenHIE architecture, the terminology service is one of the shared registry services every facility's system calls ([HIE Part 2](../../hie/the-openhie-architecture/)); IHE's SVCM profile describes its FHIR operations.

Never point a production system at tx.fhir.org or another public demonstration server. They change without notice, carry no service guarantees, and do not license their content to you.

## The options

The servers you are most likely to meet, as of December 2026:

| Server | From | Licence | Strengths | Notes |
|---|---|---|---|---|
| **HAPI FHIR JPA server** | HAPI FHIR community, Smile Digital Health | Open source (Apache 2.0) | A full FHIR server with terminology operations; easy to run; loads your own code systems, value sets and maps; command-line loaders for SNOMED CT, LOINC and ICD-10 | Handles `is-a` filters and `$subsumes` on code systems loaded into it, once its search index is switched on (below), but its terminology documentation does not mention ECL (December 2026). This guide's SNOMED CT value sets are written in ECL, so use Snowstorm, Snowstorm Lite or Ontoserver for them |
| **Snowstorm** | SNOMED International | Open source (Apache 2.0) | Built for SNOMED CT: full ECL, multiple editions and extensions side by side, multilingual search; also hosts LOINC and ICD-10 | Powers the SNOMED CT browser; needs Elasticsearch; community support only |
| **Snowstorm Lite** | SNOMED International | Open source | A small, fast FHIR terminology server for SNOMED CT, aimed at search and offline use; supports a subset of ECL | Can download a release from MLDS automatically if you have access; check its repository for the software licence |
| **Ontoserver** | CSIRO (Australia) | Commercial | Full ECL, fast search, **syndication** to keep content up to date automatically; widely used for national services | Licence needed |
| **Open Concept Lab** (OCL) | Open Concept Lab | Open source (MPL 2.0) | Terminology *management*: authoring and publishing code systems, value sets and maps, with a FHIR interface; a digital public good; used with OpenMRS and national programmes | More a management platform than a high-performance SNOMED CT reasoner |
| **FHIRsmith** | Health Intersections | Open source (BSD 3-clause, Node.js) | The software behind tx.fhir.org (its `metadata` reported version 1.2.4 on 26 December 2026); hosts a very wide range of code systems | Built to support the FHIR community's tooling |

Others exist, including commercial products from health IT vendors. HL7's FHIR Terminology Ecosystem implementation guide publishes a set of test cases for terminology servers, and a list of servers that have passed them; it is a good place to start a comparison. Whichever you consider, test it with your own value sets and data: the operations are standard, but support for ECL, ICD-11, LOINC filters, text search and expansion parameters varies.

## Running HAPI FHIR with your own code systems

HAPI FHIR is the quickest way to see a terminology server you control. With Docker:

```bash
docker run -d --name hapi -p 127.0.0.1:8080:8080 \
  -e SPRING_APPLICATION_JSON='{"spring":{"jpa":{"properties":{"hibernate.search.enabled":true,"hibernate.search.backend.type":"lucene","hibernate.search.backend.analysis.configurer":"ca.uhn.fhir.jpa.search.HapiHSearchAnalysisConfigurers$HapiLuceneAnalysisConfigurer","hibernate.search.backend.directory.type":"local-heap","hibernate.search.backend.lucene_version":"lucene_current"}}}}' \
  hapiproject/hapi:v9.0.0-1
# wait until http://localhost:8080/fhir/metadata answers (about a minute)
```

`SPRING_APPLICATION_JSON` switches on HAPI's search index (Hibernate Search, kept in memory). HAPI FHIR 9.0.0 needs it for `$subsumes` and for `$expand` with an `is-a` filter on the code systems you load: without it, both answer with an `OperationOutcome` whose message ends `HSEARCH800001: Hibernate Search was not initialized.` (December 2026). After you load a code system, the index takes a moment to catch up: about 2 seconds for the guide's teaching codes in December 2026, but give it up to a minute before you rely on it. The workbench's `terminology` profile sets the same value.

:::note[In the workbench]
The `terminology` profile already runs this server; skip this command. See [running the examples](../../run-the-examples/).
:::

Load the capstone's clinic code system and map. Both are FHIR resources, so they are loaded with an ordinary `PUT`. The code system, `capstone/local/codesystem.json`, is short, and a few of its elements decide how a server treats it:

- `url` and `version` identify it, as for every canonical resource ([Part 8](../value-set-design/#versioning-and-pinning)).
- `caseSensitive: true` says that `mr` is not `MR`.
- `content: complete` says the file holds every code. Other values say it does not: `fragment` (some codes, for example a few codes from a large external system), `example`, `not-present` (the resource only describes a code system whose codes live elsewhere, as HL7's own entries for SNOMED CT and LOINC do), and `supplement` (extra names or properties for another code system's codes; [Part 12](../terminology-in-practice/#languages-and-local-names)). A server can only say "this code does not exist" for a `complete` code system.
- `count` is the number of concepts, and each `concept` has a `code` and a `display`. A concept can also have a `definition`, `designation`s (other names, in other languages) and `property` values, such as a status or a parent, declared once at the top in `property`.

The FHIR guide covers the CodeSystem, ValueSet and ConceptMap resources side by side ([FHIR guide, terminology](../../fhir/terminology/#codesystem-valueset-and-conceptmap)).

```bash
cd examples/terminology      # in a clone of github.com/samhq/guides
curl -s -X PUT -H "Content-Type: application/fhir+json" --data @capstone/local/codesystem.json \
  http://localhost:8080/fhir/CodeSystem/riverside-clinic
curl -s -X PUT -H "Content-Type: application/fhir+json" --data @capstone/local/conceptmap.json \
  http://localhost:8080/fhir/ConceptMap/riverside-clinic-to-standard
```

Now the server answers the standard operations for the clinic's codes. Look up a code:

```bash
curl -s -H "Accept: application/fhir+json" \
  "http://localhost:8080/fhir/CodeSystem/\$lookup?system=https://healthdataguides.com/terminology/CodeSystem/riverside-clinic&code=MR"
```

```json
{ "resourceType": "Parameters", "parameter": [
    { "name": "name", "valueString": "RiversideClinicCodes" },
    { "name": "version", "valueString": "1.0.0" },
    { "name": "display", "valueString": "Measles-rubella vaccine" },
    { "name": "abstract", "valueBoolean": false } ] }
```

Check a mistyped code, `MX`:

```bash
curl -s -H "Accept: application/fhir+json" \
  "http://localhost:8080/fhir/CodeSystem/\$validate-code?url=https://healthdataguides.com/terminology/CodeSystem/riverside-clinic&code=MX"
```

```json
{ "name": "result", "valueBoolean": false },
{ "name": "message", "valueString": "Unable to validate code https://healthdataguides.com/terminology/CodeSystem/riverside-clinic#MX - Code is not found in CodeSystem: https://healthdataguides.com/terminology/CodeSystem/riverside-clinic|1.0.0" }
```

And translate a code with the map, as shown in [Part 9](../mapping/#the-fhir-conceptmap): `DX-PIH` comes back as SNOMED CT `48194001 |Pregnancy-induced hypertension|`, with the equivalence `narrower`.

This is a useful pattern on its own: publish your local code systems and maps on a server, and every system that receives your data can look up your codes and translate them, using standard FHIR calls.

When you are done: `docker rm -f hapi`. (In the workbench the server belongs to the `terminology` profile; leave it running, or stop the profile with `docker compose --profile terminology down` in the `workbench` folder.)

## Loading SNOMED CT, LOINC and ICD

The big code systems are distributed as files in their own formats, and loaded with each server's tools:

- **SNOMED CT** comes as RF2 files, from SNOMED International's MLDS or your national release centre, under your Affiliate Licence ([Part 4](../snomed-ct-in-practice/#licensing)). Snowstorm imports RF2 through its own API; Snowstorm Lite can download it from MLDS for you; HAPI FHIR's command-line tool uploads it with `hapi-fhir-cli upload-terminology -u http://snomed.info/sct`.
- **LOINC** comes as a zip file from loinc.org, with a free account. Snowstorm and HAPI FHIR load it with the HAPI command-line tool. LOINC's download format has changed over the years, so check your server's documentation for the release you have.
- **ICD-10** is available from WHO in ClaML (XML) format, which the HAPI tool can load. **ICD-11** is easiest through WHO's own ICD-API container ([Part 6](../icd-10-and-icd-11/#running-the-icd-api-yourself)), which also has a pre-release FHIR interface.

Plan for updates from the start. The SNOMED CT International Edition is released every month, LOINC twice a year, ICD-11 every year. A server loaded once and never updated slowly goes wrong. Ontoserver's syndication, Snowstorm Lite's MLDS download and a scheduled job for the rest are all ways to keep up.

## Offline use and expansions done in advance

Some systems cannot reach any terminology server: a mobile app used in villages without coverage, a clinic system during a network outage. They can still use terminology correctly, if the work is done in advance:

- **Expand value sets in advance**, on a server, and ship the expansions with the application. The application checks membership and shows displays from the stored expansion. The capstone's `validate.py --offline` works this way, from a file of expected codes. It keeps no SNOMED CT lists, because they come from SNOMED CT's hierarchy ([Part 4](../snomed-ct-in-practice/#licensing)), so for a SNOMED CT code it answers *not checked* rather than guessing.
- **Keep ICD-11 codes with their titles and URIs.** An ICD-11 expansion kept offline keeps each code with its title and its URI, as WHO's licence asks ([Part 6](../icd-10-and-icd-11/#licence)). The capstone's `expected/codes.json` stores each ICD-11 entry as its short code, entity id, title and URI.
- **Store the expansion's metadata** with it: the timestamp and the `used-codesystem` versions. Then you know what the application is using, and when it is stale.
- **Refresh on a schedule**, whenever the device is online, and when the value set or a code system changes.
- **Know the limits.** An expansion answers “is this code in the set?” and “what is its display?”. It cannot answer questions about codes outside it, check a post-coordinated expression, or test subsumption for arbitrary codes.

Implementation guides often ship expansions for this reason. The WHO SMART Guidelines immunisation implementation guide includes pre-computed expansions in its value sets, so that decision logic can run without a terminology server ([WHO SMART Guidelines guide](../../smart/implementing-l3-in-software/)).

Do not assume a FHIR server will use a stored expansion for you. HAPI FHIR 9.0.0, tested in December 2026 with the capstone's measles vaccine value set and its expansion stored inside it, still tried to expand the value set itself for `$validate-code`, and failed because it did not hold SNOMED CT; a value set holding only an expansion fared no better. Check how your server treats stored expansions before you rely on them, or do the membership check in your own code.

## Things to try

1. Give a clinic code a Bangla name. With the workbench's HAPI server running and the clinic code system loaded (above), add a designation and load it again, from `examples/terminology`:

   ```bash
   jq '(.concept[] | select(.code == "MR")) += {"designation": [{"language": "bn", "value": "হাম-রুবেলা টিকা"}]}' \
     capstone/local/codesystem.json > /tmp/codesystem-bn.json
   curl -s -X PUT -H "Content-Type: application/fhir+json" --data @/tmp/codesystem-bn.json \
     http://localhost:8080/fhir/CodeSystem/riverside-clinic > /dev/null
   curl -s -G -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem/\$lookup" \
     --data-urlencode "system=https://healthdataguides.com/terminology/CodeSystem/riverside-clinic" \
     --data-urlencode "code=MR" --data-urlencode "displayLanguage=bn" | python3 -m json.tool --no-ensure-ascii
   ```

   Undo by loading the original again with the `PUT` from this part.

   <details><summary>What you should see</summary>

   The answer has a `designation` with `language` `bn` and the Bangla name, while `display` stays *Measles-rubella vaccine*, even though you asked for Bangla. HAPI 9.0.0 returns the name but does not choose it for you, so an application that wants local names reads the designations ([Part 12](../terminology-in-practice/#languages-and-local-names)).

   </details>

2. Ask the local server what it holds. First try `curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/metadata?mode=terminology"`, then search its code systems: `curl -s -H "Accept: application/fhir+json" "http://localhost:8080/fhir/CodeSystem?_elements=url,version"`. Does it hold LOINC?

   <details><summary>What you should see</summary>

   The first request returns an ordinary `CapabilityStatement`: HAPI 9.0.0 ignores `mode=terminology` and lists no code systems, unlike tx.fhir.org ([Part 10](../terminology-server-operations/#first-ask-the-server-what-it-has)). The search answers the question: `total` 2, the clinic's code system and the guide's teaching codes, and no LOINC. A fresh HAPI server knows only what was loaded into it; for LOINC, SNOMED CT or ICD you would load their releases as described above. That is why the capstone's `expand.py` fails against this server ([Part 13](../capstone/#things-to-try)).

   </details>

## Sources

- HAPI FHIR, documentation and Docker image `hapiproject/hapi` ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/), [hub.docker.com](https://hub.docker.com/r/hapiproject/hapi)); command line tool, `upload-terminology` ([hapifhir.io](https://hapifhir.io/hapi-fhir/docs/tools/hapi_fhir_cli.html)).
- SNOMED International, *Snowstorm* ([github.com/IHTSDO/snowstorm](https://github.com/IHTSDO/snowstorm)) and its FHIR API guide; *Snowstorm Lite* ([github.com/IHTSDO/snowstorm-lite](https://github.com/IHTSDO/snowstorm-lite)); *Terminology services* ([implementation.snomed.org](https://www.implementation.snomed.org/terminology-services)).
- CSIRO, *Ontoserver* ([ontoserver.csiro.au](https://ontoserver.csiro.au/)); Metke-Jimenez A, et al. *Ontoserver: a syndicated terminology server.* J Biomed Semantics 2018;9:24 ([PMC6142703](https://pmc.ncbi.nlm.nih.gov/articles/PMC6142703/)).
- Open Concept Lab ([openconceptlab.org](https://openconceptlab.org/), [github.com/OpenConceptLab](https://github.com/OpenConceptLab)); Digital Public Goods Alliance registry entry ([digitalpublicgoods.net](https://digitalpublicgoods.net/r/open-concept-lab)).
- tx.fhir.org `metadata`, reporting FHIRsmith 1.2.4 on 26 December 2026; FHIRsmith source ([github.com/HealthIntersections/FHIRsmith](https://github.com/HealthIntersections/FHIRsmith)).
- HL7, *FHIR Terminology Ecosystem IG*, approved servers and test cases ([build.fhir.org](https://build.fhir.org/ig/HL7/fhir-tx-ecosystem-ig/en/approved-servers.html)).
- Australian Digital Health Agency and CSIRO, which deliver the National Clinical Terminology Service together, *National Terminology Server* ([healthterminologies.gov.au](https://www.healthterminologies.gov.au/implementing-in-software/terminology-as-a-service/national-terminology-server/)).
- Bangladesh Core FHIR Implementation Guide, terminology infrastructure ([fhir.dghs.gov.bd](https://fhir.dghs.gov.bd/core/spec2.html)).
- The capstone's code system and map loaded on HAPI FHIR v9.0.0, the stored-expansion test, and the search index setting (with and without it), December 2026.
