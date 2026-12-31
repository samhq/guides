# Authoring guide

How to write and change Health Data Guides, so that every guide and every part works the same way
for the reader. Follow it for a new guide, a new part, or a change to an existing page. If a rule
here gets in the way of teaching something well, change the rule here first (in the same commit),
so the guides never drift apart quietly.

This file came out of the review of all nine guides in December 2026 (`review/`). Most rules
exist because a reviewer found the opposite somewhere on the site.

Contents: [Principles](#principles) · [Structure of a guide](#structure-of-a-guide) ·
[A part](#a-part) · [Labs](#labs) · [Exercises](#exercises) · [Primers and prerequisites](#primers-and-prerequisites) ·
[Writing style](#writing-style) · [Accuracy and sources](#accuracy-and-sources) · [Licences](#licences) ·
[Example code](#example-code) · [The workbench](#the-workbench) · [Scenario and data](#scenario-and-data) ·
[Cross-links and learning paths](#cross-links-and-learning-paths) · [Checklists](#checklists) · [Reviews](#reviews)

## Principles

1. **Nothing wrong or misleading.** A guide that is right but incomplete can be fixed later; a
   guide that teaches something wrong does harm. When unsure, check the primary source. What cannot
   be checked is left out or, only where the reader needs to know of it, marked "unverified".
2. **Hands-on.** Readers learn by building. Every guide has labs that run, and at least one step
   where the reader writes code themselves, not only runs it.
3. **Everything tested.** Every command, output and result shown on a page comes from a real run,
   and CI runs it again on every push (see [Checked outputs](#checked-outputs)).
4. **Standalone.** Each guide can be read on its own. It explains, in place, the little it needs
   from other subjects, and links to the guide that covers them fully.
5. **Not tied to a product, organisation or country.** Name products as examples, compare
   alternatives, and say what is specific to one.
6. **Honest about tools.** When a tool behaves differently from its specification or fails, say
   so, with the version, and link the one place on the site that records it.
7. **The examples follow the guide's own advice.** Readers copy example code. A security, privacy
   or licensing rule stated in the text must hold in the code (see [Example code](#example-code)).
8. **Correct before complete.** Fix or cut what is wrong before adding anything new. A correction
   is never a guess: if a run or a primary source cannot confirm it, the claim is cut (or marked
   as in principle 1).

## Structure of a guide

A guide is a folder in `src/content/docs/<guide>/` and a group in `sidebar.config.mjs`. Its
examples live in `examples/<guide>/` (one exception: the CDS Hooks guide's examples are in
`examples/cds/`), its servers in a workbench profile, and its checks in a CI
job.

Every guide has these pages, in this order in the sidebar (the "In production" page is optional,
and the capstone may come earlier; see its row):

| Page | File | Contents |
|---|---|---|
| Index | `index.md` | What the guide is for, who it is for and what they need first; "How the guide is organised"; "The running example"; "Setting up"; "Conventions"; "Where this guide fits" (learning paths it belongs to, what to read next) |
| Parts | one file per part, named by topic | See [A part](#a-part) |
| Capstone | `capstone.md` | One project that uses most of the guide, with every command and its output. Usually the last part; a capstone that later parts build on may sit mid-guide under another file name (the CQL guide's `worked-example.md`), and the index says where it is. "Extend it" tasks are optional; each one has a starting point and a definition of done |
| In production | `in-production.md` | Optional. What changes outside the lab: security, operations, scale, governance, choosing products |
| Cheat sheet | `cheat-sheet.md` | Commands, requests and patterns from the guide only (nothing it does not teach) |
| Glossary | `glossary.md` | Every term the guide uses, in alphabetical order |
| Where to learn more | `where-to-learn-more.md` | Outside resources, and an "On this site" list naming **every** other guide with a clause on how it relates |
| Sources | `sources.md` | "Versions used", sources by kind, "Test runs" (dated), and "Licences and terms of use" (see [Licences](#licences)) |

The **Conventions** block on the index says, as bullets: the versions everything was checked
against and when; how examples are written (curl, Python, which shell); identifiers the reader
will meet; which other guides' subjects it explains in place; where the sources are.

Sidebar groups are named by each guide, with "Reference" last everywhere (cheat sheet, glossary,
where to learn more, sources). The "Reference" group does not count towards reading progress.

## A part

```markdown
---
title: "Plain title, sentence case"
description: "One or two sentences on what the reader will be able to do. At most 160 characters, no truncation."
sidebar:
  order: 7
  label: "7. Short title"
---

Opening paragraph: what this part does and why it matters, in two to four sentences.

## Sections, each answering one question

...

## Things to try

1. The task, in one or two sentences.

   <details><summary>What you should see</summary>

   The expected result, and why.

   </details>

## Sources

- Each source this page relies on, with a link and the date checked.
```

- **One idea per section.** Define each new term the first time it is used, in the text, and add
  it to the glossary.
- **Part numbers** live only in `sidebar.label`. Link to a part with link text that ends in its
  number (`[Part 12](../security/)`); the build renumbers it on the site, and
  `scripts/check-part-links.py --fix` corrects the Markdown (CI fails until you do). Never write a
  part number as plain text in a sentence if a link can carry it.
- **Never rename a published page.** If you must, add it to `src/legacy-pages.json`.
- **Search engines** read the `description` (search results cut it after about 160 characters)
  and the title. When a title is used by more than one page, such as "Glossary", `src/routeData.ts`
  adds the guide's name to the page's `<title>` ("Glossary · FHIR"); the heading is unchanged.
  It also adds schema.org data to every page. The sitemap leaves out `/progress/` (which is also
  marked `noindex`) and dates each page by its last commit (`astro.config.mjs`).
- **Every part ends with "Sources"**, even if short.

## Labs

- **Runnable in the workbench exactly as written.** Start every lab block by saying which folder
  the reader is in ("From the root of the guides repository:"). If the workbench uses a wrapper
  (`validator`, `publisher`, `synthea`), the page uses the wrapper and says what it does outside
  the workbench.
- **Outputs are real**, copied from a run, trimmed only with a visible `...`. Paths in output are
  relative to the folder the reader is in. If a value changes between runs (ids, times, keys,
  timings, anything random), say so next to the output. As each guide is fixed in the
  correctness round, every output block that CI can produce becomes a
  [checked output](#checked-outputs).
- **CI runs the page's commands**, not a different script that happens to do the same. If a page
  shows a command, CI runs that command. If a part cannot be tested in CI (a public server, a
  browser step), the page says so in one sentence.
- **Deterministic data.** Generators take a fixed seed. Results that depend on timing or ordering
  are made deterministic (sort before training, fixed seeds) or the page says how much they vary.
- **No shared public server is written to.** Public demo servers (DHIS2's demo, HAPI's public
  server, tx.fhir.org) are for reading and dry runs only. Write labs run against a local server
  in the workbench.
- **Clean-up.** The capstone ends with a "Cleaning up" paragraph: which folders are safe to
  delete, and the `docker compose ... down -v` command for the profile.
- **Long waits are stated** ("loading takes about two minutes"), with the memory a step needs if
  it is more than the profile's stated minimum.
- **Something to write.** Every guide has at least one step where the reader writes 10 to 30 lines
  themselves, with the expected output; the repository holds the full script as the answer. More
  are welcome where they fit.

### Checked outputs

An output block is checked when the line just before its fence names the command that prints it:

```markdown
<!-- check-output dir=examples/analytics/ml run="python3 train.py" -->
```

`scripts/check-outputs.py` runs the command with bash from `dir` (relative to the repository root),
stderr included, and compares the result with the block line by line:

- a line holding only `...` matches any number of lines (so a real output line that is just `...`
  cannot be checked);
- `mask="REGEX"` (repeatable, always quoted) hides values that change between runs, which the page
  also says in words;
- `live="REGEX"` (repeatable, always quoted) hides values that come from a public server's current
  release (counts, displays and edition dates on tx.fhir.org), which change when it loads a new
  one. The deploy run masks them, so a release there does not block deploys; the weekly workflow
  `live-outputs.yml` compares them with `--live` and fails when they have aged. The page names the
  edition or date its values come from. A guide's own scripts that compare such values do so only
  when `LIVE_CHECKS=1`, which the weekly workflow sets;
- `exit=N` expects another exit status (`exit=any` accepts any); `timeout=SECONDS` (default 600).

The comment must be alone on its line; `lint-pages.py` reports one it would skip. Each guide's CI
job runs the check at its end, after the labs have run, taking the pages in sidebar order: a block
must show what a rerun prints, or mask what differs. The shared pages are checked in the FHIR job;
the DHIS2 guide's blocks under `examples/dhis2/capstone` and `examples/dhis2/setup` run in one job,
the rest on the demo copy. Use markers in `.md` pages (an HTML comment is not valid in `.mdx`).
`--list` counts the text blocks on each page that have no check yet.

A block that CI cannot produce (a public server whose data changes, a browser step) has no check,
and the page says so in one sentence.

`check-outputs.py`, `lint-pages.py` and `scan-safety.py` fail CI only for guides listed in
`scripts/strict-guides.txt`; for the others they report. (`check-part-links.py` and
`check-pins.py` always fail on a finding.) A guide goes on the list when its review fixes have
landed and every check passes for it, and stays there.

## Exercises

The section is always called **Things to try** and comes just before "Sources".

- Each exercise has a **"What you should see"** block (a collapsed `<details>`), with the result
  (from a real run, where there is one) and the reason. An exercise without a checkable answer is
  not finished.
- Exercises that edit files say "work on a copy" or "undo the change with `git checkout <file>`
  afterwards", and never leave a later part broken.
- If doing an exercise correctly makes a check print `FAIL`, the exercise says so.
- Test every exercise, as written, on the data the guide uses. An exercise whose answer is "zero
  on this data" must say so and why.
- A "why" question needs the page to have given the reader what they need to answer it.

## Primers and prerequisites

- The index says exactly what the reader needs first ("a little Python and HTTP", "basic SQL"),
  and the home page card says the same. All guides say "No health knowledge assumed". The minimum
  Python version is 3.11 everywhere.
- A guide that uses FHIR explains, in its own primer, everything its labs need: resource,
  reference, identifier (`system|value`), CodeableConcept and `coding`, Bundle and transaction,
  conditional create and update, search parameters, operations (`$name`, `[base]`), `Parameters`
  and `OperationOutcome`, `meta`, `contained`, profile. Link to the site's shared primer,
  [FHIR for the other guides](src/content/docs/fhir-primer.md), rather than writing a fifth version.
- Clinical words (contrast, antigen, titre, systolic) are glossed at first use and in the glossary.
- Words that mean different things in different guides (transaction, instance, UID, profile...)
  are listed on [Words that change meaning](src/content/docs/words.md); use the guide's meaning
  explicitly where confusion is likely.

## Writing style

- **British spelling** in prose (immunisation, artefact, authorise). Names keep their owners'
  spelling (`Immunization`, "WHO Immunizations IG", "artifact" in a specification's own term).
- "Part", never "chapter". "Things to try", never "Try it".
- Short sentences. No em dashes. Plain words over jargon; when jargon is needed, define it.
- **Guide names** in prose: "the FHIR guide", "the CQL guide", "the DHIS2 guide", "the SMART
  Guidelines guide", "the terminologies guide", "the analytics guide", "the CDS Hooks guide",
  "the DICOM guide", "the HIE guide".
- **Codes** are written with their exact display from the code system (`85354-9` "Blood pressure
  panel with all children optional"); a shorter name is fine as a CQL alias or in prose.
- **Versions** are written with their date the first time ("IPS 2.0.1, published ..."), and the
  Conventions block and sources page agree.

## Accuracy and sources

- Check every specification claim against the specification itself, every tool claim against the
  tool (by running it) or its source, and every legal or licence claim against the licensor's own
  page. Record the date.
- Claims from memory that you cannot check are marked "unverified" in the text, or left out.
- When the specification and a tool disagree, the page says both and which version of the tool.
- Tool bugs that affect a guide are recorded once, on the guide that teaches the operation, and
  linked from the others ("Known limits of HAPI 9.0.0").
- When a newer, fixed version of a pinned tool is released, upgrade **every** guide to it in one
  change and rerun all checks. Until then, document the bug.
- **Pages do not track releases.** No "the newest version", "a newer version exists" or "X
  followed on (date)" lines: they go stale within weeks. A pinned version carries the date it was
  checked, and upgrades happen as above. A recorded tool bug may name the version that fixes it.
- **Laws:** state only what the issuer's own page says (the official journal, the regulator, the
  ministry), naming the law, the country and the year, and say "this is not legal advice". No
  bill progress and no proposals still being negotiated: they date too fast. The analytics guide
  holds the site's law sections, covering the EU, the US and at least a few low- and middle-income
  countries; other guides keep one dated sentence and link there.

## Licences

The sources page of every guide ends with **"Licences and terms of use"**, a three-column table
(Resource, Terms, What it means for you) with a row for every external resource the guide uses:
specifications, code systems, servers, software, sample data, container images (including
non-open licences such as MongoDB's SSPL). Reuse the shared wording in other guides' tables.

Fixed rules:

- **SNOMED CT.** The site quotes only Global Patient Set content (a concept identifier with its
  fully specified name or preferred term, and its status, under CC BY-ND 4.0), as single facts. It
  does not quote synonyms, relationships or attribute values, and does not print or commit lists of
  codes worked out from the hierarchy; code that needs such a list builds it at run time. Labs teach
  hierarchy, subsumption, relationships and roll-up on the site's invented teaching code system, not
  on SNOMED CT. A lab may still run a hierarchy query (ECL) on SNOMED CT through a public server;
  the page then prints only the number of concepts and the edition, never the codes. The site does
  not describe any use as exempt from the licence (evaluation, learning, teaching), and using SNOMED
  CT's hierarchy in a system needs an Affiliate Licence. Pages point readers outside member and
  low-income countries to SNOMED International's own browser. The site does not ask SNOMED
  International for permissions.
- **The teaching code system.** Invented codes with plainly made-up names (*Example disorder A*,
  *Severe form of example disorder A*) that copy only the structure of a clinical terminology:
  top-level kinds, *is a* links, a concept with two parents, attributes with values. No display,
  link or attribute matches a SNOMED CT concept or relationship (check each new display with a
  search on tx.fhir.org), and none makes a clinical claim; pages explain the running examples
  clinically, never through the teaching hierarchy. Every page that uses them says they are
  invented and are not SNOMED CT. Their ids (such as `T-1001`) cannot be mistaken for SNOMED CT
  ids, and their system URI is the site's own. They run
  on the workbench's HAPI server, so their labs run for real; anything HAPI cannot do with them is
  left out, not imitated.
- **ICD-11.** Never accept WHO's licence on the reader's behalf (`ICD_ACCEPT_LICENSE`). Link the
  licence text where the reader accepts it.
- **WHO SMART Guidelines content** is CC BY-NC-SA 3.0 IGO. Anything adapted from it (CQL, FSH,
  value sets) carries that licence, credits WHO, and states WHO's adaptation disclaimer. It is
  carved out of the site's MIT and CC BY statements in NOTICE and the example's README.
- **LOINC, UCUM, DICOM, IHE, HL7**: state their terms in the table; follow them.
- **Public servers** (tx.fhir.org, demo servers): state their terms and that they grant no
  licence to the content they serve. Never send real patient data to them.
- **NOTICE** lists every piece of third-party material in the repository.

## Example code

Code that teaches a security, privacy or safety pattern must be safe to copy:

- **Fail closed.** Access checks deny when nothing matches. De-identifiers keep only what they
  know is safe (an allow-list), never pass unknown data through. Checks that cannot tell, refuse.
- **Say what it doesn't do.** Every such sample has a "What this example does not do" list next to
  it (for example: no user identity, no audit storage, no certificate revocation).
- **Negative tests.** Tests show the attack failing, not only the happy path: a token sent to the
  wrong audience, a batch request that tries to bypass consent, a file with an unknown attribute.
  Examples run the standard ones that apply to them: code that reads decimal values shows `1.10`
  coming back as `1.10`; code that uses clinical results shows an `entered-in-error` record left
  out; logic given an input it cannot evaluate refuses instead of answering.
- **Secrets** come from the environment or a gitignored file, never from the repository or a
  Compose file. Demo keys are named as demo keys, and code refuses to fall back to them silently.
  Generated passwords, private keys and certificates are gitignored.
- **Never follow addresses found in data** with credentials attached (paging links, `fullUrl`s);
  check the origin first.
- **No real orders or irreversible actions from a suggestion**: drafts, not active orders.
- **Exact numbers.** Decimal values from health data are never parsed into binary floats.
- **Status filters.** Searches and summaries of clinical results say which statuses they keep
  (`final`, `amended`, `corrected`), and never include `entered-in-error`.
- `scripts/scan-safety.py` flags `float(`, `parseFloat(` and `Number(`, and `Observation?` searches
  with no `status`. It does not see floats made by a JSON parser or search parameters passed
  separately, so passing it is not proof. A flagged line that is safe for another reason says why,
  on the same line or in a comment line just above: `# safety-ok: a count, not a value from health data`.
- **Match the specification's semantics** in teaching code, or say where and why it departs.

## The workbench

- One image (`workbench/`), multi-arch (amd64 and arm64), with every tool pinned. New tools go in
  the image and the "What is in the workbench" table on the setup page, with versions.
- Readers get the image by a dated tag that `workbench/compose.yaml` names
  (`guides-workbench:YYYY-MM-DD`). When the image changes, put a new date there in the same
  commit; CI pushes that tag from main and refuses to move an existing one to another image.
- One Compose profile per guide, named like the guide's folder. Server images are pinned to a
  version that has arm64 builds.
- **Every published port is bound to localhost**: `"127.0.0.1:8080:8080"`. The lab servers have
  no real access control.
- One HAPI FHIR version across the site: the same image tag wherever the image is named, in
  Compose files, examples and pages (`scripts/check-pins.py` checks it in CI). HAPI with clinical reasoning always runs with the CQL compiler's date range optimisation off, wherever a page or Compose file starts it; the CQL guide's [Known limits of HAPI 9.0.0](src/content/docs/cql/worked-example.md#known-limits-of-hapi-900) says why.
- A guide that teaches against a shared public server offers a local copy for writes and for when the public one is down, as the DHIS2 guide's `dhis2-demo` profile does, and CI tests against the copy.
- A CI job per guide runs every lab twice from empty servers (`.github/workflows/deploy.yml`).
- A Codespaces dev container per profile (`.devcontainer/<guide>/`), without prebuilds.

## Scenario and data

All data is synthetic. The guides share one imaginary world; keep it consistent and record new
people and places here before using them.

| Name | Who or what | Used in |
|---|---|---|
| Amina Rahman (full name Amina Begum Rahman) | Patient, born 12 April 1988, type 2 diabetes, HbA1c tests | FHIR, CQL |
| Grace Okafor, Dr Kwame Osei, Tomás Rivera | A patient with hypertension, her doctor, and a patient using an app at home | FHIR (SMART App Launch) |
| Parvin Sultana, Elora Gomes; Hasina Khatun, Mitu Barua, Rafiq Uddin, Sabina Ferdous, Hanif Molla | A community health worker and a nurse at Riverside Clinic; patients in the worker's northern catchment | FHIR (offline-first apps) |
| Rina Akter (CN-000123), Selim Hossain | A Riverside patient with hypertension, born 12 April 1990, in the IG examples and the clinic app; the nurse who records her readings | FHIR (Parts 12, 13 and the capstone) |
| Laila Rahman (CN-000245), Shirin Sultana (CN-000318), Farida Yasmin (CN-000402), Imran Ali (CN-000403), Nasima Begum (CN-000511) | Riverside patients: a hypertension follow-up through a form (born 3 August 1971); lab results from the district hospital (born 17 May 1968); a patient summary for a referral (born 30 November 1962: hypertension, a penicillin allergy); a patient the clinic knows nothing about (born 2 April 1985); consent to share (born 21 July 1975: hypertension and depression) | FHIR (forms, HL7 v2, patient summaries, consent) |
| Halima Khatun, Habib Khatun | Test patients born the same day (15 January 1932), registered for a `$match` on the client registry; not related to Hasina Khatun | FHIR (Part 15) |
| Riverside Clinic | A primary care clinic in Northbrook district (in the DHIS2 guide's Part 15, a district of the invented "Example Country") | FHIR (forms, patient summaries), CDS Hooks, terminologies, DICOM, DHIS2, HIE |
| Hilltop Clinic | A second clinic in Northbrook district, which reports hypertension data with a mistake on purpose | DHIS2 (Part 15) |
| Northbrook district | The HIE guide's district, with Northbrook District Hospital, the district lab and Southfield General Hospital; the org unit "Northbrook District" in the DHIS2 guide's Part 15 | HIE, DHIS2 |
| Nasrin Akter | Patient registered twice (once as "Nasreen Akhter", on purpose, for record linkage) | HIE |
| Dr Farhan Kabir, Lubna Sen, Dr Imtiaz Rahman | A Southfield doctor and nurse, and a Riverside doctor, who hold signed user tokens (Part 16) | HIE |
| Moni Das, Tahmina Rahman, Arif Hasan, Shila Ghosh | Health workers in the facility registry (Riverside, the district hospital, the laboratory, Southfield); Moni Das is also the Riverside nurse (staff number S-017) in the FHIR guide's forms and consent parts | HIE, FHIR |
| Rumana Chowdhury | A woman the district has never registered, used for a registration desk's `$match` | HIE |
| "Mergetest" One, Two and Intruder (CN-990001, DH-990001, SG-990001) | Test-only patients that `examples/hie/enforcement.py` registers, merges and refuses; they appear on no page | HIE |
| Asha Pillai, Ben Okafor, Chen Wei, Dara Islam, Eli Haddad, Fay Mensah (`cds-asha` to `cds-fay`) | The CDS Hooks test patients: blood pressure and kidney function; Fay's medicine is a reference to a Medication | CDS Hooks |
| Dr Lee (Dr Sam Lee, `Lee^Sam^^Dr` in the DICOM files) | A Riverside Clinic doctor | CDS Hooks, DICOM |
| Farah Ahmed (RV-1001), Nayeem Mahmud (RV-1002) | Imaging patients: a lung nodule followed up; a man born 2 September 1958, with a cough, booked for a new chest CT | DICOM |
| Rahim Uddin | The Riverside radiographer named in the example CTs' private element | DICOM |
| Tariq Hossain (`tariq-02`), Purnima Das (`purnima-03`), Zahid Uddin (`zahid-04`), Nadia Islam (`nadia-05`), Salma Begum (`salma-06`), Faisal Ahmed (`faisal-07`) | The CQL test patients beside Amina, in `examples/cql/data/`: Tariq, born 20 February 1974, diabetes, HbA1c 7.0%; Purnima, born 1 August 1946, diabetes, HbA1c 10.2%; Zahid, born 11 November 1990, diabetes, no HbA1c test; Nadia, born 5 January 1995, no diabetes; Salma, born 3 March 1958, diabetes, HbA1c 10.4%, palliative care; Faisal, born 9 September 1979, a metformin order that points to a Medication and a retinal exam not done | CQL |
| Sierra Leone demo | DHIS2's demo database (a real country, demo data) | DHIS2 |
| Massachusetts | Synthea's default geography for the analytics data | Analytics |

Rules: one name means one person across the site, and a person's facts (age, conditions) do not
change between guides; avoid giving two people the same first name. Facilities keep one district.
Real places are used only where a tool's demo data requires it, and the page says the data is
synthetic. Check a page's details against this table before adding to it.

## Cross-links and learning paths

- When two guides explain the same topic, each links to the other at that point, both ways. Use
  relative links (`../../hie/documents/`), with a heading anchor where it helps.
- Every guide's "Where to learn more" has an "On this site" list naming all the other guides.
- Learning paths are in `src/components/LearningPaths.astro`. Each step that is a partial guide
  has a note listing exactly the parts the next guides rely on. Check the order builds up:
  nothing is assumed before it is taught.
- Each guide's index has a "Where this guide fits" section naming its paths and what to read next.

## Checklists

### Adding a guide

1. Share the outline, colour and scenario with Samiul before starting.
2. `src/content/docs/<guide>/` with every page in [Structure of a guide](#structure-of-a-guide).
3. `sidebar.config.mjs`: a topic with its own groups and "Reference" last; `src/components/Sidebar.astro`: colour
   and icon.
4. Home page card (`src/content/docs/index.mdx`), cover art (`src/assets/guide-<guide>.svg`, no SVG
   filters), social image (`design/social/render.py`, `src/routeData.ts`).
5. Learning paths: add the guide to every path it belongs to, with part notes; check the order.
6. Examples in `examples/<guide>/` with a README and a `run.py` (or equivalent) that checks every
   lab; a workbench profile with ports on localhost; a dev container; a CI job, added to the
   deploy job's `needs`.
7. Setup page (`run-the-examples.md`): profile row, ports, Codespaces row, tools table.
8. Cross-links both ways with every guide that touches the same topics; add the guide to every
   other guide's "On this site" list; add it to the field map (`field.md`), and to the FHIR primer
   (`fhir-primer.md`) and the words page (`words.md`) where it relies on FHIR or uses a word
   differently.
9. README (guide table, tested examples, repository layout), NOTICE (third-party material),
   AUTHORING.md scenario table.
10. Build, check, screenshot (below), then a review run (`review/`).

### Adding or changing a part

1. Follow [A part](#a-part); check facts against primary sources.
2. Commands run in the workbench as written; outputs from a real run, marked as
   [checked outputs](#checked-outputs); CI runs them.
3. "Things to try" with answers.
4. New terms in the glossary; new commands in the cheat sheet; new sources in the part and on the
   sources page; new external resources in the licence table.
5. Cross-links both ways; learning path notes if parts that others rely on moved; the field map,
   the FHIR primer and the words page if the part changes what they say.

### Fixing review findings

1. Change only what the approved fix plan lists. Anything new goes to the plan's backlog.
2. Run the guide's CI job locally, with its checked outputs, `lint-pages.py` and `scan-safety.py`.
   When every check passes, add the guide to `scripts/strict-guides.txt`.
3. A fresh learner agent reruns the changed parts and reports what failed.
4. Samples or screenshots to Samiul, then commit; ask before pushing.

### Before every push

1. `npm run build` succeeds; the link and anchor checks report nothing broken;
   `scripts/lint-pages.py`, `scripts/scan-safety.py` and `scripts/check-pins.py` pass.
2. Every CI job affected passes locally (`.github/scripts/wb ...`).
3. Screenshots of changed pages, light and dark, shown to Samiul.
4. Ask before pushing. Never commit secrets, keys, generated passwords or local proxy
   certificates.

## Reviews

The guides are reviewed by expert and learner agents about every three months, after a new guide,
and after any large addition. How to run one, and the log of past runs, is in
[`review/README.md`](review/README.md). A quarterly scheduled task asks Samiul before each run.
