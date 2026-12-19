// One sidebar per guide. Each guide is a "topic"; its pages are grouped into sections.
// Page labels come from each page's `sidebar.label` frontmatter.
const pages = (guide, names) => names.map((n) => `${guide}/${n}`);

export const guides = [
  {
    label: 'FHIR',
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
    label: 'CQL',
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
  {
    label: 'DHIS2',
    link: '/dhis2/',
    icon: 'random',
    attrs: { 'data-guide': 'dhis2' },
    items: [
      'dhis2',
      { label: 'Foundations', items: pages('dhis2', ['01-what-is-dhis2', '02-talking-to-dhis2', '03-org-units']) },
      { label: 'The aggregate data model', items: pages('dhis2', ['04-data-elements-data-sets-and-periods', '05-category-model', '06-category-model-in-practice', '07-indicators']) },
      { label: 'Moving data', items: pages('dhis2', ['08-aggregate-data-exchange', '09-tracker-basics']) },
      { label: 'Using the data', items: pages('dhis2', ['10-analytics', '11-data-quality']) },
      { label: 'Standards', items: pages('dhis2', ['12-dhis2-and-fhir']) },
      { label: 'Putting it together', items: pages('dhis2', ['13-designing-an-integration', '14-capstone']) },
      { label: 'Reference', items: pages('dhis2', ['cheat-sheet', 'glossary', 'where-to-learn-more', 'sources']) },
    ],
  },
  {
    label: 'SMART Guidelines',
    link: '/smart/',
    icon: 'random',
    attrs: { 'data-guide': 'smart' },
    items: [
      'smart',
      { label: 'Foundations', items: pages('smart', ['01-why-smart-guidelines', '02-the-five-layers', '03-just-enough-fhir-cql-and-fsh']) },
      { label: 'The DAK (L2)', items: pages('smart', ['04-reading-a-dak-context', '05-reading-a-dak-data-and-logic']) },
      { label: 'The IG (L3)', items: pages('smart', ['06-reading-an-l3-ig', '07-decision-support', '08-indicators', '09-data-capture']) },
      { label: 'From IG to software', items: pages('smart', ['10-country-adaptation', '11-the-tooling', '12-implementing-l3-in-software']) },
      { label: 'Putting it together', items: pages('smart', ['13-capstone']) },
      { label: 'Reference', items: pages('smart', ['cheat-sheet', 'glossary', 'where-to-learn-more', 'sources']) },
    ],
  },
  {
    label: 'Terminologies',
    link: '/terminology/',
    icon: 'random',
    attrs: { 'data-guide': 'terminology' },
    items: [
      'terminology',
      { label: 'Foundations', items: pages('terminology', ['01-why-terminology-matters', '02-core-ideas']) },
      { label: 'Code systems', items: pages('terminology', ['03-snomed-ct-the-model', '04-snomed-ct-in-practice', '05-loinc', '06-icd-10-and-icd-11', '07-other-code-systems']) },
      { label: 'Value sets and maps', items: pages('terminology', ['08-value-set-design', '09-mapping']) },
      { label: 'Terminology servers', items: pages('terminology', ['10-terminology-server-operations', '11-running-a-terminology-server']) },
      { label: 'Putting it together', items: pages('terminology', ['12-terminology-in-practice', '13-capstone']) },
      { label: 'Reference', items: pages('terminology', ['cheat-sheet', 'glossary', 'where-to-learn-more', 'sources']) },
    ],
  },
];
