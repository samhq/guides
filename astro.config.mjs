// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import mermaid from 'astro-mermaid';
import { readFileSync } from 'node:fs';

const cqlGrammar = JSON.parse(readFileSync(new URL('./grammars/cql.tmLanguage.json', import.meta.url), 'utf8'));

export default defineConfig({
  site: 'https://samhq.github.io',
  base: '/guides',
  trailingSlash: 'always',
  integrations: [
    // Must come before Starlight so ```mermaid blocks are rendered as diagrams, not code.
    mermaid({
      theme: 'neutral',
      autoTheme: true,
      enableLog: false,
      mermaidConfig: { flowchart: { wrappingWidth: 280 }, fontFamily: 'ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif' },
    }),
    starlight({
      title: 'Health Data Guides',
      logo: { src: './src/assets/logo.svg' },
      favicon: '/favicon.svg',
      head: [{ tag: 'link', attrs: { rel: 'apple-touch-icon', href: '/guides/apple-touch-icon.png' } }],
      routeMiddleware: './src/routeData.ts',
      description: 'Practical, from-zero guidebooks on health data standards: FHIR, CQL and more.',
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/samhq/guides' }],
      editLink: { baseUrl: 'https://github.com/samhq/guides/edit/main/' },
      lastUpdated: true,
      customCss: ['./src/styles/custom.css'],
      expressiveCode: {
        shiki: { langs: [{ ...cqlGrammar, name: 'cql', aliases: ['CQL'] }] },
      },
      sidebar: [
        { label: 'FHIR from zero', items: [{ autogenerate: { directory: 'fhir' } }] },
        { label: 'CQL from zero', items: [{ autogenerate: { directory: 'cql' } }] },
      ],
    }),
  ],
});
