// Inlined into every page's <head> (see astro.config.mjs). It runs before the page is
// drawn, so reading-progress marks appear without a flash and without scanning the page:
// it writes CSS rules for the pages the reader has opened or finished, and the browser
// applies them as the sidebar and links are parsed. Progress lives only in this browser.
(function () {
  var KEY = 'hdg-progress';
  function esc(id) {
    return String(id).replace(/["\\]/g, '\\$&');
  }
  // Builds the CSS for a progress store. progress.ts calls this again after a change.
  window.hdgProgressCss = function (store) {
    var done = [];
    var opened = [];
    var pages = (store && store.pages) || {};
    for (var id in pages) {
      if (!Object.prototype.hasOwnProperty.call(pages, id)) continue;
      (pages[id].d ? done : opened).push(id);
    }
    var side = function (id) {
      // (Written as two strings so link checkers don't read it as a link.)
      return '#starlight__sidebar a[href' + '="/' + esc(id ? id + '/' : '') + '"]';
    };
    // The rules only switch on marks drawn by custom.css ("Reading progress" section).
    var css = '';
    if (done.length) {
      css += done.map(side).join(',') + '{--hdg-w:.95em;--hdg-m:var(--hdg-icon-check);--hdg-c:var(--hdg-color-done)}';
      css +=
        done
          .map(function (id) {
            return '.sl-markdown-content a[data-page="' + esc(id) + '"]';
          })
          .join(',') + '{--hdg-ld:inline-block;--hdg-lw:.8em;--hdg-lm:.2em}';
    }
    if (opened.length) {
      css += opened.map(side).join(',') + '{--hdg-w:.95em;--hdg-m:var(--hdg-icon-dot);--hdg-c:var(--hdg-color-opened)}';
    }
    return css;
  };
  try {
    // A progress link from another device: keep its data out of the address bar, and so
    // out of anything that reads the address, before any other script runs.
    if (location.pathname === '/progress/' && location.hash.indexOf('#import=') === 0) {
      sessionStorage.setItem('hdg-import', location.hash.slice(8));
      history.replaceState(null, '', location.pathname);
    }
    var store = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (!store) return;
    var style = document.createElement('style');
    style.id = 'hdg-progress-css';
    style.textContent = window.hdgProgressCss(store);
    document.head.appendChild(style);
    document.documentElement.setAttribute('data-hdg-progress', '');
  } catch (e) {
    /* Storage can be unavailable (private modes, blocked storage); the site works without it. */
  }
})();
