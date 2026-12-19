// Astro integration: draws ```mermaid code blocks into SVG at build time, so readers'
// browsers never download or run Mermaid.
//
// Each diagram is rendered twice, with a light and a dark theme, and both SVGs are inlined.
// CSS in src/styles/custom.css shows the one that matches the site theme (Starlight sets
// data-theme on <html>). Rendering runs Mermaid in headless Chromium via Playwright
// (mermaid-isomorphic). Set CHROME to a Chrome/Chromium executable to use that instead of
// Playwright's own browser.
//
// Astro 7 uses the Sätteri Markdown processor, so this hooks in as a Sätteri mdast plugin.

import { createMermaidRenderer } from 'mermaid-isomorphic';

const fontFamily = '"Inter Variable", ui-sans-serif, system-ui, sans-serif';
const fontCss = new URL('../node_modules/@fontsource-variable/inter/wght.css', import.meta.url);
const baseConfig = {
  fontFamily,
  flowchart: { wrappingWidth: 280 },
  themeVariables: { fontFamily },
};

let renderer;
function getRenderer() {
  renderer ??= createMermaidRenderer({
    launchOptions: process.env.CHROME
      ? { executablePath: process.env.CHROME, args: ['--no-sandbox'] }
      : undefined,
  });
  return renderer;
}

// Per-theme tweaks. In the dark theme, edge labels get a grey box by default; match the
// page background instead so labels read as text on the line.
const themeVariables = {
  neutral: {},
  dark: { edgeLabelBackground: '#17181c' },
};

async function renderOne(source, theme, prefix, where) {
  const [result] = await getRenderer()([source], {
    css: fontCss,
    prefix,
    mermaidConfig: {
      ...baseConfig,
      theme,
      themeVariables: { ...baseConfig.themeVariables, ...themeVariables[theme] },
    },
  });
  if (result.status === 'rejected') {
    throw new Error(`Mermaid diagram in ${where} failed to render: ${result.reason?.message ?? result.reason}`);
  }
  return scopeIds(result.value.svg, prefix);
}

// Some diagram types (e.g. sequence diagrams) add fixed ids such as "actor0". With a light
// and a dark copy on the same page those would repeat, so prefix any id Mermaid didn't
// prefix itself, and update references to it.
function scopeIds(svg, prefix) {
  const ids = new Set();
  for (const m of svg.matchAll(/\sid="([^"]+)"/g)) {
    if (!m[1].startsWith(prefix)) ids.add(m[1]);
  }
  for (const id of ids) {
    const esc = id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const scoped = `${prefix}-${id}`;
    svg = svg
      .replace(new RegExp(`(\\sid=")${esc}(")`, 'g'), `$1${scoped}$2`)
      .replace(new RegExp(`url\\(#${esc}\\)`, 'g'), `url(#${scoped})`)
      .replace(new RegExp(`((?:xlink:)?href="#)${esc}(")`, 'g'), `$1${scoped}$2`);
  }
  return svg;
}

// Count diagrams per page so every inlined SVG gets a unique id (their styles are scoped by id).
const counters = new Map();

function mdastPlugin() {
  return {
    name: 'mermaid-prerender',
    async code(node, context) {
      if (node.lang !== 'mermaid') return;
      const path = context?.fileURL?.pathname ?? 'unknown';
      const page = path.split('/').pop().replace(/\.\w+$/, '').replace(/[^a-z0-9-]/gi, '') || 'page';
      const n = (counters.get(path) ?? 0) + 1;
      counters.set(path, n);
      const [light, dark] = await Promise.all([
        renderOne(node.value, 'neutral', `mmd-${page}-${n}-l`, path),
        renderOne(node.value, 'dark', `mmd-${page}-${n}-d`, path),
      ]);
      // The dark copy is hidden from screen readers so each diagram is announced once.
      return {
        type: 'html',
        value:
          `<figure class="mermaid-figure">` +
          `<div class="mermaid-light">${light}</div>` +
          `<div class="mermaid-dark" aria-hidden="true">${dark}</div>` +
          `</figure>`,
      };
    },
  };
}

export default function mermaidPrerender() {
  return {
    name: 'mermaid-prerender',
    hooks: {
      'astro:config:setup': async ({ config, updateConfig }) => {
        const { satteri, isSatteriProcessor } = await import('@astrojs/markdown-satteri');
        const existing = config.markdown?.processor;
        if (!existing || !isSatteriProcessor(existing)) {
          throw new Error('mermaid-prerender expects the default Sätteri Markdown processor.');
        }
        const options = existing.options ?? {};
        updateConfig({
          markdown: {
            processor: satteri({
              ...options,
              mdastPlugins: [...(options.mdastPlugins ?? []), mdastPlugin()],
            }),
          },
        });
      },
      'astro:build:done': () => counters.clear(),
    },
  };
}
