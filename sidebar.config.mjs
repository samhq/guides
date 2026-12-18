// One sidebar per guide. Each guide is a "topic"; its pages are grouped into sections.
// Page labels come from each page's `sidebar.label` frontmatter.
const pages = (guide, names) => names.map((n) => `${guide}/${n}`);

export const guides = [
  {
    label: 'FHIR from zero',
    link: '/fhir/',
    icon: 'open-book',
    attrs: { 'data-guide': 'fhir' },
    items: [
      'fhir',
      { label: 'Foundations', items: pages('fhir', ['01-why-fhir-exists', '02-the-big-picture', '03-anatomy-of-a-resource', '04-data-types', '05-references', '06-terminology']) },
      { label: 'Talking to a server', items: pages('fhir', ['07-the-rest-api', '08-search', '09-bundles-and-transactions']) },
      { label: 'Rules and checking', items: pages('fhir', ['10-profiles-and-igs', '11-validation-and-fhirpath']) },
      { label: 'Security and scale', items: pages('fhir', ['12-security', '13-beyond-basic-rest']) },
      { label: 'Hands-on', items: pages('fhir', ['14-labs-curl', '14b-labs-python', '14c-labs-java-kotlin', '15-your-own-server']) },
      { label: 'Building for real', items: pages('fhir', ['16-building-apps-and-libraries', '17-versions-in-practice']) },
      { label: 'Reference', items: pages('fhir', ['cheat-sheet', 'glossary', 'where-to-learn-more', 'sources']) },
    ],
  },
  {
    label: 'CQL from zero',
    link: '/cql/',
    icon: 'seti:code-search',
    attrs: { 'data-guide': 'cql' },
    items: [
      'cql',
      { label: 'Getting started', items: pages('cql', ['01-what-is-cql', '02-just-enough-fhir', '03-first-library', '04-anatomy-of-a-library']) },
      { label: 'The language', items: pages('cql', ['05-types-and-null', '06-retrieves-and-contexts', '07-queries', '08-dates-times-and-intervals', '09-lists-and-aggregates', '10-terminology-in-cql']) },
      { label: 'CQL with FHIR', items: pages('cql', ['11-working-with-fhir-data', '12-functions-libraries-and-reuse', '13-writing-good-cql', '14-cql-in-the-fhir-ecosystem']) },
      { label: 'Putting it together', items: pages('cql', ['15-worked-example']) },
      { label: 'Under the hood', items: pages('cql', ['16-under-the-hood', '17-existing-tooling', '18-building-your-own']) },
      { label: "What's next", items: pages('cql', ['19-cql-2-0']) },
      { label: 'Reference', items: pages('cql', ['cheat-sheet', 'glossary', 'where-to-learn-more', 'sources']) },
    ],
  },
];
