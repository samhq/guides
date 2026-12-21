// Reading progress, kept only in this browser's local storage under "hdg-progress".
// Nothing here is sent anywhere. progress-head.js draws the sidebar and link marks before
// the page appears; this module records visits, runs the "Mark as done" button and the
// "Next" shortcut, and fills in percentages, the homepage and the "Your progress" page.

import legacyPages from '../legacy-pages.json';

const KEY = 'hdg-progress';
// Page ids changed in December 2026 (fhir/12-security became fhir/security). Progress saved
// before then is carried over once, using the same map as the old-address redirects.
const LEGACY = legacyPages as Record<string, string>;

interface PageRec {
  o?: string; // first opened
  d?: string; // marked done
  u?: string; // the page's "Last updated" date when it was marked done
}
interface LastPage {
  id: string;
  title: string;
  guide: string;
  at: string;
}
interface Store {
  v: 1 | 2;
  pages: Record<string, PageRec>;
  last?: LastPage;
}
interface ManifestPage {
  id: string;
  title: string;
}
interface ManifestGuide {
  key: string;
  label: string;
  start: ManifestPage;
  counted: ManifestPage[];
  reference: ManifestPage[];
}
interface Manifest {
  v: 1;
  guides: ManifestGuide[];
}

declare global {
  interface Window {
    hdgProgressCss?: (s: Store) => string;
  }
}

const now = () => new Date().toISOString();
const href = (id: string) => (id ? `/${id}/` : '/');
const fmtDate = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });

// Renames old page ids in a store (saved progress or a backup file) to the current ones.
function migrate(s: Store): Store {
  if (s.v === 2) return s;
  const pages: Record<string, PageRec> = {};
  for (const [id, rec] of Object.entries(s.pages)) {
    const to = LEGACY[id] ?? id;
    const mine = pages[to];
    pages[to] = mine ? { ...rec, ...mine, d: mine.d ?? rec.d } : rec;
  }
  const last = s.last ? { ...s.last, id: LEGACY[s.last.id] ?? s.last.id } : undefined;
  return { v: 2, pages, last };
}

function load(): Store {
  try {
    const s = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (s && typeof s === 'object' && s.pages && typeof s.pages === 'object') return s as Store;
  } catch {
    /* unreadable storage: start empty */
  }
  return { v: 2, pages: {} };
}

function save(s: Store) {
  try {
    localStorage.setItem(KEY, JSON.stringify(s));
  } catch {
    /* storage full or blocked: progress just isn't kept */
  }
  applyCss(s);
  document.dispatchEvent(new CustomEvent('hdg:progress'));
}

function applyCss(s: Store) {
  if (!window.hdgProgressCss) return;
  let el = document.getElementById('hdg-progress-css');
  if (!el) {
    el = document.createElement('style');
    el.id = 'hdg-progress-css';
    document.head.appendChild(el);
  }
  el.textContent = window.hdgProgressCss(s);
}

function setDone(id: string, done: boolean, updated?: string) {
  const s = load();
  const rec = (s.pages[id] ??= {});
  if (done) {
    rec.o ??= now();
    rec.d = now();
    if (updated) rec.u = updated;
    else delete rec.u;
  } else {
    delete rec.d;
    delete rec.u;
    rec.o ??= now();
  }
  save(s);
}

let manifestPromise: Promise<Manifest | null> | null = null;
function manifest() {
  return (manifestPromise ??= fetch('/progress-manifest.json')
    .then((r) => (r.ok ? (r.json() as Promise<Manifest>) : null))
    .catch(() => null));
}

function stats(g: ManifestGuide, s: Store) {
  const total = g.counted.length;
  const done = g.counted.filter((p) => s.pages[p.id]?.d).length;
  const next = g.counted.find((p) => !s.pages[p.id]?.d);
  return { total, done, pct: total ? Math.round((done * 100) / total) : 0, next };
}

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, props: Partial<HTMLElementTagNameMap[K]> = {}, ...kids: (Node | string)[]) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...kids);
  return node;
};

/* ---------- Guide pages ---------- */

