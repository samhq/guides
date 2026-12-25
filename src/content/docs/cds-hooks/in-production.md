---
title: "From example to production"
description: "What changes when a CDS service serves real clinicians: hosting, speed, scale, versions, onboarding with EHRs, monitoring and data protection. Then what CDS Hooks 3.0 changes, and where the standard is used today."
sidebar:
  order: 17
  label: "17. In production"
---

The guide's service runs on your computer, for five made-up patients. This part lists what changes when one serves real clinicians, and what is coming in the next release of the standard.

## Hosting and speed

- **TLS everywhere**, with a valid certificate, usually terminated at a load balancer in front of the service ([Part 10](../security/#tls)). Set `CDS_BASE_URL` to the public address.
- **Answer in about 500 milliseconds.** Most of the time goes on fetching data, so prefer prefetch, ask for little, and keep the service close to the FHIR server it reads from. Translate CQL once at start-up, as the guide's service does, never per call.
- **Run several instances**, so one can fail or be replaced without an outage. Anything shared must then live outside the process: the `jti` list ([Part 10](../security/#how-the-service-checks-a-token)), the record of cards sent for checking feedback ([Part 9](../feedback-and-override-reasons/#checking-feedback)), the feedback itself.
- **Time out your own calls.** A fetch from a slow FHIR server, or a slow `$apply`, should give up well within the client's patience, and answer without cards rather than late. The guide's service gives a FHIR fetch 3 seconds (`FHIR_TIMEOUT_MS`), a key fetch 3 seconds and `$apply` 5 seconds (`APPLY_TIMEOUT_MS`); a production service would use less.
- **Warm up after a start.** The first call after the service starts is slower: in the guide's runs, about 700 milliseconds against 80 to 100 for later calls, and the first `$apply` after the FHIR server starts took about 3 seconds. Send one call of each kind with test data when an instance starts, before it takes real traffic.

## Versions

A service id is a contract with every EHR that calls it ([Part 4](../discovery/#how-ehrs-use-discovery)). Changes to the rule change care for every patient it sees:

- **Version the content.** Record the version of each rule and value set in the service, and show it in the card's `source.url` page. The guide's PlanDefinition and Library carry versions for this reason.
- **Small, reviewed changes go out under the same id**, with a note to the hospitals that use it.
- **A change in what the service does gets a new id.** Run old and new side by side while hospitals move, then retire the old one with notice.
- **Value sets change by themselves**, as new medicines and codes are published. Decide who updates them, and how often.

## Working with EHRs

Getting a service into an EHR is rarely only technical:

- **Each EHR has its own process** for registering a service, often through an app marketplace or a hospital's own administration screens. Expect a review of your security and your clinical content.
- **Each EHR supports a subset.** Check, for each one, which hooks it fires, whether it fills prefetch (and with which tokens), whether it sends `fhirAuthorization` and with which scope syntax, whether it applies suggestions, `update` actions and system actions, how it renders Markdown and links, how it shows each indicator, whether it sends feedback, and whether it gives every service called for one event the same `hookInstance`. CDS Hooks 3.0 asks clients to publish this in plain words. Until each vendor does, the answers are in its developer documentation, under its own sign-up terms; write them down in a table per EHR, with the date you checked.
- **Services can be configured.** Some specifications let a client set options for a service through `extension` fields in discovery and requests: Da Vinci CRD, for example, defines configuration options a client can switch on per call. Use extensions for that kind of agreement, not new top-level fields.
- **Test with each one**, at HL7 connectathons where possible, before a hospital's clinicians see a card.
- **Agree who owns what.** The hospital owns the decision to switch a service on, and usually its local configuration. You own the rule's content and its correctness. Write it down, along with how to switch the service off quickly.

## Data protection

The service receives patient data on every call. Treat it as a system that processes health records, because it is:

- **Keep nothing you do not need.** The guide's service keeps no patient data after a call; its log has ids and counts, and its feedback log has no patient ids ([Part 9](../feedback-and-override-reasons/#keep-ids-not-patients)).
- **Know the law that applies**: in the United States, HIPAA and a business associate agreement with each covered entity; in Europe, the GDPR and a data processing agreement. Most countries now have a data protection law, often with special rules for health data and for sending it abroad; the service's owner must find the one that applies where it runs and where its patients are. The [analytics and privacy guide](../../analytics/privacy-principles/#the-main-legal-frameworks) covers the principles and the main laws.
- **Protect secrets**: the private keys of any client, any FHIR credentials, the `jti` store. Rotate them.

## Monitoring

Watch the service the way [Part 11](../designing-safe-cards/#watch-it-after-launch) describes: how often each rule fires, what happens to its cards, its override reasons, its response time and failures, and whether the outcome it exists for changes. Set alarms on errors and on response time. Review the clinical numbers with clinicians on a schedule, and retire rules that do not help.

## CDS Hooks 3.0

Release 3.0 is in development. Its continuous build (generated 24 November 2026) is titled "R3 Normative/Trial-Use": most of it is planned as **normative**, which means it will no longer be allowed to change in ways that break existing implementations, with some parts still for trial use. It is a build, not a published release. Its main changes from 2.0:

| Change | What it means |
|---|---|
| **FHIRPath in prefetch tokens** | A limited subset of FHIRPath, for arithmetic and following references, and earlier prefetch results usable in later templates. This lifts the limit on single-value context tokens ([Part 6](../prefetch/#the-tokens)). |
| **`suggestion.actionSelectionBehavior`** | Like the card's `selectionBehavior`, but for the actions inside one suggestion. Clients must say whether they support it. |
| **Override reasons code system** | An example code system of common reasons for dismissing a card ([Part 9](../feedback-and-override-reasons/#override-reasons)). |
| **Errors as OperationOutcome** | Services should return errors as FHIR `OperationOutcome`s, as the guide's service already does. |
| **JWK Set URLs and key rotation** | Clients should publish a JWK Set URL and rotate keys ([Part 10](../security/#publishing-keys)). |
| **Versions in discovery** | Services should say which CDS Hooks version they support, and `hookVersion` appears in discovery, with semantic versioning. |
| **SMART App Launch 2** | `fhirAuthorization`'s scopes move to SMART App Launch 2 syntax. This is the one breaking change. |
| **SMART App Launch Task profile** | A reference to SMART's profile of `Task` for asking a client to launch an app. |
| **Clarifications** | How a service learns a client's capabilities, a prefetch pagination example, diagrams, and the role of the HL7 CDS work group in the hook maturity model. |

In the United States, certified EHRs are tied to **2.0.1** for now: the HTI-4 certification criterion for CDS Hooks clients names that version, so 3.0 will reach certified products only after a later rule.

None of these changes the shape of what you built in this guide. To move the guide's service to 3.0, you would add version information to discovery, accept the new scope syntax, and, if you want them, use FHIRPath tokens and action selection behaviour.

## Where it is used

- **Prior authorisation.** The HL7 Da Vinci project's **Coverage Requirements Discovery** (CRD) uses CDS Hooks so that a payer's rules appear while a clinician orders: whether prior authorisation is needed, what documentation to collect. It uses `order-select`, `order-sign`, `appointment-book` and the encounter hooks, and system actions to add coverage information to draft orders. In the United States it is driven by two rules. The CMS **Interoperability and Prior Authorization** final rule (CMS-0057-F, 17 January 2024) requires Medicare Advantage, Medicaid, CHIP and marketplace payers to run a FHIR prior authorisation API, generally from 1 January 2027. The ONC's **HTI-4** rule (effective 1 October 2025) added EHR certification criteria for the provider side: §170.315(j)(20), *Workflow triggers for decision support interventions: clients*, names CDS Hooks 2.0.1, and (g)(31) to (g)(33) name Da Vinci CRD, DTR and PAS 2.0.1. That makes CRD one of the most widely deployed uses of CDS Hooks, and the single biggest reason US EHRs ship CDS Hooks clients.
- **Guidelines as content.** The US Centers for Disease Control and Prevention published its opioid prescribing guideline as computable content (CQL, PlanDefinitions and CDS Hooks services), and the [WHO SMART Guidelines](../../smart/) publish decision support the same way.
- **Inside health systems and products**: drug safety, screening reminders, care gaps and risk scores, delivered to the EHR by teams who do not work for the EHR company.

[Where to learn more](../where-to-learn-more/) links to each of these, and to the specification and its community.

## Things to try

1. Start the service, then open Amina's chart three times. Compare the times in the service's log.

   <details><summary>What you should see</summary>

   The first call takes several times longer than the next ones (in the guide's run, about 700 milliseconds, then 80 to 100). Warm each instance up with a test call before it takes real traffic.

   </details>

2. A hospital asks you to add their second site, which uses the same hosted EHR. What in the token tells the two apart, and what must your service do with it?

   <details><summary>What you should see</summary>

   The `tenant` claim. The service should look up its configuration by `iss` and `tenant` together: which FHIR servers that site may name, which services it may call, and any local settings ([Part 10](../security/#the-fhir-access-token)). The guide's service ignores `tenant`, so it would treat both sites as one.

   </details>

## Sources

- HL7, [CDS Hooks 2.0.1](https://cds-hooks.hl7.org/) (STU 2 Release 2), checked 24 December 2026.
- HL7, [CDS Hooks 3.0.0 continuous build](https://build.fhir.org/ig/HL7/cds-hooks/) and its [list of changes](https://build.fhir.org/ig/HL7/cds-hooks/en/changes.html), generated 24 November 2026.
- ASTP/ONC, [HTI-4 overview and key dates](https://healthit.gov/wp-content/uploads/2025/10/HTI-4-Overview-and-Key-Dates_OCT2025.pdf), October 2025.
- CMS, [Interoperability and Prior Authorization final rule (CMS-0057-F)](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f), 17 January 2024.
- HL7 Da Vinci, [Coverage Requirements Discovery](https://hl7.org/fhir/us/davinci-crd/).
- The guide's own runs of `examples/cds` (service, client and `run.py`), 24 December 2026; [Sources](../sources/) lists the versions.
