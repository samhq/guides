// Keeps old page addresses working. Until December 2026 guide pages had numbered
// addresses, such as /fhir/12-security/. src/legacy-pages.json maps each old page to its
// new one; after the build, this writes a small page at every old address that forwards
// to the new one, keeping any #section, and tells search engines where the page moved.
// (GitHub Pages cannot send server redirects.)
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const MAP = new URL('../src/legacy-pages.json', import.meta.url);
const esc = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

function page(target, site) {
  const abs = new URL(target, site).href;
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>This page has moved</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="${esc(abs)}">
<meta http-equiv="refresh" content="0; url=${esc(target)}">
<script>location.replace(${JSON.stringify(target)} + location.hash)</script>
</head>
<body>
<p>This page has moved to <a href="${esc(target)}">${esc(abs)}</a>.</p>
</body>
</html>
`;
}

export default function legacyRedirects() {
  let site;
  return {
    name: 'legacy-redirects',
    hooks: {
      'astro:config:done': ({ config }) => {
        site = config.site;
      },
      'astro:build:done': ({ dir, logger }) => {
        const map = JSON.parse(readFileSync(MAP, 'utf8'));
        const out = fileURLToPath(dir);
        let n = 0;
        for (const [from, to] of Object.entries(map)) {
          const folder = `${out}${from}`;
          if (existsSync(`${folder}/index.html`)) {
            throw new Error(`legacy-redirects: /${from}/ is a real page again; remove it from legacy-pages.json`);
          }
          mkdirSync(folder, { recursive: true });
          writeFileSync(`${folder}/index.html`, page(`/${to}/`, site));
          n++;
        }
        logger.info(`${n} old page addresses forward to their new ones`);
      },
    },
  };
}