function toast(message: string, undo?: () => void) {
  document.querySelector('.hdg-toast')?.remove();
  const t = el('div', { className: 'hdg-toast', role: 'status' }, el('span', {}, message));
  if (undo) {
    const b = el('button', { type: 'button', className: 'hdg-toast__undo' }, 'Undo');
    b.addEventListener('click', () => {
      undo();
      t.remove();
    });
    t.append(b);
  }
  document.body.append(t);
  setTimeout(() => t.remove(), 8000);
}

function initGuidePage(page: HTMLElement) {
  const { id = '', title = '', guide = '', updated } = page.dataset;
  const s = load();
  const rec = (s.pages[id] ??= {});
  rec.o ??= now();
  s.last = { id, title, guide, at: now() };
  save(s);

  const btn = document.getElementById('hdg-done') as HTMLButtonElement | null;
  const label = btn?.querySelector('.hdg-done__label');
  const notice = document.getElementById('hdg-updated');

  const render = () => {
    const r = load().pages[id];
    const done = Boolean(r?.d);
    if (btn && label) {
      btn.setAttribute('aria-pressed', String(done));
      label.textContent = done ? `Done on ${fmtDate(r!.d!)}` : 'Mark as done';
    }
    if (notice) {
      const changed = done && r?.u && updated && new Date(updated) > new Date(r.u);
      notice.hidden = !changed;
      const when = notice.querySelector('.hdg-updated__date');
      if (changed && when) when.textContent = fmtDate(updated!);
    }
  };
  render();
  document.addEventListener('hdg:progress', render);

  btn?.addEventListener('click', () => setDone(id, btn.getAttribute('aria-pressed') !== 'true', updated));
  notice?.querySelector('button')?.addEventListener('click', () => setDone(id, true, updated));

  // Going on with "Next" counts as finishing this page; the next page offers an undo.
  document.querySelector<HTMLAnchorElement>('.pagination-links a[rel="next"]')?.addEventListener('click', () => {
    if (load().pages[id]?.d) return;
    setDone(id, true, updated);
    try {
      sessionStorage.setItem('hdg-toast', JSON.stringify({ id, title }));
    } catch {
      /* no toast then */
    }
  });

  try {
    const pending = JSON.parse(sessionStorage.getItem('hdg-toast') || 'null');
    sessionStorage.removeItem('hdg-toast');
    if (pending?.id) toast(`“${pending.title}” marked as done.`, () => setDone(pending.id, false));
  } catch {
    /* ignore */
  }
}

/* ---------- Guide switcher ---------- */

async function initSwitcher(items: HTMLAnchorElement[]) {
  const m = await manifest();
  if (!m) return;
  const render = () => {
    const s = load();
    for (const a of items) {
      const g = m.guides.find((x) => x.key === a.dataset.guide);
      if (!g) continue;
      const { pct, done } = stats(g, s);
      const icon = a.querySelector<HTMLElement>('.starlight-sidebar-topics-dropdown-icon');
      let ring = a.querySelector<HTMLElement>('.hdg-ring');
      let sr = a.querySelector<HTMLElement>('.hdg-ring-text');
      if (!done || !icon) {
        ring?.remove();
        sr?.remove();
        a.removeAttribute('title');
        continue;
      }
      if (!ring) icon.append((ring = el('span', { className: 'hdg-ring' })));
      ring.setAttribute('aria-hidden', 'true');
      ring.style.setProperty('--hdg-p', String(pct));
      if (!sr) a.append((sr = el('span', { className: 'sr-only hdg-ring-text' })));
      sr.textContent = pct === 100 ? ', finished' : `, ${pct}% done`;
      a.title = pct === 100 ? `${g.label}: finished` : `${g.label}: ${done} of ${g.counted.length} parts done (${pct}%)`;
    }
  };
  render();
  document.addEventListener('hdg:progress', render);
}

/* ---------- Homepage ---------- */

