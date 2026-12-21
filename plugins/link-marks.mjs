// Marks links in guide pages at build time, so no script has to inspect them in the browser.
//
// - Links to other sites get the class `ext-link` (styled with an icon in custom.css) and a
//   visually hidden "(external site)" for screen readers.
// - Links to pages on this site get `data-page="<page id>"`, such as `data-page="fhir/search"`,
//   resolved from relative links. The reading-progress styles use it to tick links to
//   pages the reader has finished.
// - A link whose text ends in a part number, such as "Part 12" or "FHIR Part 12", gets the
//   target page's current number from its sidebar label, so renumbering parts never leaves
//   stale numbers in links.
import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join, relative, sep } from 'node:path';

const SITE = 'https://healthdataguides.com';
const DOCS = fileURLToPath(new URL('../src/content/docs/', import.meta.url));

// Page ids as Starlight names them: "fhir/search", "fhir" for fhir/index.md, "" for the home page.
function pageIds() {
  const ids = new Set();
  const numbers = new Map(); // page id -> part number from its sidebar label, such as "12"

  const walk = (dir) => {
    for (const e of readdirSync(dir, { withFileTypes: true })) {
      const p = join(dir, e.name);
      if (e.isDirectory()) walk(p);
      else if (/\.mdx?$/.test(e.name)) {
        const id = relative(DOCS, p).split(sep).join('/').replace(/\.mdx?$/, '').replace(/(^|\/)index$/, '');
        ids.add(id);
        const frontmatter = readFileSync(p, 'utf8').split(/\n---\s*\n/)[0];
        const label = frontmatter.match(/^sidebar:[\s\S]*?\n\s+label:\s*["']?(\d+[a-z]?)\.\s/m);
        if (label) numbers.set(id, label[1]);
      }
    }
  };
  walk(DOCS);
  return { ids, numbers };
}

function pageUrlFor(fileURL) {
  if (!fileURL) return null;
  const rel = relative(DOCS, fileURLToPath(fileURL)).split(sep).join('/');
  if (rel.startsWith('..')) return null;
  const id = rel.replace(/\.mdx?$/, '').replace(/(^|\/)index$/, '');
  return new URL(id ? `/${id}/` : '/', SITE);
}

function hastPlugin({ ids, numbers }) {
  return {
    name: 'link-marks',
    element: {
      filter: ['a'],
      visit(node, ctx) {
        const href = node.properties?.href;
        if (typeof href !== 'string' || !href || href.startsWith('#')) return;
        if (/^(mailto|tel):/i.test(href)) return;
        const base = pageUrlFor(ctx.fileURL);
        let url;
        try {
          url = new URL(href, base ?? SITE);
        } catch {
          return;
        }
        if (url.origin !== SITE) {
          if (!/^https?:$/.test(url.protocol)) return;
          const cls = node.properties.className;
          const list = Array.isArray(cls) ? cls : cls ? String(cls).split(/\s+/) : [];
          ctx.setProperty(node, 'className', [...list, 'ext-link']);
          ctx.appendChild(node, {
            type: 'element',
            tagName: 'span',
            properties: { className: ['sr-only'] },
            children: [{ type: 'text', value: ' (external site)' }],
          });
          return;
        }
        const id = decodeURIComponent(url.pathname).replace(/^\/|\/$/g, '');
        // A link to a section of the same page is not a link to another page.
        if (base && url.pathname === base.pathname) return;
        if (!id || !ids.has(id)) return;
        ctx.setProperty(node, 'dataPage', id);
        const number = numbers.get(id);
        const only = node.children?.length === 1 ? node.children[0] : null;
        if (number && only?.type === 'text') {
          const m = only.value.match(/^(.*\bPart )(\d+[a-z]?)$/);
          if (m && m[2] !== number) ctx.replaceNode(only, { type: 'text', value: m[1] + number });
        }
      },
    },
  };
}

export default function linkMarks() {
  return {
    name: 'link-marks',
    hooks: {
      'astro:config:setup': async ({ config, updateConfig }) => {
        const { satteri, isSatteriProcessor } = await import('@astrojs/markdown-satteri');
        const existing = config.markdown?.processor;
        if (!existing || !isSatteriProcessor(existing)) {
          throw new Error('link-marks expects the default Sätteri Markdown processor.');
        }
        const options = existing.options ?? {};
        updateConfig({
          markdown: {
            processor: satteri({
              ...options,
              hastPlugins: [...(options.hastPlugins ?? []), hastPlugin(pageIds())],
            }),
          },
        });
      },
    },
  };
}
