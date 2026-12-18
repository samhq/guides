// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import mermaid from 'astro-mermaid';
import starlightSidebarTopics from 'starlight-sidebar-topics';
import { guides } from './sidebar.config.mjs';
import { readFileSync } from 'node:fs';

const cqlGrammar = JSON.parse(readFileSync(new URL('./grammars/cql.tmLanguage.json', import.meta.url), 'utf8'));

export default defineConfig({
  site: 'https://healthdataguides.com',
  trailingSlash: 'always',
  integrations: [
    // Must come before Starlight so ```mermaid blocks are rendered as diagrams, not code.
    mermaid({
      theme: 'neutral',
      autoTheme: true,
      enableLog: false,
      mermaidConfig: { flowchart: { wrappingWidth: 280 }, fontFamily: '"Inter Variable", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif' },
    }),
    starlight({
      title: 'Health Data Guides',
      logo: { src: './src/assets/logo.svg' },
      favicon: '/favicon.svg',
      head: [
        { tag: 'link', attrs: { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' } },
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
      description: 'Practical, from-zero guidebooks on health data standards: FHIR, CQL and more.',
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
      plugins: [starlightSidebarTopics(guides, { exclude: ['/'] })],
      components: {
        Sidebar: './src/components/Sidebar.astro',
        PageTitle: './src/components/PageTitle.astro',
      },
    }),
  ],
});
