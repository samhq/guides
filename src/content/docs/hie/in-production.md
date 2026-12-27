---
title: "In production"
description: "What changes when the district is a country: choosing a client registry, running OpenHIM reliably, merges and unmerges in the shared record, facilities that go offline, governance of identity, testing facility systems, and rolling out one workflow at a time."
sidebar:
  order: 18
  label: "18. In production"
---

The Northbrook exchange runs on one computer, for 2,000 people and four facilities, and resets with one command. A national exchange serves millions of people and hundreds of facilities, runs for years, and cannot be reset. The ideas are the same; this part covers what changes.

## Choosing a client registry

The client registry is the hardest component to replace later, because everything else stores its IDs. When choosing one, test these on your own data, not on a demonstration:

| Question | Why it matters |
|---|---|
| How is matching configured, and can you measure it? | Your names, your birth-date habits, your identifiers. Ask for precision and recall on a reviewed sample of your records, as in [Part 6](../patient-identity/). |
| Does it weigh evidence, or only check rules? | HAPI's rules check boxes ([Part 9](../the-client-registry/)). Purpose-built registries such as OpenCR, SanteMPI and JeMPI offer more configurable matching; check exactly how each scores and thresholds. Weighing evidence usually leaves fewer cases for review at the same precision. |
| What does the steward get? | A work queue, side-by-side comparison, a reason for each score, merge and unmerge, an audit of every decision. Stewards will spend their working days in it. |
| How are merges and unmerges told to others? | Facilities and the shared record hold EUIDs. PMIR-style notifications, or at least a feed of changes. |
| Standards | PIXm, PDQm, and ideally PMIR, so facility systems do not need custom code. |
| Scale and speed | Matching time per registration at your expected size, and how candidate searches behave with common names. |
| Who supports it, and for how long? | A national registry runs for decades. |

HAPI's MDM was right for this guide: small, readable, a FHIR server you already know. For a national registry, evaluate it against the purpose-built ones.

### How alive is it?

Open-source health software is often built for one programme's funding and then maintained, or not, by whoever is left. Before choosing a component, look at its repository: the date of the latest release, how many people commit, whether issues get answers, and what its own examples run on. As checked for this guide, in December 2026:

| Component | What the record shows |
|---|---|
| **OpenHIM** (Jembi), the interoperability layer | Latest core release 8.5.0, September 2024: more than two years without one. Its example setup pins MongoDB 4.0, long out of support. Still used in national exchanges. |
| **JeMPI** (Jembi), a client registry | Open source (MPL-2.0), with active commits, no tagged releases on GitHub, and listed as a digital public good since April 2025. Jembi's OpenHIM Platform has a master patient index recipe that puts JeMPI behind OpenHIM. |
| **SanteMPI** (SanteSuite), a client registry | Apache-2.0, a digital public good since 2023, last evaluated in September 2025; chosen by Namibia's health ministry for a master patient index pilot. |
| **OpenCR** (IntraHealth), a client registry | Built on HAPI FHIR, piloted in Uganda and Haiti. We did not check its recent release activity; look before relying on it. |
| **HAPI FHIR** | Regular releases, with a large community and a company (Smile Digital Health) behind it; this guide uses the starter image `v9.0.0-1` of 26 November 2026. |

None of this disqualifies a product on its own: a stable, finished component can go years without a release. But a component nobody maintains will not get security fixes, and an interoperability layer is the most exposed part of an exchange. If the choice is open, the alternatives to OpenHIM are a general-purpose API gateway (for authentication, routing and logging) in front of services you write, or a FHIR server or FHIR facade that does more of the routing itself. Either way you keep the ideas of Parts [4](../the-interoperability-layer/) and [5](../mediators/): one front door, a log of everything, and mediators for the logic.

## Running OpenHIM reliably

- **More than one of everything.** Run several OpenHIM core instances behind a load balancer, and MongoDB as a replica set. The mediator is stateless ([Part 5](../mediators/)), so run several copies of it too.
- **The log grows.** Every transaction is stored, with bodies if the channel keeps them. Decide retention per channel, let OpenHIM remove old bodies, and archive or delete old transactions. Size MongoDB's disk for the retention you chose, not for the first month.
- **Watch it.** OpenHIM's metrics give each channel's volume, errors and response times; alerts email or text when failures pass a threshold; the console shows mediators that stopped sending heartbeats. Watch certificate expiry dates as well: an expired certificate stops every facility at once.
- **Upgrades.** Test each new version of OpenHIM, the FHIR servers and the mediator against the same checks as `run.py`, on a copy of production configuration, before upgrading.

