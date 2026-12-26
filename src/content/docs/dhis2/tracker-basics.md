---
title: "Tracker basics"
description: "Tracker is DHIS2's model for data about individuals over time: tracked entities, programmes, stages, enrolments and events. This part explains the model, reads and validates real tracker data, and shows how tracker data becomes aggregate numbers."
sidebar:
  order: 9
  label: "9. Tracker basics"
---

So far every number has been an aggregate: a count for a place and a period. **Tracker** is DHIS2's model for data about **individuals**: a child followed through their vaccinations, a woman through pregnancy, a patient through TB treatment. You may never send tracker data from an integration, but you need to understand it, because many of the aggregate numbers in a national HMIS start life as tracker records, and because people will ask whether your integration should send individual records instead of counts.

## The objects

Tracker has five main objects. Here they are, with the demo's Child Programme as the example:

```mermaid
flowchart LR
  TET["Tracked entity type<br/><b>Person</b>"] --> TE["Tracked entity<br/><b>a child</b><br/>attributes: name, sex"]
  TE --> EN["Enrollment<br/><b>in Child Programme</b><br/>enrolled 2026-02-10"]
  P["Program<br/><b>Child Programme</b>"] --> EN
  P --> S1["Program stage<br/><b>Birth</b>"]
  P --> S2["Program stage<br/><b>Baby Postnatal</b>"]
  EN --> E1["Event<br/>Birth, 2026-02-10<br/>weight, BCG dose"]
  EN --> E2["Event<br/>Baby Postnatal, 2026-11-12<br/><b>MCH Measles dose = true</b>"]
  S1 -.-> E1
  S2 -.-> E2
```

