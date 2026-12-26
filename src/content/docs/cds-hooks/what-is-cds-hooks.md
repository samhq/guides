---
title: "What CDS Hooks is"
description: "The problem CDS Hooks solves, the three parties in every exchange, one hook call from start to end, and where CDS Hooks fits beside SMART apps, CQL and FHIR's clinical reasoning."
sidebar:
  order: 1
  label: "1. What CDS Hooks is"
---

**Clinical decision support** (CDS) is software that helps a clinician make a decision about a patient: a warning that two medicines interact, a reminder that a vaccine is due, a suggestion to check kidney function before a dose. It is decades old. For most of that time, it was built into each electronic health record (EHR) system, by the company that sold it. A hospital that wanted a new rule had to wait for its EHR company to add it, and a good rule written for one EHR could not run in another.

**CDS Hooks** separates the two. The EHR keeps doing what it does, and at certain moments in the clinician's work it calls out, over HTTP, to a decision support service that anyone can build. The service answers with **cards**, and the EHR shows them. The same service can work with any EHR that speaks CDS Hooks.

CDS Hooks is an HL7 standard. (HL7 International is the standards body that also publishes FHIR.) It began in the SMART on FHIR community, and HL7 published its first release, 1.0, as a **Standard for Trial Use** (STU): a standard ready for real use, that may still change between releases after feedback. Release 2.0 added system actions, feedback, override reasons and a few smaller fields. The current published version is **2.0.1** ("STU 2 Release 2"), which changed only the way the specification is published. HL7 tests a draft by **ballot**, a formal round of review and voting, and release 3.0 is in ballot: HL7 has published `3.0.0-ballot`, the "R3 Normative Ballot", dated 15 December 2025. It is largely **normative**: parts that will no longer change in ways that break existing implementations. [Part 17](../in-production/#cds-hooks-30) says what that means for this guide.

## The three parties

Every exchange involves three parties.

| Party | What it is | In this guide |
|---|---|---|
| **CDS client** | The system the clinician is using, usually an EHR. It decides when to call, sends the call, and shows the cards. | A make-believe EHR in Python |
| **CDS service** | A web service that receives the call, decides, and answers with cards. | A Node.js service with two rules |
| **FHIR server** | Where the patient's data lives. The client may send data with the call; the service may also read the FHIR server. | HAPI FHIR, on your computer |

The client and the FHIR server usually belong to the same organisation: a hospital's EHR and its FHIR API. The service may belong to the same organisation, to a company selling decision support, to a payer, or to a public health agency.

## What happens in one call

Here is the blood pressure rule from this guide, from the moment a clinician opens Asha's chart.

```mermaid
sequenceDiagram
    participant C as Clinician
    participant EHR as EHR (CDS client)
    participant S as CDS service
    participant F as FHIR server
    Note over EHR,S: Once, at set-up
    EHR->>S: GET /cds-services
    S-->>EHR: services, hooks, prefetch
    Note over C,F: Each time the hook fires
    C->>EHR: opens a chart
    EHR->>F: prefetch queries
    F-->>EHR: blood pressures, medicines
    EHR->>S: POST /cds-services/bp-follow-up
    S-->>EHR: cards
    EHR->>C: shows the card
    C->>EHR: accepts a suggestion
    EHR->>EHR: drafts a ServiceRequest
    EHR->>S: POST .../feedback
    C->>EHR: signs the draft order
    EHR->>F: saves the signed ServiceRequest
```

1. **Discovery.** Ahead of time, the client asks the service what it offers. The answer lists each service, the **hook** it answers to, and the data it would like sent with each call.
2. **The hook fires.** A hook is a named moment in the clinician's work. `patient-view` fires when a chart is opened. `order-sign` fires when orders are about to be signed.
3. **Prefetch.** The client reads the data the service asked for from its FHIR server, so the service does not have to.
4. **The call.** The client sends a POST with the hook's name, its **context** (who the user is, which patient, which draft orders), the prefetched data, and a signed token proving who is calling.
5. **Cards.** The service runs its logic and answers with zero or more cards. No cards is a normal answer: it means there is nothing to say.
6. **Acting on a card.** The clinician reads the card, and can accept a **suggestion** (here, a draft order for a review, which the clinician then signs like any other order), follow a **link**, or dismiss the card with a reason.
7. **Feedback.** The client tells the service what happened to its card, so the service's owners can see whether it helps.

The whole exchange must be quick. The specification says a service should answer in about 500 milliseconds, because the clinician is waiting.

## What a card looks like

This is the card the service returns for Asha, shortened (the full one is in [Part 7](../cards/)):

```json
{
  "uuid": "d28e42bd-a4a5-43d2-b851-e874b6b7878b",
  "summary": "Blood pressure at or above 140/90 at the last two readings, with no treatment",
  "indicator": "warning",
  "detail": "The last two readings were **148/91** on 2026-12-12 and **152/94** on 2026-11-12. ...",
  "source": { "label": "Riverside Clinic decision support (example)" },
  "suggestions": [
    { "label": "Book a blood pressure review in two weeks", "isRecommended": true, "actions": ["..."] },
    { "label": "Start amlodipine 5 mg once a day", "actions": ["..."] }
  ],
  "links": [
    { "label": "Hypertension in adults (NICE guideline NG136)", "url": "https://www.nice.org.uk/guidance/ng136", "type": "absolute" }
  ]
}
```

The service says *what* to show. The EHR decides *how*: a banner, a side panel, a pop-up for critical cards. Two EHRs can show the same card quite differently.

## Where it fits

CDS Hooks is one piece among several standards for decision support. It helps to know what each one does.

| Standard | What it does | Its guide |
|---|---|---|
| **FHIR** | The data: patients, observations, orders, as JSON resources over a REST API. Every CDS Hooks call carries FHIR resources. | [FHIR](../../fhir/) |
| **SMART App Launch** | Opens a separate app inside the EHR, with the patient in context and an access token. A card's link can launch one. | [FHIR Part 22](../../fhir/smart-app-launch/) |
| **CDS Hooks** | Calls a service at a moment in the workflow and shows its answer as cards. | this guide |
| **CQL** | A language for clinical logic: "the last two readings in the past year". A service can be written in it, as this guide's is. | [CQL](../../cql/) |
| **PlanDefinition and `$apply`** | FHIR resources that hold a rule as shareable content, and an operation that runs it. A service can run them. | [Part 15](../plandefinition-and-apply/), and [WHO SMART Guidelines](../../smart/decision-support/) |

A useful way to remember the difference: **SMART App Launch** is for when the clinician chooses to open something. **CDS Hooks** is for when the system should speak up on its own. The two work together: a card can say "this patient's blood pressure is high" and link to a SMART app that shows the readings on a chart.

**When CDS Hooks is the wrong tool.** Every call crosses the network and must come back within about half a second. That assumes a reliable connection between the EHR and the service. In clinics with intermittent or slow connectivity, common in low- and middle-income countries, decision support runs on the device instead: the rules travel as content (PlanDefinitions and CQL) and the app evaluates them offline. The [WHO SMART Guidelines guide](../../smart/decision-support/) works this way. CDS Hooks suits a connected EHR calling services it can reach reliably.

CDS Hooks says nothing about *how* the service decides. A service can use CQL, ordinary code, a machine learning model or a lookup table. This guide uses CQL for the rules, so you can see them written as clinical logic, and ordinary code for everything around them.

## Who uses it

CDS Hooks is supported by major EHR systems and used in production. A few examples you will meet:

- **Payers' rules at the point of ordering.** The Da Vinci project (an HL7 project of US payers and providers) has a Coverage Requirements Discovery specification that uses the `order-sign` and `order-select` hooks to tell a clinician, while ordering, whether a payer (an insurer or a public programme that pays for care) needs prior authorisation (its approval before the care is given) or more documentation. In the United States this is now regulation: the Interoperability and Prior Authorization rule of CMS (the Centers for Medicare & Medicaid Services, CMS-0057-F) requires many payers to run prior authorisation APIs from 1 January 2027, and the HTI-4 rule of the ONC (the Office of the National Coordinator for Health Information Technology) added certification criteria for EHRs that name CDS Hooks 2.0.1 and Da Vinci's specifications ([Part 17](../in-production/#where-it-is-used)).
- **Public health and guidelines.** The US Centers for Disease Control and Prevention published its opioid prescribing guideline as computable content that CDS Hooks services can run.
- **Drug safety, screening reminders and care gaps,** inside hospitals and from decision support companies.

[Where to learn more](../where-to-learn-more/) links to each of these.

## What you will build

By [Part 16](../capstone/) you will have:

- a **CDS service** in Node.js with two rules written in CQL, which checks the caller's signed token, uses prefetch or fetches what is missing, returns cards with suggestions, links and a system action, and records feedback;
- a **CDS client** in Python, a make-believe EHR, which discovers services, fills prefetch, signs its calls, shows cards, applies the suggestion a user picks, and sends feedback;
- **tests** for both, and an end-to-end check;
- the same blood pressure rule as a FHIR **PlanDefinition**, run on a FHIR server.

[Part 3](../your-first-service/) starts with something much smaller: a service you can run and call in a few minutes.

## Things to try

1. When Dr Lee opens Asha's chart, which of the three parties sends a request, which answers it, and which holds Asha's readings?

   <details><summary>What you should see</summary>

   The EHR (the CDS client) sends the `patient-view` request; the CDS service answers with cards; the FHIR server holds the readings. The service reads them either from the prefetch the EHR sends or from the FHIR server directly ([What happens in one call](#what-happens-in-one-call)).

   </details>

2. A district hospital's EHR runs on a local server, and its internet link drops for hours most weeks. Should its drug safety checks be CDS Hooks calls to a service in the capital?

   <details><summary>What you should see</summary>

   No. Each call must come back within about half a second, and during an outage there would be no checks at all. Run the rules where the EHR is, as content evaluated locally, as the [WHO SMART Guidelines guide](../../smart/decision-support/) does, or host the service on the same local network as the EHR.

   </details>

3. Which version of CDS Hooks must a US EHR support to meet the HTI-4 certification criterion for decision support triggers?

   <details><summary>What you should see</summary>

   2.0.1. Criterion §170.315(j)(20) names CDS Hooks 2.0.1, "STU 2 Release 2" ([Part 17](../in-production/#where-it-is-used)). That is the version this guide teaches.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026; [CDS Hooks 3.0.0-ballot](https://cds-hooks.hl7.org/2026Jan/en/changes.html) ("R3 Normative Ballot", generated 15 December 2025), its change log, checked 26 December 2026.
- ASTP/ONC, [HTI-4 overview and key dates](https://healthit.gov/wp-content/uploads/2025/10/HTI-4-Overview-and-Key-Dates_OCT2025.pdf), October 2025; CMS, [Interoperability and Prior Authorization final rule (CMS-0057-F) fact sheet](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f), 17 January 2024.
- HL7 Da Vinci, [Coverage Requirements Discovery](https://hl7.org/fhir/us/davinci-crd/); CDC, [opioid prescribing implementation guide](https://fhir.org/guides/cdc/opioid-cds/).
