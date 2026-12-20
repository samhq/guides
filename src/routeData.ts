import { defineRouteMiddleware } from '@astrojs/starlight/route-data';

// Pick a social preview image by guide: pages under fhir/, cql/, dhis2/, smart/, terminology/ and analytics/ get their
// guide's image, everything else gets the general one (public/og/*.png).
const GUIDE_IMAGES: Record<string, string> = { fhir: 'fhir', cql: 'cql', dhis2: 'dhis2', smart: 'smart', terminology: 'terminology', analytics: 'analytics' };

export const onRequest = defineRouteMiddleware((context) => {
  const route = context.locals.starlightRoute;
  const guide = route.id.split('/')[0];
  const name = GUIDE_IMAGES[guide] ?? 'home';
  const image = new URL(`${import.meta.env.BASE_URL.replace(/\/$/, '')}/og/${name}.png`, context.site).href;
  const alt = name === 'home' ? 'Health Data Guides' : `${route.entry.data.title} · Health Data Guides`;
  route.head.push(
    { tag: 'meta', attrs: { property: 'og:image', content: image } },
    { tag: 'meta', attrs: { property: 'og:image:width', content: '1200' } },
    { tag: 'meta', attrs: { property: 'og:image:height', content: '630' } },
    { tag: 'meta', attrs: { property: 'og:image:alt', content: alt } },
    { tag: 'meta', attrs: { name: 'twitter:image', content: image } },
  );
});