- A **tracked entity type** is a kind of thing that can be tracked. In December 2026 the demo had nine (the count changes as the demo changes), among them *Person*, *Malaria Entity*, *Focus area* and *Lab sample*. Most programmes track persons.
- A **tracked entity** is one individual. It has **attributes** that describe it across programmes: first name, last name, gender, a unique ID. In older DHIS2 versions and documentation it is called a TEI, a tracked entity instance.
- A **program** defines a workflow. A program *with registration* (a tracker program) follows tracked entities over time. A program *without registration* (an event program) records standalone, anonymous events.
- A **program stage** is a step in the program, such as *Birth* or *Baby Postnatal*. Each stage has its own form, made of **tracker data elements** (domain type `TRACKER`, from [Part 4](../data-elements-data-sets-and-periods/#data-elements)). A stage can be repeatable, allowing several events.
- An **enrollment** links a tracked entity to a program, with an enrollment date and a status (active, completed, cancelled).
- An **event** is one occurrence of a stage for an enrollment: a visit, on a date, at an org unit, with data values.

Measles appears here as *MCH Measles dose* (`FqlgKAG8HOu`), a yes/no data element in the Baby Postnatal stage (`ZzYYXq4fJie`). Compare that with the aggregate *Measles doses given*: one is a fact about one child's visit, the other a count for a facility and month.

## Reading tracker data

The tracker API lives under `/api/tracker`. Older endpoints such as `/api/trackedEntityInstances` and `/api/events` were deprecated in 2.39 and removed in 2.42, so tutorials that use them no longer work.

List tracked entities enrolled in a program at an org unit:

```bash
curl -sg -u $AUTH "$DHIS2/api/tracker/trackedEntities?program=IpHINAT79UW&orgUnits=DiszpKrYNg8&pageSize=1&fields=trackedEntity,trackedEntityType,orgUnit,attributes[displayName,value],enrollments[enrollment,status,enrolledAt]" | python3 -m json.tool
```

```json
{
  "trackedEntities": [
    {
      "trackedEntity": "PQfMcpmXeFE",
      "trackedEntityType": "nEenWmSyUEp",
      "orgUnit": "DiszpKrYNg8",
      "attributes": [
        { "displayName": "Gender", "value": "Male" },
        { "displayName": "First name", "value": "John" },
        { "displayName": "Last name", "value": "Kelly" }
      ],
      "enrollments": [ { "enrollment": "JMgRZyeLWOo", "status": "ACTIVE", "enrolledAt": "2026-03-06T00:00:00.000" } ]
    }
  ]
}
```

(The names are fictional demo data. In a real instance, this is personal health information.)

Events can be queried directly, and filtered on data values. Baby Postnatal events at Ngelehun CHC where a measles dose was given:

```bash
curl -sg -u $AUTH "$DHIS2/api/tracker/events?program=IpHINAT79UW&programStage=ZzYYXq4fJie&orgUnit=DiszpKrYNg8&filter=FqlgKAG8HOu:eq:true&pageSize=1&fields=event,trackedEntity,enrollment,occurredAt,status,dataValues[dataElement,value]"
```

```json
{
  "events": [
    {
      "event": "L1J3DUtK2hX",
      "status": "ACTIVE",
      "enrollment": "ld0PCa4FGfq",
      "trackedEntity": "qx4yw1EuxmW",
      "occurredAt": "2026-01-29T00:00:00.000",
      "dataValues": [
        { "dataElement": "GQY2lXrypjO", "value": "0" },
        { "dataElement": "FqlgKAG8HOu", "value": "true" },
        "..."
      ]
    }
  ]
}
```

## Writing tracker data, safely

Tracker data is written with one endpoint, `POST /api/tracker`, which takes a nested payload. A new child, enrolled in the Child Programme, with one postnatal visit where a measles dose was given:

```json
{
  "trackedEntities": [
    {
      "trackedEntity": "Kj6vYde4LHh",
      "trackedEntityType": "nEenWmSyUEp",
      "orgUnit": "DiszpKrYNg8",
      "attributes": [
        { "attribute": "w75KJ2mc4zz", "value": "Aminata" },
        { "attribute": "zDhUuAYrxNC", "value": "Kamara" },
        { "attribute": "cejWyOfXge6", "value": "Female" }
      ],
      "enrollments": [
        {
          "enrollment": "Hy4zQ2pT7cN",
          "program": "IpHINAT79UW",
          "orgUnit": "DiszpKrYNg8",
          "enrolledAt": "2026-02-10",
          "occurredAt": "2026-02-10",
          "events": [
            {
              "event": "Wq8nT3rLs5D",
              "programStage": "ZzYYXq4fJie",
              "orgUnit": "DiszpKrYNg8",
              "occurredAt": "2026-11-12",
              "status": "COMPLETED",
              "dataValues": [ { "dataElement": "FqlgKAG8HOu", "value": "true" } ]
            }
          ]
        }
      ]
    }
  ]
}
```

The client chooses the UIDs (get fresh ones from `GET /api/system/id`). That lets a retried request update the same records instead of creating duplicates.

Save the payload above as `tracker.json` in a scratch folder of its own, outside the repository, and run the next commands there:

```bash
mkdir -p /tmp/dhis2-part9 && cd /tmp/dhis2-part9
```

Validate it without saving, with `importMode=VALIDATE`. Nothing is stored, so this is safe on the public demo:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @tracker.json "$DHIS2/api/tracker?importMode=VALIDATE&async=false"
```

```json
{"status":"OK","validationReport":{"errorReports":[],"warningReports":[]},"stats":{"created":0,"updated":0,"deleted":0,"ignored":0,"total":0},"bundleReport":{"typeReportMap":{}}}
```

Change the measles value to `"yes please"`, in a copy, and validate the copy:

```bash
sed 's/"value": "true"/"value": "yes please"/' tracker.json > tracker-bad.json
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @tracker-bad.json "$DHIS2/api/tracker?importMode=VALIDATE&async=false"
```

```json
{"status":"ERROR","validationReport":{"errorReports":[{"message":"DataElement `BOOLEAN` is not valid: `Value type is BOOLEAN but the value `yes please` is not.`.","errorCode":"E1302","trackerType":"EVENT","uid":"Wq8nT3rLs5D","args":["BOOLEAN","Value type is BOOLEAN but the value `yes please` is not."]}],"warningReports":[]},"stats":{"created":0,"updated":0,"deleted":0,"ignored":3,"total":3}}
```

One bad event value, three objects ignored: the tracked entity, the enrollment and the event. That is the default **atomicMode** `ALL`, everything or nothing, the same idea you met for aggregate data in [Part 8](../aggregate-data-exchange/#all-or-nothing-atomic).

A few defaults catch people out:

| Parameter | Tracker default | Meaning |
|---|---|---|
| `async` | `true` | the import runs as a background job unless you say `async=false` |
| `importStrategy` | `CREATE_AND_UPDATE` | creates new objects and updates existing ones; choose `CREATE` to refuse updates |
| `atomicMode` | `ALL` | one error rejects the whole payload; `OBJECT` rejects only the bad objects |
| `importMode` | `COMMIT` | `VALIDATE` checks without saving |

The 2.43 documentation gives `CREATE` as the default `importStrategy`; 2.43.3 does not behave that way. Without the parameter, a plain `POST /api/tracker` can change a person's record that already exists. Two validate-only requests show it. They store nothing, so they are safe on the public demo. The payload, `examples/dhis2/dryruns/p9-existing-entity.json`, names the tracked entity read in "Reading tracker data" above (`PQfMcpmXeFE`), which already exists. From the root of the guides repository:

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @examples/dhis2/dryruns/p9-existing-entity.json "$DHIS2/api/tracker?importMode=VALIDATE&async=false"
```

```json
{"status":"OK","validationReport":{"errorReports":[],"warningReports":[]},"stats":{"created":0,"updated":0,"deleted":0,"ignored":0,"total":0},"bundleReport":{"typeReportMap":{}}}
```

```bash
curl -s -u $AUTH -H "Content-Type: application/json" \
  -d @examples/dhis2/dryruns/p9-existing-entity.json "$DHIS2/api/tracker?importMode=VALIDATE&async=false&importStrategy=CREATE"
```

```json
{"status":"ERROR","validationReport":{"errorReports":[{"message":"TrackedEntity: `PQfMcpmXeFE`, already exists.","errorCode":"E1002","trackerType":"TRACKED_ENTITY","uid":"PQfMcpmXeFE","args":["PQfMcpmXeFE"]}],"warningReports":[]},"stats":{"created":0,"updated":0,"deleted":0,"ignored":1,"total":1}}
```

With no `importStrategy` the existing tracked entity is accepted: it would be updated. With `importStrategy=CREATE` the same payload is refused with `E1002`, "already exists" (HTTP 409). The new child above was accepted with no `importStrategy` too, so the default both creates and updates. Send `importStrategy=CREATE` when a request must never change records that already exist. `python3 examples/dhis2/dryruns/run.py` sends both requests and checks these answers; CI runs it against a copy of the demo.

## From tracker to aggregate

Health programmes need aggregate numbers, so tracker data is constantly turned into counts. Three mechanisms do it:

1. **Program indicators** ([Part 7](../indicators/)) count or sum tracker values in analytics. The demo's *Measles doses* program indicator (`XfYhemMQWiI`) sums MCH Measles dose across Baby Postnatal events. Across Sierra Leone it gives 1,014 doses for the third quarter of 2026.
2. **Aggregate data exchange** ([Part 8](../aggregate-data-exchange/)) runs program indicators on a schedule and stores the results as aggregate data values, for example in Measles doses given, so that HMIS indicators and validation rules can use them.
3. **Your own integration**, if the individual records live outside DHIS2. That is the situation of the capstone: the records are in a FHIR server, and your code does the counting.

Note what the program indicator does *not* do: it does not split doses into Fixed/Outreach and <1y/>1y, because the Child Programme does not record those things in the same way. Turning individual records into an aggregate data element always needs a mapping for each cell. It is the same mapping problem as [Part 6](../category-model-in-practice/), whether the records come from DHIS2 tracker or from FHIR.

## Should an integration send individual records?

Sometimes a ministry asks for case-based data instead of counts: individual vaccination records into a DHIS2 immunisation tracker, say. That is a bigger decision than it looks:

- **Privacy.** Individual records are personal health information. Sending them needs a legal basis, an agreement and safeguards that counts do not ([analytics and privacy guide, Part 8](../../analytics/privacy-principles/)).
- **Identity.** You must match people across systems so a child is not registered twice. That usually needs a national ID or a client registry, a service that matches each registration against the people it already knows and gives each person one lasting identifier ([HIE guide, Part 9](../../hie/the-client-registry/)).
- **Access control.** Tracker has its own rules: which org units a user may search, program **ownership** (which facility is responsible for an enrollment), and sharing settings.
- **Volume and synchronisation.** Records change, merge and get corrected. Keeping two record systems in step is much harder than sending monthly totals.

If the goal is an indicator in the HMIS, aggregate data is usually the right answer, and it is what the rest of this guide assumes. If the goal is a shared individual record, look at FHIR-based exchange, where DHIS2 also has tools ([Part 12](../dhis2-and-fhir/)).

## Things to try

1. How many tracker programs (with registration) and event programs (without) does the demo have?

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/programs?filter=programType:eq:WITH_REGISTRATION&fields=id&pageSize=1"
   curl -sg -u $AUTH "$DHIS2/api/programs?filter=programType:eq:WITHOUT_REGISTRATION&fields=id&pageSize=1"
   ```

   In December 2026, 7 and 7 (read the pagers' `total`).

   </details>

2. The ministry wants measles doses counted from tracker events, not sent by your integration. Which DHIS2 object does that, and what stays your job?

   <details><summary>What you should see</summary>

   A **program indicator** (or an event-to-aggregate process the HMIS team runs) counts the events. Your job moves upstream: getting the right events into tracker, with the right dates, org units and data elements, because the program indicator counts whatever is there.

   </details>

## Sources

- DHIS2 release notes: deprecated features, and 2.42 breaking changes (old tracker endpoints removed) ([dhis2-releases](https://github.com/dhis2/dhis2-releases/blob/master/releases/2.42/README.md)).
- DHIS2 2.43 Web API documentation, *Tracker*: tracker objects, import parameters, import summary, error codes, export endpoints and access control ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/tracker.html)).
- Tracker metadata, records and validation responses recorded on the public demo, DHIS2 2.43.3, December 2026; the `importStrategy` pair rechecked there on 25 December 2026, and the two validations of `tracker.json` on 26 December 2026.
