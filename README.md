# Health Data Guides

Practical, from-zero guidebooks on health data standards, published at
**https://samhq.github.io/guides/**.

| Guide | What it covers |
| --- | --- |
| [FHIR from zero](https://samhq.github.io/guides/fhir/) | Resources, data types, terminology, the REST API, search, profiles, validation, SMART security, Bulk Data, and building FHIR apps and libraries. Labs in curl, Python and Java/Kotlin. |
| [CQL from zero](https://samhq.github.io/guides/cql/) | Clinical Quality Language from first library to a full quality measure, then ELM, engines, the reference tooling and building your own. |

The guides assume no prior knowledge of the topic, only some programming.

## Tested examples

Every CQL example in the CQL guide lives in [`examples/cql`](examples/cql) and is
compiled with the reference CQL translator and run against sample patients on every
push. If an edit changes a result, CI fails. See [`examples/cql/README.md`](examples/cql/README.md).

## Running the site locally

Requires Node.js 22 or later.

```bash
npm install
npm run dev        # http://localhost:4321/guides/
npm run build      # production build in dist/
```

The site is built with [Astro Starlight](https://starlight.astro.build). Search,
light and dark themes, and navigation are built in. Diagrams are written as
[Mermaid](https://mermaid.js.org) code blocks or inline SVG, so they are plain text
you can edit.

## Repository layout

```
src/content/docs/
  index.mdx          landing page
  fhir/              FHIR guide, one page per part
  cql/               CQL guide, one page per part
examples/
  cql/               tested CQL libraries, sample data, verify script
  fhir/              Python and transaction examples from the FHIR guide
grammars/            CQL syntax highlighting
.github/workflows/   build, verify and deploy to GitHub Pages
```

## Adding a guide

1. Create a folder under `src/content/docs/`, for example `src/content/docs/sql-on-fhir/`,
   with an `index.md` and one Markdown file per part.
2. Add a sidebar group for it in `astro.config.mjs`.
3. Add a card for it on the landing page, `src/content/docs/index.mdx`.

## Contributing

Corrections and improvements are welcome. Every page has an "Edit page" link that
opens the file on GitHub.

## License

- Guide text and diagrams: [CC BY 4.0](LICENSE). You may share and adapt them with attribution.
- Code and examples: [MIT](LICENSE-CODE).
- Third-party files are listed in [NOTICE](NOTICE).

## Social preview images

`public/og/` holds the images shown when a link is shared: `home.png` for the landing page, and one per guide (`fhir.png`, `cql.png`) for every page in that guide. `src/routeData.ts` picks the image by the page's folder. To add a guide, add its entry in `design/social/render.py` and in `GUIDE_IMAGES` in `src/routeData.ts`, then run `python3 design/social/render.py` (needs Python Playwright).