async function initHome() {
  const s = load();
  const cont = document.getElementById('hdg-continue');
  if (cont && s.last) {
    const link = cont.querySelector<HTMLAnchorElement>('.hdg-continue__page');
    if (link) {
      link.href = href(s.last.id);
      link.textContent = `${s.last.guide} › ${s.last.title}`;
    }
    cont.hidden = false;
  }
  if (!Object.values(s.pages).some((p) => p.d)) return;
  const m = await manifest();
  if (!m) return;
  document.querySelectorAll<HTMLAnchorElement>('.guide-card[data-guide]').forEach((card) => {
    const g = m.guides.find((x) => x.key === card.dataset.guide);
    const box = card.querySelector<HTMLElement>('.guide-card__progress');
    if (!g || !box) return;
    const st = stats(g, s);
    if (!st.done) return;
    box.hidden = false;
    box.querySelector<HTMLElement>('.guide-card__bar span')!.style.width = `${st.pct}%`;
    box.querySelector('.guide-card__count')!.textContent =
      st.pct === 100 ? `All ${st.total} parts done` : `${st.done} of ${st.total} parts done`;
    if (st.next) {
      card.href = href(st.next.id);
      const cta = card.querySelector('.guide-card__cta-text');
      if (cta) cta.textContent = 'Continue reading';
    }
  });
  document.querySelectorAll<HTMLElement>('.path__step[data-guide]').forEach((step) => {
    const g = m.guides.find((x) => x.key === step.dataset.guide);
    if (!g) return;
    const st = stats(g, s);
    // A ring round the step number shows how much is done, without widening the pill.
    step.classList.toggle('is-done', st.pct === 100);
    step.classList.toggle('is-started', st.done > 0 && st.pct < 100);
    step.style.setProperty('--hdg-p', String(st.pct));
    const a = step.querySelector('a');
    if (st.done) {
      a?.setAttribute('title', st.pct === 100 ? 'Finished' : `${st.done} of ${st.total} parts done`);
      a?.setAttribute('aria-label', `${g.label}, ${st.pct === 100 ? 'finished' : `${st.pct}% done`}`);
    }
  });
}

/* ---------- Moving progress between devices ---------- */

// Short page codes keep the link and QR code small: "fhir~_,k3p,0zq". Each code is three
// characters of a hash of the page's name, so it doesn't change when pages move around.
const shortOf = (id: string) => {
  const name = id.split('/')[1] ?? '';
  if (!name) return '_';
  let h = 0x811c9dc5;
  for (let i = 0; i < name.length; i++) h = Math.imul(h ^ name.charCodeAt(i), 0x01000193) >>> 0;
  return h.toString(36).padStart(3, '0').slice(-3);
};

function allPages(m: Manifest) {
  return m.guides.flatMap((g) => [g.start, ...g.counted, ...g.reference].map((p) => ({ ...p, guide: g })));
}

function encodeTransfer(m: Manifest, s: Store) {
  const parts = ['2'];
  for (const g of m.guides) {
    const done = [g.start, ...g.counted, ...g.reference].filter((p) => s.pages[p.id]?.d).map((p) => shortOf(p.id));
    if (done.length) parts.push(`${g.key}~${done.join(',')}`);
  }
  if (s.last) parts.push(`last~${s.last.id}`);
  return parts.join('.');
}

function decodeTransfer(m: Manifest, code: string) {
  const parts = code.split('.');
  if (parts.shift() !== '2') return null;
  const byShort = new Map(allPages(m).map((p) => [`${p.guide.key}~${shortOf(p.id)}`, p]));
  const ids = new Map(allPages(m).map((p) => [p.id, p]));
  const done: string[] = [];
  let last: LastPage | undefined;
  for (const part of parts) {
    const [key, list = ''] = part.split('~');
    if (key === 'last') {
      const p = ids.get(list);
      if (p) last = { id: p.id, title: p.title, guide: p.guide.label, at: now() };
      continue;
    }
    for (const short of list.split(',')) {
      const p = byShort.get(`${key}~${short}`);
      if (p) done.push(p.id);
    }
  }
  return { done, last };
}

