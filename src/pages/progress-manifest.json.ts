// The list of pages in each guide, for reading progress: which pages count towards a
// guide's percentage (the numbered parts and capstones) and which are reference pages.
// Built once; the browser fetches it only when a page shows percentages.
import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { guides } from '../../sidebar.config.mjs';

export const GET: APIRoute = async () => {
  const docs = await getCollection('docs');
  const title = new Map(docs.map((d) => [d.id, d.data.sidebar?.label ?? d.data.title]));
  const out = guides.map((g) => {
    const key = g.link.replace(/\//g, '');
    const counted: { id: string; title: string }[] = [];
    const reference: { id: string; title: string }[] = [];
    for (const item of g.items) {
      if (typeof item === 'string') continue; // the guide's own start page
      const list = item.label === 'Reference' ? reference : counted;
      for (const id of item.items) list.push({ id, title: title.get(id) ?? id });
    }
    return { key, label: g.label, start: { id: key, title: title.get(key) ?? g.label }, counted, reference };
  });
  return new Response(JSON.stringify({ v: 1, guides: out }), {
    headers: { 'Content-Type': 'application/json' },
  });
};
