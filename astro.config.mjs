// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import mermaidPrerender from './plugins/mermaid-prerender.mjs';
import linkMarks from './plugins/link-marks.mjs';
import legacyRedirects from './plugins/legacy-redirects.mjs';
import starlightSidebarTopics from 'starlight-sidebar-topics';
import { guides } from './sidebar.config.mjs';
import sitemap from '@astrojs/sitemap';
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';

// Last commit date of each page, for <lastmod> in the sitemap: one `git log` pass over the
// content folder, newest first, so the first date seen for a file is its latest change.
// Without git history (a shallow copy), pages simply have no <lastmod>.
const SITE = 'https://healthdataguides.com';
const lastmod = new Map();
try {
  const log = execFileSync('git', ['log', '--format=@%cI', '--name-only', '--', 'src/content/docs'], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  let date = '';
  for (const line of log.split('\n')) {
    if (line.startsWith('@')) date = line.slice(1);
    else if (line) {
      const path = line.replace(/^src\/content\/docs\//, '').replace(/\.mdx?$/, '').replace(/(^|\/)index$/, '');
      const url = `${SITE}/${path}${path ? '/' : ''}`;
      if (!lastmod.has(url)) lastmod.set(url, date);
    }
  }
} catch {}

// Reading progress: inlined in every page's head so its marks appear before the page is drawn.
const progressHead = readFileSync(new URL('./src/scripts/progress-head.js', import.meta.url), 'utf8');
const cqlGrammar = JSON.parse(readFileSync(new URL('./grammars/cql.tmLanguage.json', import.meta.url), 'utf8'));

export default defineConfig({
  site: SITE,
  trailingSlash: 'always',
  integrations: [
    // Set up here rather than by Starlight, to leave out the reader's own progress page and to
    // add each page's last commit date.
    sitemap({
      filter: (page) => page !== `${SITE}/progress/`,
      serialize: (item) => (lastmod.has(item.url) ? { ...item, lastmod: lastmod.get(item.url) } : item),
    }),
    // Diagrams are drawn to SVG at build time; no Mermaid runs in readers' browsers.
    mermaidPrerender(),
    // Links are marked as external or internal at build time; see plugins/link-marks.mjs.
    linkMarks(),
    // Old numbered page addresses forward to the new ones; see plugins/legacy-redirects.mjs.
    legacyRedirects(),
    starlight({
      title: 'Health Data Guides',
      logo: { src: './src/assets/logo.svg' },
      favicon: '/favicon.svg',
      head: [
        { tag: 'link', attrs: { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' } },
        { tag: 'script', content: progressHead },
        // Cloudflare Web Analytics: cookieless page-view counts. The token is public by design.
        {
          tag: 'script',
          attrs: {
            type: 'module',
            src: 'https://static.cloudflareinsights.com/beacon.min.js',
            'data-cf-beacon': '{"token": "69ed496aea7843bd89ae096aab362a31"}',
          },
        },
      ],
      routeMiddleware: './src/routeData.ts',
      description: 'Practical guidebooks on health data standards and systems, written for people new to the topic.',
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/samhq/guides' }],
      editLink: { baseUrl: 'https://github.com/samhq/guides/edit/main/' },
      lastUpdated: true,
      customCss: [
        '@fontsource-variable/inter/wght.css',
        '@fontsource-variable/inter/wght-italic.css',
        '@fontsource-variable/plus-jakarta-sans/wght.css',
        '@fontsource-variable/jetbrains-mono/wght.css',
        './src/styles/custom.css',
      ],
      expressiveCode: {
        shiki: { langs: [{ ...cqlGrammar, name: 'cql', aliases: ['CQL'] }] },
      },
      plugins: [starlightSidebarTopics(guides, { exclude: ['/', '/privacy', '/progress', '/run-the-examples', '/field', '/fhir-primer', '/words'] })],
      components: {
        Sidebar: './src/components/Sidebar.astro',
        PageTitle: './src/components/PageTitle.astro',
        Footer: './src/components/Footer.astro',
      },
    }),
  ],
});
