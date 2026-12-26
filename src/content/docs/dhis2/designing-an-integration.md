---
title: "Designing an integration"
description: "Turning everything so far into a design: the questions to settle with the HMIS team, the mapping spec, periods and late data, idempotent sends, zeros and deletions, the run sequence, accounts and tokens, and monitoring."
sidebar:
  order: 13
  label: "13. Designing an integration"
---

The earlier parts each covered one piece. This one puts them in order, as the design of an integration that computes indicator data from health records and reports it to a national DHIS2. Almost every serious problem in such projects is decided here, before any code: a wrong mapping, a double count, a facility that silently stops reporting. The code in [Part 14](../capstone/) is short because this part did the thinking.

## Questions for the HMIS team

Write these down, get answers in writing, and keep them with the code. Each one has caused a real failure somewhere.

**What exactly do the cells mean?**

- Which data set and data elements will you fill? Is there a written definition for each? (“Measles doses given” on the demo has none: first doses, or all doses? See [Part 12](../dhis2-and-fhir/).)
- For each category: what decides the option? Age at the dose or at the end of the month? Outreach by where the child was vaccinated, or by the type of session?
- Which attribute option combo, if the data set has an attribute combo (a project, a funder)? ([Part 6, example 6](../category-model-in-practice/#example-6-forgetting-the-attribute-option-combo).)

**Who owns the numbers?**

- Will the facilities stop entering these cells by hand once you send them? If both write to the same cell, the last write wins and the other is lost. If some facilities are digital and some are not, list which ones the integration covers.
- Who marks reports complete: the integration, the facility, or nobody? This drives the reporting rates in [Part 11](../data-quality/#completeness-and-timeliness).
- Who looks at your data-quality report, and who fixes source records?

**What are the rules of time?**

- Which calendar does the instance use (`GET /api/system/info?fields=calendar`)? Period codes in this guide assume `iso8601` ([Part 4](../data-elements-data-sets-and-periods/#periods)).
- When is the reporting deadline (the data set's timely days)? When do periods lock (expiry days, data input periods)?
- Is the data set approved, and at which levels? How long after month end is a month usually approved? Approved data is locked ([Part 4](../data-elements-data-sets-and-periods/#approval-locks-a-month)).
- How late can source records arrive, and how far back may you correct?
- If a count drops to zero after a correction, should you send `0` or delete the value?

**How will you connect?**

- Which account will the integration use, with which authorities and which org units? Which user group gives it data write access to the data set and to its category options ([Part 2](../talking-to-dhis2/#what-a-user-can-do))?
- Which DHIS2 version runs in production? Error codes and import counts changed in 2.43 ([Part 8](../aggregate-data-exchange/#error-codes-you-will-meet)).
- Is there a test instance with the same metadata, and how often is it refreshed?

## The mapping spec

The answers go into the mapping table from [Part 6](../category-model-in-practice/#the-mapping-table), now as a versioned file next to your code. The capstone's `mapping.json` is a minimal version:

```json
{
  "checkedAgainst": "DHIS2 2.43.3, play.im.dhis2.org/stable-2-43-3, 2026-12-19",
  "dataSet": "BfMAe6Itzgt",
  "dataElement": "YtbsuPPo010",
  "categoryCombo": "dzjKKQq0cSO",
  "attributeOptionCombo": "HllvX50cXC0",
  "orgUnits": { "OU_559": "DiszpKrYNg8" },
  "cells": [
    { "session": "FIXED",    "ageGroup": "<1y", "options": ["qkPbeWaFsnU", "btOyqprQ9e8"], "coc": "Prlt0C1RF0s", "cocCode": "COC_292" },
    { "session": "OUTREACH", "ageGroup": "<1y", "options": ["wbrDrL2aYEc", "btOyqprQ9e8"], "coc": "V6L425pT3A0", "cocCode": "COC_290" },
    { "session": "FIXED",    "ageGroup": ">1y", "options": ["qkPbeWaFsnU", "GEqzEKCHoGA"], "coc": "psbwp3CQEhs", "cocCode": "COC_291" },
    { "session": "OUTREACH", "ageGroup": ">1y", "options": ["wbrDrL2aYEc", "GEqzEKCHoGA"], "coc": "hEFKSsPV5et", "cocCode": "COC_289" }
  ]
}
```

A real one adds, for every row, the definition in words, who agreed it, and when. Three design rules:

1. **Keep the options with each COC.** A COC UID alone cannot be checked. With its options listed, a program can confirm every run that the COC still means what you think ([Part 6, example 8](../category-model-in-practice/#example-8-metadata-that-changes-underneath-you)).
2. **Keep the logic out of the mapping.** The computation decides “fixed” and “<1y”; the mapping only turns those words into UIDs. Then the same logic can serve another data set, and the mapping can be reviewed by someone who does not read code.
3. **Make the facility lookup explicit.** Here, from the code on the FHIR Location to the org unit UID. A facility missing from the lookup is a decision (not covered yet), not a crash. Where a country runs a facility registry, the lookup belongs there, as an identifier on each facility ([HIE guide, Part 10](../../hie/the-facility-registry/#keeping-a-registry-true)).

## Periods and late data

Turning an event into a period looks trivial and is not:

- **Use the right local time.** A dose given at 00:30 on 1 December in a country at UTC+6 happened on 30 November in UTC. Convert to the country's time zone before choosing the month. (Sierra Leone is at UTC, so the capstone gets away with UTC.)
- **Use the right date.** The date the dose was given, not the date the record was entered or last updated.
- **Expect late records.** Records arrive days or weeks after the event: a tablet that synced late, a register entered at month end. If you compute November once on 1 December, you miss them.

The usual answer is to **recompute a window**: on every run, compute the current period and the previous few (say three), and send them all. Because each send replaces the cells completely (below), recomputing is safe. Stop at the period where DHIS2 locks data; the HMIS team tells you where that is, and the dry run will refuse locked periods with a conflict. Approved months are locked too, and with `atomic=true` one approved month in the window refuses the whole send, so leave approved periods out of the window rather than reaching for `force=true`.

## Make every send a replacement

An integration will send the same period many times: the window above, retries after failures, reruns after fixes. Design so that **sending twice gives the same result as sending once**. Three things make that true:

- **The report is a pure function** of the source records, the period and the mapping. No counters kept between runs, no “add this month's new records to what we sent last time”.
- **Every cell is sent every time**, for every facility in the mapping, zeros included. The capstone's builder does exactly this. If a correction moves a dose from “Fixed, <1y” to “Fixed, >1y”, both cells change on the next run.
- **The import replaces values.** It does: a data value set import upserts each cell ([Part 8](../aggregate-data-exchange/#import-strategies)). Do not rely on import strategies to protect anything in 2.43, where CREATE and UPDATE behave like CREATE_AND_UPDATE.

### Zeros and deletions

Sending zeros has consequences. A data element with `zeroIsSignificant=false` (as Measles doses given is) is meant to store no zeros, yet on 2.43.3 a zero sent through the API was stored ([Part 4](../data-elements-data-sets-and-periods/)). Other versions may skip it. Stored zeros make a facility look like it reported zero doses, which is different from not reporting. The alternatives:

| Approach | Effect | Risk |
|---|---|---|
| Send `0` for empty cells | Cell is clearly “none given” | Many stored zeros; disagrees with `zeroIsSignificant=false` |
| Omit empty cells, delete cells that became empty | Matches the data element setting | You must remember what you sent before, to know what to delete |
| Omit empty cells, never delete | Simplest | **Wrong**: a corrected count that drops to zero keeps its old value forever |

The first is the easiest to make correct and is what the capstone does. Whatever you choose, never choose the third. Agree the choice with the HMIS team, because they read the numbers.

Let the preflight read `zeroIsSignificant` for each data element you fill: where it is true, send `0`; where it is false, either send `0` and accept that it may not be stored, or delete instead. And make the read-back understand it: the capstone's `send.py` treats “sent `0`, nothing stored” as a match when the data element's `zeroIsSignificant` is false, so a version that skips such zeros does not stop every run.

## Records you cannot place

Some records will not fit any cell: a dose with no birth date, an encounter class nobody mapped, a facility outside the lookup. Never guess, and never drop them silently. Count them, list them, and send the list to the people who can fix the source. The capstone prints them:

```text
not sent: alusine-mcv1 (facility=OU_559, session=None, ageGroup=<1y)
not sent: fatou-mcv1 (facility=OU_167609, session=OUTREACH, ageGroup=<1y)
not sent: memuna-mcv1 (facility=OU_559, session=FIXED, ageGroup=None)
not sent: yusufu-mcv1 (facility=OU_559, session=FIXED, ageGroup=None)
not sent: zainab-mcv1 (facility=OU_167609, session=FIXED, ageGroup=<1y)
```

If the unplaced share is large, stop and fix the cause before sending anything. A report that silently leaves out 15% of doses is worse than a late report.

## The run sequence

Every run, in this order. Stop at the first failure.

```mermaid
flowchart LR
  A[Preflight] --> B[Compute] --> C[Build] --> D[Dry run] --> E[Send] --> F[Read back] --> G[Quality checks] --> H["Analytics<br/>(next day)"]
```

1. **Preflight.** Check, against the live instance: the system calendar is ISO 8601; the data set exists and has the expected period type; the data element is in it with the expected category combo; every COC in the mapping still exists and still means the listed options, and the combo has no COCs you do not cover; every org unit exists, has the expected code, is open, and is assigned to the data set. The capstone's `send.py` does all of these in four API calls, plus one per extra org unit. (DHIS2 itself refuses an unassigned org unit with `E8022`, but the preflight finds it before anything is sent, with a message that names the facility.)
2. **Compute** the dose rows for each period in the window.
3. **Build** the data value set from the rows and the mapping, and the list of unplaced records.
4. **Dry run** with `dryRun=true`. Any conflict stops the run.
5. **Send** with `atomic=true`, so that a value-level problem rejects everything instead of storing part of the report ([Part 8](../aggregate-data-exchange/#all-or-nothing-atomic)).
6. **Read back** the same org units and periods, and compare every value. In 2.43 the import counts cannot tell you what happened; the read-back can.
7. **Quality checks**: run the validation rules and outlier detection for the cells you sent ([Part 11](../data-quality/#what-an-integration-should-run)), and report findings to the data owners.
8. **The next day**, after the analytics tables have been rebuilt, check that the indicator moved as expected ([Part 10](../analytics/)).

## Accounts and tokens

- **Use a dedicated user** for the integration, never a person's account and never a superuser. Give it a role with the authorities it needs (`F_DATAVALUE_ADD`, and `F_DATAVALUE_DELETE` if it deletes), data write access through sharing to the data set **and to every category option** it sends, and only the org units it reports for. Superusers skip checks you want to apply, such as data sharing and the capture scope. [Part 15](../setting-up-from-scratch/#an-integration-user-not-a-superuser) sets up such a user and shows each refusal it meets.
- **Use a personal access token** instead of a password. A token is created for a user (in the user profile, or with `POST /api/apiToken`), starts with `d2p_`, is shown only once, and is sent as `Authorization: ApiToken d2p_…`. Tokens can be restricted by expiry date (30 days by default), allowed IP addresses, HTTP methods and referrers; the documentation warns that the IP restriction trusts a header a client can set, and that the referrer restriction is not a security feature. `send.py` uses `DHIS2_TOKEN` when it is set.
- **Keep the token out of the code**: an environment variable or a secret store. Rotate it before it expires.

Every value the integration writes is then stored with its username, and DHIS2 keeps an audit trail of every change, which you read by data element, org unit and period: `GET /api/audits/dataValue?de=YtbsuPPo010&ou=DiszpKrYNg8&pe=202612`. On the copy of the demo, the audit for the sends of [Part 8](../aggregate-data-exchange/) showed CREATE for cells that had never held a value, UPDATE for changed cells, DELETE for deleted ones, each with user and time, unlike the import counts. A cell that was deleted and is sent again shows as UPDATE, not CREATE. Resending unchanged values added no audit entries. `examples/dhis2/demo/part8_on_copy.py` checks this in CI.

## Monitoring

An integration that fails quietly is worse than none, because people stop entering the data by hand. At minimum, record and alert on:

- runs that did not happen, and runs that stopped at a step, with the step;
- conflicts, with the payload that caused them;
- the unplaced count per facility, and its trend;
- read-back mismatches;
- facilities in the mapping that sent zero doses for a whole month (a broken feed looks exactly like a quiet month);
- metadata drift found by the preflight.

## A design checklist

- [ ] Every cell has a written definition, agreed with a named person.
- [ ] Facilities know which cells they no longer enter by hand.
- [ ] The mapping lists options per COC and a facility lookup, with a checked date.
- [ ] Periods use the country's local time and the event date.
- [ ] A recompute window covers late records and stops before locked periods.
- [ ] Every send replaces every cell; zero-versus-delete is agreed.
- [ ] Unplaced records are counted, listed and sent to someone.
- [ ] Each run does preflight, dry run, atomic send and read-back.
- [ ] Validation and outlier checks run after each send.
- [ ] A dedicated, least-privilege user with a token.
- [ ] Alerts for missed runs, conflicts, mismatches and silent facilities.

## Things to try

1. A correction moves one dose at Ngelehun CHC in November from Fixed <1y to Fixed >1y. What does the next run send, and what changes in DHIS2?

   <details><summary>What you should see</summary>

   The next run sends all four cells for November, as always. Two change: Fixed <1y goes down by one and Fixed >1y up by one. Nothing else is needed because each send replaces the cells; an integration that sent only “new” doses would leave the wrong value in Fixed <1y forever.

   </details>

2. Your preflight should decide how to treat zeros for *Measles doses given*. What does it read, and what does it find?

   <details><summary>What you should see</summary>

   ```bash
   curl -sg -u $AUTH "$DHIS2/api/dataElements/YtbsuPPo010?fields=zeroIsSignificant"
   ```

   ```json
   {"zeroIsSignificant":false}
   ```

   Zeros are not significant, so a zero you send may not be stored, depending on the version: send it and accept “nothing stored” at read-back, as `send.py` does, or delete instead. Agree which with the HMIS team.

   </details>

## Sources

- DHIS2 2.43 Web API documentation: *Data* (data values, import parameters), *Data validation*, *Audit* (data value audits), and the overview's section on personal access tokens ([docs.dhis2.org](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-243/introduction.html)).
- Import, read-back and audit behaviour recorded on the copy of the demo, DHIS2 2.43.3, December 2026; metadata reads, such as `zeroIsSignificant` and the system calendar, on the public demo.
- The capstone code: [examples/dhis2/capstone](https://github.com/samhq/guides/tree/main/examples/dhis2/capstone).