## Merges, unmerges and the shared record

In this guide the shared record stores `Patient/<EUID>` in every clinical resource ([Part 11](../the-shared-health-record/)). When the steward merges two golden records, one becomes a `REDIRECT` to the other. HAPI copies the merged record's EUID onto the survivor, and the mediator writes new records under the survivor's EUID ([Part 9](../the-client-registry/#after-a-merge)), but the clinical records already stored under the old EUID stay there, under a Patient that no longer matches anyone the registry presents. The mediator here covers them on reads: searches about the person, and consent decisions, include every EUID the person has had, so a Consent recorded before the merge still applies; HAPI's patient summary does not, because it is built from the surviving EUID's records only, and neither does a subscription made before the merge ([Part 9](../the-client-registry/#after-a-merge)). Two common answers for the longer term:

- **Rewrite on merge.** A job watches the client registry's merges and moves the affected resources in the shared record to the surviving EUID (and copies the person's new details to its Patient). Reads stay simple. An unmerge needs the reverse, which means knowing which resources came from which source record: one reason to keep the source facility's identifier on every resource, as the source tag does here.
- **Resolve at read time.** The shared record keeps references to the facility's own patient record, and the mediator collects all of a person's source records when reading. Merges and unmerges then need no data changes, at the cost of more work on every read.

Either way, a merge is a clinical safety event when it is wrong: someone's results appear on another person's chart. Unmerging must be possible, tested, and fast.

### Unmerging, step by step

HAPI MDM has no unmerge operation, so with the registry in this guide, undoing a wrong merge is manual work. In outline, for two people A and B wrongly merged into one golden record:

1. **Stop the harm first.** Flag the person in the shared record so clinicians know the record is under correction, and tell the facilities that recently read it.
2. **Find what belongs to whom in the registry.** `$mdm-link-history` on the golden record shows which source records were linked when, and by what decision. The facilities' own numbers on each source record say whose they are.
3. **Separate them in the registry.** Set the links of B's source records to `NO_MATCH` against the merged golden record (`$mdm-update-link`). MDM then matches B's records again, and creates a new golden record for B if nothing else fits. Check that A's records are still linked to the original, and mark the two golden records as different people with `$mdm-not-duplicate`.
4. **Separate them in the shared record.** Every clinical resource carries the facility that sent it (the source tag) and the facility's patient reference was resolved at write time. Move the resources that came from B's facilities and B's visits to B's new EUID. Anything that cannot be attributed with certainty goes to a person to decide, with the clinician who wrote it.
5. **Tell everyone who holds the old EUID.** Facilities that stored it for B must replace it; this is where PMIR-style merge notifications (capstone extension 5) earn their keep.
6. **Record what happened**, in the steward's audit and as Provenance on every moved resource.

Steps 4 and 5 are why some exchanges choose "resolve at read time": with references to facilities' own records, an unmerge is steps 2, 3 and 6 only.

## Facilities that go offline

Clinics lose connectivity, and some work for days without it. Facility systems need to keep working offline and send their records when the connection returns: **store and forward**. Building such a system is covered elsewhere on this site: the FHIR guide's [offline-first part](../../fhir/offline-first-apps/), which explains how such a sync works, and the SMART Guidelines guide's [software part](../../smart/implementing-l3-in-software/#offline-or-on-a-server). The exchange's part is to make that safe:

- Every write is **idempotent**, so a record sent twice (because the first answer was lost) is stored once: conditional creates on the record's own identifier, as in this guide.
- **Order is not guaranteed.** A result may arrive before the patient's registration. The exchange can refuse (`409`, try later, as the mediator does for identities under review) or accept and resolve later.
- The facility needs a way to know what was accepted: the response to each request, or a search afterwards.

On the exchange's side, OpenHIM does not queue: a request that arrives while the mediator or the shared record is down fails, and support staff re-run it from the log ([Part 4](../the-interoperability-layer/#what-else-openhim-can-do)). Exchanges that must accept work while a back-end service is down put a **message queue** or log, such as Kafka or RabbitMQ, between the front door and the services: the request is accepted and stored, and a worker delivers it when the service is back. That makes the exchange asynchronous, so facilities then need a way to learn the outcome later: a status they can query, or a notification ([Part 13](../notifications/)). Add the queue only when you need it: it removes one failure and adds another system to run and watch.

## Governance

Most of what makes an exchange work is not software. The analytics guide's [privacy principles](../../analytics/privacy-principles/#governance) and the CDS Hooks guide's [safe cards](../../cds-hooks/designing-safe-cards/#governance) cover governance for analysis and for decision support; for an exchange it means:

- **Who owns each registry**, who may change it, and how disputes are settled ("that is not my record").
- **The legal basis** for sharing, the policy on consent, and the rules for sensitive categories. The legal basis comes from each country's own law, and the rest is set under it by the ministry; both are written into the mediator's rules rather than invented by engineers ([Part 16](../consent/)). This guide does not describe any country's law, and nothing in it is legal advice.
- **Data protection**: a record of what is processed and why, an assessment of the risks, agreements with every facility and supplier, retention periods, and how patients exercise their rights to see and correct their records and to see who accessed them.
- **Terminology**: which code systems and value sets facilities must use, who maintains them, and the terminology service that serves them (the [terminologies guide](../../terminology/)).
- **Support**: who facilities call when something fails, and the transaction log that lets that person see what happened.
- **Reporting**: the health ministry wants counts from the same data, sent to its health management information system. OpenHIE describes two aggregate workflows for that, with ADX and its FHIR form, mADX. The DHIS2 guide's [FHIR part](../../dhis2/dhis2-and-fhir/#aggregate-data-measurereport-madx-and-adx) explains both, and its [integration design](../../dhis2/designing-an-integration/) builds such a feed.

## Testing facility systems

Every facility's software must talk to the exchange correctly before it goes live. A national exchange usually runs a **test environment** with synthetic patients (generated as in this guide), publishes the exact profiles and examples facility systems must follow, and tests each system before connecting it: automated checks like `run.py` for each workflow, plus a review of its error handling. IHE's Connectathons, where vendors test against each other, and its test tools follow the same idea at international scale.

## Rolling out

An exchange that tries to do everything on day one usually does nothing well. A common order:

1. **One workflow that people need now**, with few systems: often laboratory results back to the clinics that ordered them ([Part 14](../orders-and-referrals/)). It needs only the facility registry, a little patient identity, and the laboratory.
2. **The client registry**, once enough systems send registrations to make matching worth it, with stewards trained before go-live.
3. **The shared record and patient summaries**, once identity is reliable, starting with the few things every clinician needs: problems, medicines, allergies.
4. **Documents, referrals, notifications, consent**, as the uses appear.

Measure each step: transactions per day, failures, time to settle a doubtful identity, how often clinicians open a summary. Those numbers decide the next step better than any architecture diagram.

## Two real exchanges

**Rwanda.** OpenHIE itself grew out of the Rwanda Health Enterprise Architecture project (RHEA), in which Rwanda's Ministry of Health and partners, including the Regenstrief Institute, built a health information exchange to support maternal health: a shared record for pregnant women visiting prenatal clinics, a client registry, a facility registry and a provider registry, with OpenHIM as the interoperability layer. Its shared health record ran first in one district. A later project, from 2019, built the Rwanda Health Information Exchange System (RHIES) on the same architecture: OpenHIM as the front door, with mediators connecting the national ID system, the national laboratory's system, OpenMRS electronic records and DHIS2, and a HAPI FHIR server as the client registry. The lesson is continuity: the architecture outlived its first software, and the second project could reuse the same map.

**Bangladesh.** From 2013 the Directorate General of Health Services (DGHS) worked with ThoughtWorks, with UK aid funding, on a shared health record for the whole population, designed on OpenHIE. The pilot went live in Kaliganj Upazila, Gazipur: the upazila health complex, brought in one department at a time, and two community clinics on a simplified version of Bahmni, all exchanging records through a central exchange. The team reported designing for unreliable electricity and connectivity, a frugal budget, and software in Bangla. Most of what this guide's Northbrook district imitates, from romanised names to "Md." in the given name, comes from registrations like these.

Neither account says the exchanges were finished or national. They show the order this part recommends: one district, one workflow, then more.

This is the end of the guide's parts. The reference pages follow: a [cheat sheet](../cheat-sheet/), a [glossary](../glossary/), [where to learn more](../where-to-learn-more/), and the [sources](../sources/) for every claim.

## Things to try

1. Pick a client registry you might use (OpenCR, SanteMPI, JeMPI or HAPI MDM) and fill in the table under [Choosing a client registry](#choosing-a-client-registry) from its documentation and repository. Which questions could you not answer without testing it on your own data?

   <details><summary>What you should see</summary>

   Most of the matching questions. Documentation says how matching is configured, but not its precision and recall on your names and birth dates, nor how long a candidate search takes when a quarter of your women share one family name. Those you can only learn by loading a reviewed sample of your own records, as [Part 9](../the-client-registry/) loads Northbrook's, and measuring.

   </details>

2. Write down, for the Northbrook exchange, what a facility's system must do when it has been offline for two days and comes back with 40 registrations and 300 results.

   <details><summary>What you should see</summary>

   Send the registrations first, as ITI-104 feeds (conditional updates, so a retry is harmless), and wait for their answers: some will be `202` with no person yet. Then send the results, each created conditionally on its own identifier. Results for patients still under review come back `409`: keep them and retry later, not drop them. Afterwards, check what was accepted with a search by the records' identifiers. Nothing here needs the exchange to remember the facility was offline.

   </details>

3. Your exchange's OpenHIM has had no release for two years. List what you would check before deciding to keep it, and what would make you plan a replacement.

   <details><summary>What you should see</summary>

   Check: open security issues and whether anyone answers them; whether its dependencies (Node.js, MongoDB, libraries) are still supported in the versions it needs; whether anyone you could pay can fix it; and how much of your exchange depends on its specific features (channels, mediator format, console). Plan a replacement if a security problem cannot be fixed, if it ties you to unsupported MongoDB or Node.js versions, or if nobody can support it. Keep your mediators small and your channels documented, so that moving to another front door is a project, not a rewrite.

   </details>

## Sources

- OpenHIM, [releases](https://github.com/jembi/openhim-core-js/releases), checked 24 December 2026; Jembi, [JeMPI](https://github.com/jembi/JeMPI) and its [Digital Public Goods entry](https://www.digitalpublicgoods.net/r/jembi-master-patient-index), checked 25 December 2026; [OpenHIM Platform](https://jembi.gitbook.io/openhim-platform/).
- SanteSuite, [SanteMPI's Digital Public Goods entry](https://www.digitalpublicgoods.net/r/santesuite), checked 25 December 2026; UCSF Informatics Hub, [Namibia chooses SanteMPI](https://informaticshub.ucsf.edu/node/21).
- IntraHealth, [OpenCR documentation](https://intrahealth.github.io/client-registry/), checked 25 December 2026.
- HAPI FHIR, [MDM operations](https://hapifhir.io/hapi-fhir/docs/server_jpa_mdm/mdm_operations.html) (no unmerge), checked 24 December 2026.
- Rwanda: OpenHIE wiki, [Shared Health Record community history](https://wiki.ohie.org/x/jYEGAQ); Regenstrief Institute, [OpenHIE in Rwanda](https://medicine.iu.edu/news/2013/02/regenstrief-rwanda) (2013); OpenHIE, [Creating a Health Information Exchange System in Rwanda](https://ohie.org/?p=44708); SAVICS, [RHIES client registry wiki](https://github.com/savicsorg/rhies_ClientRegistry/wiki). Checked 25 December 2026.
- Bangladesh: ThoughtWorks, [Implementing a Shared Health Record Platform in Rural Bangladesh](https://thoughtworks.com/insights/blog/implementing-shared-health-record-platform-rural-bangladesh) (1 August 2016) and [DGHS Bangladesh](https://www.thoughtworks.com/en-gb/clients/dghs-bangladesh). Checked 25 December 2026.
