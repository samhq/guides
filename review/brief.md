# Health Data Guides review: shared brief

Every agent in a review run reads this file first, then [expert.md](expert.md) or
[learner.md](learner.md).

Health Data Guides (healthdataguides.com) is a free site of hands-on guides on health data
standards and systems, written by Samiul Hoque. Text is CC BY 4.0, code is MIT. The guides are not
tied to any organisation or tech stack. They teach by building, with imaginary scenarios (Riverside
Clinic, Northbrook district and so on), and every lab is tested in CI. How the guides are meant to
be written is in [AUTHORING.md](../AUTHORING.md): judge them against it too, and report where the
rules there are wrong or missing.

The site's source is a local clone of github.com/samhq/guides (Astro Starlight), called `$REPO`
below. Each guide has its pages in `src/content/docs/<guide>/` and its code in `examples/<code>/`:

| Guide | Pages folder | Code folder | Workbench profile |
|---|---|---|---|
| FHIR | fhir | fhir | fhir |
| CQL | cql | cql | cql |
| DHIS2 | dhis2 | dhis2 | dhis2 |
| WHO SMART Guidelines | smart | smart | smart |
| Clinical terminologies | terminology | terminology | terminology |
| Analytics and privacy | analytics | analytics | analytics |
| CDS Hooks | cds-hooks | cds | cds |
| DICOM | dicom | dicom | dicom |
| Health information exchange (HIE) | hie | hie | hie |

If the repository has guides that this table does not list, review them too, and add them here in
the run's notes.

Other files that matter:
- `sidebar.config.mjs`: the reading order of every guide's pages (follow it, not the file names).
- `src/content/docs/index.mdx` and `src/components/LearningPaths.astro`: the home page and the
  learning paths across guides.
- `src/content/docs/run-the-examples.md`: how readers set up the workbench (one Docker image with
  every tool, plus a Compose profile per guide that starts that guide's servers).
- `workbench/`: the image and `compose.yaml`. `.github/workflows/deploy.yml`: what CI checks.
- Links between pages are relative (`../part/`, `../../other-guide/part/`). A plugin renumbers
  "Part N" link text at build time, so a link's text may not match the number you expect from
  the file; check the target file, not the text.

## Rules for every agent

- **Report only.** Do not edit, create or delete anything in `$REPO`. Do not run git commands that
  change anything, and never push. Write only your own report file (named in your task) and
  scratch files under `/tmp/<your-name>/`.
- Do not ask for, type or store any password, token or licence acceptance. Where a guide asks the
  reader to accept a licence (WHO's ICD-API) or use a real account, note it and skip that step.
- Public demo servers (DHIS2's demo, HAPI's public server, tx.fhir.org) are for reading and dry
  runs only: never write to them, even if a page says to. Use the local servers in the workbench.
- Some sites may be unreachable from the workspace. Read the repository instead of the live site.
  Never try to get around a block.
- Every finding needs: where (file and heading, or line), what is wrong or missing, why it matters
  to a reader, the evidence (a quote of under 15 words, a command and its output, or a source
  URL), and a suggested fix in one or two sentences. Give each a severity:
  - **Critical**: wrong in a way that would mislead a reader, break a lab, or create a
    safety, privacy, security or licensing problem.
  - **Major**: a real gap, outdated version, confusing explanation, or missing step.
  - **Minor**: wording, small inconsistency, nice-to-have.
- Be honest and specific. Do not pad the report with praise; one short "what works well"
  section is enough. Do not report a problem you have not checked. If you are unsure, say so and
  mark the finding "unverified".
- If a finding repeats one from an earlier run that was marked fixed, say so: it is a regression.
- Write in plain British English, short sentences, no em dashes.
