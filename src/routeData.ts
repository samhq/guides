import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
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

export const onRequest = defineRouteMiddleware((context) => {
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
});
