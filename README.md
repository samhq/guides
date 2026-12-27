# Health Data Guides

Practical guidebooks on health data standards and systems, written for people new to the topic, published at
**https://healthdataguides.com/**.

| Guide | What it covers |
| --- | --- |
| [FHIR](https://healthdataguides.com/fhir/) | Resources, data types, terminology, the REST API, search, profiles, validation, SMART security, Bulk Data, forms, HL7 v2, patient summaries, consent, building FHIR apps and libraries, and offline-first sync. Labs in curl, Python, Java/Kotlin and JavaScript. |
| [CQL](https://healthdataguides.com/cql/) | Clinical Quality Language from first library to a full quality measure, then ELM, engines, the reference tooling and building your own. |
| [DHIS2](https://healthdataguides.com/dhis2/) | Org units, data sets, the category model, indicators, aggregate data exchange, tracker, analytics, data quality and FHIR, then an integration that reports a measles indicator from FHIR records to your own copy of the DHIS2 demo. |
| [WHO SMART Guidelines](https://healthdataguides.com/smart/) | The five layers, reading a Digital Adaptation Kit and an L3 implementation guide, decision support, indicators, data capture, country adaptation, tooling and engines, then WHO's measles recommendation run against WHO's own test patients. |
| [Clinical terminologies](https://healthdataguides.com/terminology/) | SNOMED CT, LOINC, ICD-10 and ICD-11, UCUM, ATC and CVX in depth, value set design, mapping, terminology server operations and running a server, then value sets, validation, mapping and decision support for measles and pre-eclampsia. |
| [Analytics and privacy](https://healthdataguides.com/analytics/) | Why health data is hard to analyse, records to tables, SQL-on-FHIR views, cohorts and indicators, OMOP, data quality, privacy principles, de-identification and releasing aggregates safely, then a pipeline from synthetic FHIR records to suppressed tables, and a prediction model tested for leaks, calibration, subgroups, drift and privacy. |
| [CDS Hooks](https://healthdataguides.com/cds-hooks/) | Discovery, hooks and context, prefetch, cards, suggestions, links, system actions, feedback, signed JWTs and FHIR tokens, safe card design, and PlanDefinition with `$apply`, then a CDS service in Node.js with CQL rules and a client in Python. |
| [DICOM](https://healthdataguides.com/dicom/) | DICOM files, data elements, IODs and SOP classes, pixel data, classic networking and DICOMweb, viewers, segmentations and measurement reports, DICOM and FHIR, de-identification, worklists and MPPS, and TLS, on synthetic images with Orthanc, OHIF and Python. |
| [Health information exchange (HIE)](https://healthdataguides.com/hie/) | The OpenHIE architecture, an interoperability layer (OpenHIM) and a mediator, patient identity and record linkage (by hand and with Splink), a client registry with HAPI FHIR's MDM, PIXm and PDQm, a facility registry (mCSD), a shared health record with patient summaries, documents (MHD), notifications, orders and referrals, security and consent, on a synthetic district of 2,000 people. |

The guides assume no health knowledge, only some programming; each guide's first page says exactly what it expects. [AUTHORING.md](AUTHORING.md) is how they are written, and [review/](review/) how they are checked.

## Tested examples

The FHIR examples in [`examples/fhir`](examples/fhir) run on every push against a HAPI FHIR server
and a SMART launcher: the four labs (curl, Python, Java and Kotlin, JavaScript), the two
implementation guides (compiled with SUSHI, every instance validated, broken test resources checked
for the right errors), the capstone, forms, HL7 v2, patient summaries, SMART launches,
Subscriptions and Bulk Data, and the examples on the "FHIR for the other guides" page. The labs and
capstone run twice. See [`examples/fhir/README.md`](examples/fhir/README.md).

Every CQL example in the CQL guide lives in [`examples/cql`](examples/cql) and is
compiled with the reference CQL translator and run against sample patients on every
push. If an edit changes a result, CI fails. See [`examples/cql/README.md`](examples/cql/README.md).

The DHIS2 capstone in [`examples/dhis2`](examples/dhis2) is checked the same way: its Python and
CQL versions must produce the same report from the same FHIR records. See
[`examples/dhis2/README.md`](examples/dhis2/README.md).

The SMART Guidelines capstone in [`examples/smart`](examples/smart) downloads WHO's immunizations IG
1.0.0 and test patients, runs the measles decision table and an indicator, and must reproduce
WHO's own expected results. See [`examples/smart/README.md`](examples/smart/README.md).

The terminology capstone in [`examples/terminology`](examples/terminology) checks its value sets,
coded records and local code map offline on every push, from stored expansions; run with `--online`,
it compares them with tx.fhir.org. See [`examples/terminology/README.md`](examples/terminology/README.md).

The analytics capstone in [`examples/analytics`](examples/analytics) generates synthetic patients with
Synthea from fixed seeds on every push, runs the whole pipeline (views, models, quality checks,
de-identification and suppressed releases) and compares every output with stored expected files. It
also runs the official SQL-on-FHIR tests, checks its view runner against an independent one, and trains and evaluates the machine learning part's model, comparing every number on that page with a fresh run. See
[`examples/analytics/README.md`](examples/analytics/README.md).

The CDS Hooks examples in [`examples/cds`](examples/cds) are a CDS service in Node.js and a client in
Python. On every push, the service's tests run, and an end-to-end check runs the client against the
service and a HAPI FHIR server, twice. See [`examples/cds/README.md`](examples/cds/README.md).

The DICOM examples in [`examples/dicom`](examples/dicom) generate synthetic CT and radiograph studies,
then run every lab in the guide against Orthanc and a HAPI FHIR server: files, networking, DICOMweb,
reports, FHIR, de-identification (with its own unit tests), worklists and TLS. On every push, CI runs
all 38 checks twice. See [`examples/dicom/README.md`](examples/dicom/README.md).

The HIE examples in [`examples/hie`](examples/hie) generate a synthetic district of 2,000 people and
their registrations at three facilities, then run every lab in the guide against OpenHIM, the guide's
mediator and two HAPI FHIR servers: record linkage (checked for precision and recall), the client
registry, the facility registry, the shared record, documents, notifications, orders, TLS and consent.
On every push, CI runs all the checks twice. See [`examples/hie/README.md`](examples/hie/README.md).

## Running the site locally

Requires Node.js 22 or later.

```bash
npm install
npx playwright install chromium   # once: used to draw the diagrams at build time
npm run dev        # http://localhost:4321/
npm run build      # production build in dist/
```

The site is built with [Astro Starlight](https://starlight.astro.build). Search,
light and dark themes, and navigation are built in. Diagrams are written as
[Mermaid](https://mermaid.js.org) code blocks or inline SVG, so they are plain text
you can edit. Mermaid blocks are drawn to SVG when the site is built
(`plugins/mermaid-prerender.mjs`), in a light and a dark version, so readers' browsers
never run Mermaid. To use an existing Chrome instead of Playwright's, set `CHROME` to its
path.

## Repository layout

```
src/content/docs/
  index.mdx            home page
  run-the-examples.md  setting up the workbench
  field.md             the field at a glance: which guide covers what
  fhir-primer.md       FHIR for the other guides, on one page
  words.md             words that change meaning between guides
  <guide>/             one folder per guide (fhir, cql, dhis2, smart, terminology,
                       analytics, cds-hooks, dicom, hie), one page per part
src/components/        home page cards, learning paths, sidebar, footer
examples/<guide>/      each guide's tested code, data and checks (CDS Hooks: examples/cds)
workbench/             the Docker image with every tool, and compose.yaml with one profile per guide
.devcontainer/         one GitHub Codespaces configuration per guide
grammars/              CQL syntax highlighting
plugins/               build-time Mermaid rendering, link marks and legacy redirects
review/                how the guides are reviewed, and the log of reviews
scripts/               page checks run in CI: part links, code fences, checked outputs, unsafe
                       patterns in example code, one HAPI FHIR version; and site statistics
.github/workflows/     build, verify every guide's examples, deploy to GitHub Pages
AUTHORING.md           how guides and parts are written
```

## Adding a guide

Follow the checklist in [AUTHORING.md](AUTHORING.md#adding-a-guide). It covers the pages every
guide has, the sidebar, the home page card and learning paths, the examples and their CI job, the
workbench profile and dev container, the setup page, cross-links with the other guides, NOTICE,
and a review run.

## Page names and part numbers

Page files, and so page addresses, are named by topic, not number: `fhir/security.md` is
served at `/fhir/security/`. The reading order lives only in `sidebar.config.mjs`, so a part
can be added or moved without changing any address.

Part numbers live in each page's `sidebar.label` (`"12. Security"`). When you insert or
move a part, renumber the labels to match the sidebar order. Links whose text ends in a part
number, such as `[Part 12](../security/)` or `[FHIR Part 12](../../fhir/security/)`, get the
target's current number when the site is built (`plugins/link-marks.mjs`), so they never go
stale; part numbers written as plain text have to be updated by hand.

Never rename a page that is already published. If you must, add the old and new ids to
`src/legacy-pages.json`: `plugins/legacy-redirects.mjs` then serves a page at the old
address that forwards to the new one, and readers' saved progress is carried over. The file
already lists the numbered addresses the guides used until December 2026.

## Contributing

Corrections and improvements are welcome. Every page has an "Edit page" link that
opens the file on GitHub.

## License

- Guide text and diagrams: [CC BY 4.0](LICENSE). You may share and adapt them with attribution.
- Code and examples: [MIT](LICENSE-CODE), except `examples/smart/adaptation/ig/`, which adapts WHO content and is CC BY-NC-SA 3.0 IGO (see NOTICE).
- Third-party material (codes and terms from code systems, short quotations from specifications, and a few copied files) stays under its owners' terms, listed in [NOTICE](NOTICE). Each guide's Sources page ends with a summary of the terms of the resources it uses.

## Social preview images

`public/og/` holds the images shown when a link is shared: `home.png` for the landing page, and one per guide (`fhir.png`, `cql.png`) for every page in that guide. `src/routeData.ts` picks the image by the page's folder. To add a guide, add its entry in `design/social/render.py` and in `GUIDE_IMAGES` in `src/routeData.ts`, then run `python3 design/social/render.py` (needs Python Playwright). Each image's URL carries a short hash of the file (`?v=…`), so link previews that cache by URL pick up a changed image.

The card art in `src/assets/guide-*.svg` uses no SVG filters (such as `feDropShadow`): Safari on iPhone and iPad draws filtered parts of an SVG image blurry, so shadows are drawn as plain shapes.

## Privacy and visit counts

The site counts page views with Cloudflare Web Analytics, which uses no cookies. The
[privacy page](https://healthdataguides.com/privacy/) (`src/content/docs/privacy.md`)
says what is recorded; update it before the site starts recording anything new.

`.github/workflows/stats.yml` runs daily and copies the last few days of counts to
the `stats` branch (`pageviews.csv`, and `summary.json` with totals per guide), because
Cloudflare keeps full detail for only about a week. Nothing on the site reads these
files yet. `summary.json` sets `ready_to_show` once at least four guides have 1,000
visits each and every guide has at least 500, counted since counting began. The workflow needs two repository secrets, `CLOUDFLARE_API_TOKEN` (an API token
with Account Analytics: Read) and `CLOUDFLARE_ACCOUNT_ID`; without them it skips.
Run `scripts/stats/snapshot.py --help` for the details.

## Reading progress and link marks

Readers' progress is kept only in their browser's local storage (`hdg-progress`); nothing
is sent anywhere. `src/scripts/progress-head.js` is inlined into every page's head and
turns the saved progress into a few CSS rules, so sidebar ticks and ticks on links appear
before the page is drawn, without scanning the page. `src/scripts/progress.ts` (loaded by
`src/components/Footer.astro`) records visits, runs "Mark as done" and the "Next" shortcut,
and fills in the guide switcher, the homepage and the
[Your progress](https://healthdataguides.com/progress/) page.
`src/pages/progress-manifest.json.ts` lists each guide's pages for the percentages, taken
from `sidebar.config.mjs`: every group except "Reference" counts.

`plugins/link-marks.mjs` marks links at build time: links to other sites get the class
`ext-link` (an arrow icon in `custom.css`, and "(external site)" for screen readers), and
links to pages on this site get `data-page` with the page's id, which the progress styles use.