function mergeStore(s: Store, other: Store) {
  let added = 0;
  for (const [id, theirs] of Object.entries(other.pages ?? {})) {
    if (!theirs || typeof theirs !== 'object') continue;
    const mine = (s.pages[id] ??= {});
    if (theirs.d && !mine.d) {
      mine.d = theirs.d;
      if (theirs.u) mine.u = theirs.u;
      added++;
    }
    if (theirs.o && (!mine.o || theirs.o < mine.o)) mine.o = theirs.o;
  }
  if (other.last?.id && (!s.last || other.last.at > s.last.at)) s.last = other.last;
  return added;
}

/* ---------- The "Your progress" page ---------- */

async function initProgressPage(root: HTMLElement) {
  const m = await manifest();
  const list = root.querySelector<HTMLElement>('.hdg-guides')!;
  if (!m) {
    list.textContent = 'Your progress could not be loaded. Try reloading the page.';
    return;
  }

  const statusOf = (s: Store, id: string) => (s.pages[id]?.d ? 'done' : s.pages[id]?.o ? 'opened' : 'unread');

  const render = () => {
    const s = load();
    const summary = root.querySelector<HTMLElement>('.hdg-summary');
    if (summary) {
      const total = m.guides.reduce((n, g) => n + g.counted.length, 0);
      const done = m.guides.reduce((n, g) => n + stats(g, s).done, 0);
      summary.textContent = done
        ? `You have finished ${done} of ${total} parts across ${m.guides.length} guides.`
        : 'You have not marked any parts as done on this device yet.';
    }
    const open = new Set([...list.querySelectorAll('details[open]')].map((d) => (d as HTMLElement).dataset.guide));
    list.replaceChildren(
      ...m.guides.map((g) => {
        const st = stats(g, s);
        const item = (p: ManifestPage) => {
          const status = statusOf(s, p.id);
          const box = el('input', { type: 'checkbox', checked: status === 'done' });
          box.setAttribute('aria-label', `Mark “${p.title}” as done`);
          box.addEventListener('change', () => setDone(p.id, box.checked));
          return el('li', { className: `hdg-item hdg-item--${status}` }, box, el('a', { href: href(p.id) }, p.title),
            status === 'opened' ? el('span', { className: 'hdg-item__note' }, 'opened') : '');
        };
        const details = el(
          'details',
          { open: open.has(g.key) },
          el('summary', {}, 'Show all parts'),
          el('ul', { className: 'hdg-items' }, ...g.counted.map(item)),
          el('p', { className: 'hdg-items__heading' }, 'Reference pages (not counted)'),
          el('ul', { className: 'hdg-items' }, ...g.reference.map(item)),
        );
        details.dataset.guide = g.key;
        const bar = el('div', { className: 'hdg-bar' }, el('span'));
        (bar.firstChild as HTMLElement).style.width = `${st.pct}%`;
        const section = el(
          'section',
          { className: 'hdg-guide' },
          el('div', { className: 'hdg-guide__head' },
            el('h3', {}, el('a', { href: href(g.key) }, g.label)),
            el('span', { className: 'hdg-guide__count' }, st.pct === 100 ? `All ${st.total} parts done` : `${st.done} of ${st.total} parts done`)),
          bar,
          st.next && st.done ? el('p', { className: 'hdg-guide__next' }, 'Next: ', el('a', { href: href(st.next.id) }, st.next.title)) : '',
          details,
        );
        section.dataset.guide = g.key;
        return section;
      }),
    );
  };
  render();
  document.addEventListener('hdg:progress', render);

  // Progress arriving from another device's link: confirm before adding it.
  let incoming: string | null = null;
  try {
    incoming = sessionStorage.getItem('hdg-import');
    sessionStorage.removeItem('hdg-import');
  } catch {
    /* ignore */
  }
  const banner = root.querySelector<HTMLElement>('.hdg-import')!;
  if (incoming) {
    const t = decodeTransfer(m, incoming);
    if (!t || !t.done.length) {
      banner.hidden = false;
      banner.querySelector('.hdg-import__text')!.textContent = 'That progress link could not be read.';
      banner.querySelector('.hdg-import__add')!.remove();
    } else {
      banner.hidden = false;
      banner.querySelector('.hdg-import__text')!.textContent =
        `This link carries progress from another device: ${t.done.length} finished pages. Add it to this device?`;
      banner.querySelector('.hdg-import__add')!.addEventListener('click', () => {
        const s = load();
        const other: Store = { v: 2, pages: Object.fromEntries(t.done.map((id) => [id, { d: now() }])), last: t.last };
        const added = mergeStore(s, other);
        save(s);
        banner.hidden = true;
        toast(added ? `Added ${added} finished pages.` : 'Nothing new: this device already had all of it.');
      });
    }
    banner.querySelector('.hdg-import__cancel')!.addEventListener('click', () => (banner.hidden = true));
  }

  // Link and QR code.
  const share = root.querySelector<HTMLElement>('.hdg-share')!;
  root.querySelector('.hdg-make-link')!.addEventListener('click', async () => {
    const link = `${location.origin}/progress/#import=${encodeTransfer(m, load())}`;
    const { renderSVG } = await import('uqr');
    share.querySelector('.hdg-share__qr')!.innerHTML = renderSVG(link, { ecc: 'L', border: 2 });
    share.querySelector<HTMLInputElement>('.hdg-share__link')!.value = link;
    share.hidden = false;
  });
  share.querySelector('.hdg-share__copy')!.addEventListener('click', async () => {
    const input = share.querySelector<HTMLInputElement>('.hdg-share__link')!;
    try {
      await navigator.clipboard.writeText(input.value);
      toast('Link copied.');
    } catch {
      input.select();
    }
  });

  // Backup file.
  root.querySelector('.hdg-download')!.addEventListener('click', () => {
    const data = JSON.stringify({ app: 'healthdataguides.com', exported: now(), ...load() }, null, 2);
    const url = URL.createObjectURL(new Blob([data], { type: 'application/json' }));
    const a = el('a', { href: url, download: `health-data-guides-progress-${now().slice(0, 10)}.json` });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  const file = root.querySelector<HTMLInputElement>('.hdg-restore-file')!;
  root.querySelector('.hdg-restore')!.addEventListener('click', () => file.click());
  file.addEventListener('change', async () => {
    const f = file.files?.[0];
    file.value = '';
    if (!f) return;
    try {
      const other = JSON.parse(await f.text());
      if (!other || typeof other.pages !== 'object') throw new Error('not a progress file');
      const s = load();
      const added = mergeStore(s, migrate({ v: other.v ?? 1, pages: other.pages, last: other.last }));
      save(s);
      toast(added ? `Restored ${added} finished pages.` : 'Nothing new: this device already had all of it.');
    } catch {
      toast('That file is not a Health Data Guides progress backup.');
    }
  });

  // Clear.
  root.querySelector('.hdg-clear')!.addEventListener('click', () => {
    if (!confirm('Clear your reading progress on this device? This cannot be undone.')) return;
    try {
      localStorage.removeItem(KEY);
    } catch {
      /* ignore */
    }
    applyCss({ v: 2, pages: {} });
    document.dispatchEvent(new CustomEvent('hdg:progress'));
    toast('Progress cleared on this device.');
  });
}

/* ---------- Start ---------- */

function start() {
  // Carry over progress saved under the old page ids, once.
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (raw && raw.pages && raw.v !== 2) save(migrate(raw as Store));
  } catch {
    /* nothing to carry over */
  }
  const page = document.getElementById('hdg-page');
  if (page) initGuidePage(page);
  const items = [...document.querySelectorAll<HTMLAnchorElement>('.starlight-sidebar-topics-dropdown-item[data-guide]')];
  // Percentages in the guide switcher are worked out when it is first opened.
  const switcher = document.querySelector('.starlight-sidebar-topics-dropdown-button');
  if (items.length && switcher) switcher.addEventListener('click', () => initSwitcher(items), { once: true });
  if (document.querySelector('.guide-card[data-guide]')) initHome();
  const progressPage = document.getElementById('hdg-progress-page');
  if (progressPage) initProgressPage(progressPage);
}

start();
