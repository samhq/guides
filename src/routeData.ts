import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { getCollection } from 'astro:content';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

// A short hash of each image goes into its URL (?v=…), so link previews that cache images
// by URL (WhatsApp, LinkedIn, Slack) fetch the new picture when we change one.
const versions = new Map<string, string>();
function version(name: string): string {
  if (!versions.has(name)) {
    try {
      const bytes = readFileSync(join(process.cwd(), 'public', 'og', `${name}.png`));
      versions.set(name, createHash('sha256').update(bytes).digest('hex').slice(0, 8));
    } catch {
      versions.set(name, '');
    }
  }
  return versions.get(name)!;
}

// Pick a social preview image by guide: pages under fhir/, cql/, dhis2/, smart/, terminology/, analytics/, cds-hooks/, dicom/ and hie/ get their
// guide's image, everything else gets the general one (public/og/*.png).
const GUIDE_IMAGES: Record<string, string> = { fhir: 'fhir', cql: 'cql', dhis2: 'dhis2', smart: 'smart', terminology: 'terminology', analytics: 'analytics', 'cds-hooks': 'cds-hooks', dicom: 'dicom', hie: 'hie' };

// Each guide's name: the short one (as in the sidebar) and the full one (as on the home page).
const GUIDE_NAMES: Record<string, { short: string; full: string }> = {
  fhir: { short: 'FHIR', full: 'FHIR' },
  cql: { short: 'CQL', full: 'CQL' },
  dhis2: { short: 'DHIS2', full: 'DHIS2' },
  smart: { short: 'SMART Guidelines', full: 'WHO SMART Guidelines' },
  terminology: { short: 'Terminologies', full: 'Clinical terminologies' },
  analytics: { short: 'Analytics and privacy', full: 'Analytics and privacy' },
  'cds-hooks': { short: 'CDS Hooks', full: 'CDS Hooks' },
  dicom: { short: 'DICOM', full: 'DICOM' },
  hie: { short: 'HIE', full: 'Health information exchange (HIE)' },
};
const SITE_NAME = 'Health Data Guides';
const HOME_TITLE = 'Health Data Guides: FHIR, CQL, DHIS2, DICOM and more';

// Titles used by more than one page (each guide's glossary, sources and so on). Search results
// would show these pages identically, so their <title> also names the guide.
let shared: Promise<Set<string>> | undefined;
function sharedTitles(): Promise<Set<string>> {
  shared ??= getCollection('docs').then((entries) => {
    const count = new Map<string, number>();
    for (const e of entries) count.set(e.data.title, (count.get(e.data.title) ?? 0) + 1);
    return new Set([...count].filter(([, n]) => n > 1).map(([t]) => t));
  });
  return shared;
}

// The page's title for search results and link previews; the heading on the page is unchanged.
function seoTitle(id: string, title: string, shared: Set<string>): string {
  if (id === '') return HOME_TITLE;
  const g = GUIDE_NAMES[id.split('/')[0]];
  if (g && id === id.split('/')[0]) return `${g.full}: ${title.charAt(0).toLowerCase()}${title.slice(1)}`;
  if (g && shared.has(title)) return `${title} · ${g.short}`;
  return title;
}

// schema.org data for search engines, as JSON-LD. `<` is escaped so the text cannot end the script.
function jsonLd(data: unknown) {
  return { tag: 'script' as const, attrs: { type: 'application/ld+json' }, content: JSON.stringify(data).replace(/</g, '\\u003c') };
}

export const onRequest = defineRouteMiddleware(async (context) => {
  const route = context.locals.starlightRoute;
  const guide = route.id.split('/')[0];
  const name = GUIDE_IMAGES[guide] ?? 'home';
  const v = version(name);
  const image = new URL(`${import.meta.env.BASE_URL.replace(/\/$/, '')}/og/${name}.png${v ? `?v=${v}` : ''}`, context.site).href;
  const alt = name === 'home' ? 'Health Data Guides' : `${route.entry.data.title} · Health Data Guides`;
  route.head.push(
    { tag: 'meta', attrs: { property: 'og:image', content: image } },
    { tag: 'meta', attrs: { property: 'og:image:width', content: '1200' } },
    { tag: 'meta', attrs: { property: 'og:image:height', content: '630' } },
    { tag: 'meta', attrs: { property: 'og:image:alt', content: alt } },
    { tag: 'meta', attrs: { name: 'twitter:image', content: image } },
  );

  if (route.id === '404') return;
  const title = route.entry.data.title;
  const better = seoTitle(route.id, title, await sharedTitles());
  if (better !== title) {
    for (const h of route.head) {
      if (h.tag === 'title') h.content = route.id === '' ? better : `${better} | ${SITE_NAME}`;
      if (h.tag === 'meta' && h.attrs?.property === 'og:title') h.attrs.content = better;
    }
  }

  const site = new URL('/', context.site).href;
  const url = new URL(context.url.pathname, context.site).href;
  const website = { '@type': 'WebSite', name: SITE_NAME, url: site };
  if (route.id === '') {
    route.head.push(jsonLd({ '@context': 'https://schema.org', ...website, description: route.entry.data.description, inLanguage: 'en' }));
    return;
  }
  const crumbs = [{ name: SITE_NAME, item: site }];
  const g = GUIDE_NAMES[guide];
  if (g && route.id !== guide) crumbs.push({ name: g.full, item: new URL(`/${guide}/`, context.site).href });
  crumbs.push({ name: route.id === guide && g ? g.full : title, item: url });
  route.head.push(
    jsonLd({
      '@context': 'https://schema.org',
      '@graph': [
        {
          '@type': 'TechArticle',
          headline: better,
          description: route.entry.data.description,
          url,
          inLanguage: 'en',
          ...(route.lastUpdated ? { dateModified: route.lastUpdated.toISOString() } : {}),
          isPartOf: website,
        },
        { '@type': 'BreadcrumbList', itemListElement: crumbs.map((c, i) => ({ '@type': 'ListItem', position: i + 1, ...c })) },
      ],
    }),
  );
});
