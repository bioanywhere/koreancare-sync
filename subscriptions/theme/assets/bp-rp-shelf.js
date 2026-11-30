/* Routine planner product posters (snippets/bp-routine-planner.liquid, styles in assets/bp-routine.css).
   Each step gets one poster above "Shop this step", like the Discover posters: a large picture that slides through
   the step's products (swipe, or the arrows on hover), dots for where you are, and the shown product's brand, name
   and price below. Products come from the step's "Shop this step" collection (products.json); when a
   skin need is chosen, its tag (the last part of that link) filters them. A poster loads only when its step is on
   screen, and reloads when the link changes (skin need, morning/evening, profile). Tapping the poster opens the product shown. */
(function () {
  if (window.BPRpShelf) return; window.BPRpShelf = 1;
  var es = /^es/i.test(document.documentElement.lang || ''), ROWN = 12, cache = {};
  var T = es ? { prev: 'Producto anterior', next: 'Siguiente producto', of: 'de' } : { prev: 'Previous product', next: 'Next product', of: 'of' };
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function money(v) { var c = (window.Shopify && Shopify.currency) || {}, r = Number(c.rate) || 1; try { return new Intl.NumberFormat(document.documentElement.lang || 'en', { style: 'currency', currency: c.active || 'USD' }).format(v * r); } catch (e) { return '$' + (v * r).toFixed(2); } }
  function img(u, w) { return u ? u + (u.indexOf('?') > -1 ? '&' : '?') + 'width=' + w : ''; }
  function svg(d) { return '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; }
  function load(u) {
    if (!cache[u]) cache[u] = fetch(u, { credentials: 'same-origin', headers: { Accept: 'application/json' } }).then(function (r) { return r.ok ? r.json() : { products: [] }; }).then(function (j) { return j.products || []; }).catch(function () { return []; });
    return cache[u];
  }
  function tags(p) { return Array.isArray(p.tags) ? p.tags : String(p.tags || '').split(/,\s*/); }
  function info(p) {       // what the poster shows for one product
    var v = (p.variants || []).filter(function (x) { return x.available !== false; })[0] || (p.variants || [])[0] || {};
    var t = p.title || '', b = p.vendor || '', m = /^\[([^\]]+)\]\s*(.*)$/.exec(t); if (m) { b = m[1]; t = m[2]; }
    return { b: b, t: t, pr: money(Number(v.price) || 0), src: p.images && p.images[0] && p.images[0].src, href: (window.Shopify && Shopify.routes && Shopify.routes.root || '/') + 'products/' + p.handle };
  }
  function build(step) {
    var shop = step.querySelector('.bp-rp__link--shop'), sh = step.querySelector('.bp-rp__shelf');
    if (!shop || shop.hidden) { if (sh) sh.hidden = true; step._u = ''; return; }
    var base = (shop.getAttribute('data-url') || '').replace(/\/$/, ''), path = new URL(shop.href, location.href).pathname.replace(/\/$/, '');
    var tag = path.indexOf(base + '/') === 0 ? decodeURIComponent(path.slice(base.length + 1)) : '';
    var u = base + '/products.json?limit=' + (tag ? 120 : ROWN + 1), key = u + '#' + tag;
    if (step._u === key) return; step._u = key;
    if (!sh) {
      sh = document.createElement('div'); sh.className = 'bp-rp__shelf';
      var kinds = step.querySelector('.bp-rp__kinds'); (kinds || shop).parentNode.insertBefore(sh, kinds ? kinds.nextSibling : shop);
    }
    sh.hidden = false;
    sh.innerHTML = '<span class="bp-rp__post is-busy" aria-busy="true"><span class="bp-rp__pss"></span><span class="bp-rp__ptx"><span class="bp-rp__sk"></span></span></span>';
    load(u).then(function (ps) {
      if (step._u !== key) return;
      ps = ps.filter(function (p) { return p.images && p.images.length && (p.variants || []).some(function (x) { return x.available !== false; }) && (!tag || tags(p).indexOf(tag) > -1); });
      if (!ps.length) { sh.hidden = true; return; }
      var L = sh._ps = ps.slice(0, ROWN).map(info), many = L.length > 1, f = L[0];
      sh.innerHTML = '<a class="bp-rp__post" href="' + esc(f.href) + '"><span class="bp-rp__pss" data-rpp>' + L.map(function (x, i) { return '<span class="bp-rp__psl"><img src="' + esc(img(x.src, 480)) + '" alt="' + esc(x.b + ' ' + x.t) + '" width="240" height="240"' + (i ? '' : ' loading="lazy"') + '></span>'; }).join('') + '</span>' +
        '<span class="bp-rp__ptx">' + (many ? '<span class="bp-rp__pdots" aria-hidden="true">' + L.map(function (x, i) { return '<i' + (i ? '' : ' class="is-on"') + '></i>'; }).join('') + '</span>' : '') +
        '<span class="bp-rp__pbr">' + esc(f.b) + '</span><span class="bp-rp__ptt">' + esc(f.t) + '</span><span class="bp-rp__ppr">' + f.pr + '</span>' + (many ? '<span class="bp-rp__pn">1 ' + T.of + ' ' + L.length + '</span>' : '') + '</span></a>' +
        (many ? '<button type="button" class="bp-rp__rsa bp-rp__rsa--l" data-rpa="-1" aria-label="' + T.prev + '" hidden>' + svg('<path d="M15 6l-6 6 6 6"/>') + '</button><button type="button" class="bp-rp__rsa bp-rp__rsa--r" data-rpa="1" aria-label="' + T.next + '">' + svg('<path d="M9 6l6 6-6 6"/>') + '</button>' : '');
      var r = sh.querySelector('[data-rpp]'); sh._i = 0; r.addEventListener('scroll', function () { show(sh); }, { passive: true });
    });
  }
  function show(sh) {       // the product in view: its dot, name, price and link; the arrows hide at either end
    var r = sh.querySelector('[data-rpp]'), L = sh._ps || []; if (!r || !L.length) return;
    var i = Math.max(0, Math.min(L.length - 1, Math.round(r.scrollLeft / (r.clientWidth || 1)))), x = L[i];
    var l = sh.querySelector('[data-rpa="-1"]'), g = sh.querySelector('[data-rpa="1"]'); if (l) l.hidden = i <= 0; if (g) g.hidden = i >= L.length - 1;
    if (sh._i === i) return; sh._i = i;
    [].forEach.call(sh.querySelectorAll('.bp-rp__pdots i'), function (d, k) { d.classList.toggle('is-on', k === i); });
    sh.querySelector('.bp-rp__post').setAttribute('href', x.href);
    sh.querySelector('.bp-rp__pbr').textContent = x.b; sh.querySelector('.bp-rp__ptt').textContent = x.t; sh.querySelector('.bp-rp__ppr').textContent = x.pr;
    var n = sh.querySelector('.bp-rp__pn'); if (n) n.textContent = (i + 1) + ' ' + T.of + ' ' + L.length;
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-rpa]'); if (!b) return;
    var r = b.parentNode.querySelector('[data-rpp]'); if (r) r.scrollBy({ left: +b.getAttribute('data-rpa') * r.clientWidth, behavior: reduce ? 'auto' : 'smooth' });
  });
  function init(root) {
    if (root._bpShelf) return; root._bpShelf = 1;
    var steps = root.querySelectorAll('.bp-rp__step');
    var io = window.IntersectionObserver ? new IntersectionObserver(function (es2) { es2.forEach(function (en) { if (en.isIntersecting) { en.target._seen = 1; build(en.target); } }); }, { rootMargin: '300px 0px' }) : null;
    [].forEach.call(steps, function (s) { if (io) io.observe(s); else { s._seen = 1; build(s); } });
    // the planner rewrites "Shop this step" when the skin need, time or profile changes: rebuild shelves already seen
    var t = null;
    new MutationObserver(function () { clearTimeout(t); t = setTimeout(function () { [].forEach.call(steps, function (s) { if (s._seen) build(s); }); }, 120); })
      .observe(root, { subtree: true, attributes: true, attributeFilter: ['href', 'hidden', 'data-need', 'data-time', 'data-area'] });
  }
  function all() { [].forEach.call(document.querySelectorAll('[data-bp-rp]'), init); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', all); else all();
})();
