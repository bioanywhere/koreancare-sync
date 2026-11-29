/* Routine planner product shelves (snippets/bp-routine-planner.liquid, styles in assets/bp-routine.css).
   Each step gets one swipeable row of its products, above "Shop this step": the same one-row shelf as the
   homepage routine builder. Products come from the step's "Shop this step" collection (products.json); when a
   skin need is chosen, its tag (the last part of that link) filters them. A shelf loads only when its step is on
   screen, and reloads when the link changes (skin need, morning/evening, profile). Tapping a card opens the product. */
(function () {
  if (window.BPRpShelf) return; window.BPRpShelf = 1;
  var es = /^es/i.test(document.documentElement.lang || ''), ROWN = 12, cache = {};
  var T = es ? { all: 'Ver todo', prev: 'Productos anteriores', next: 'Más productos', list: 'Productos de este paso' } : { all: 'See all', prev: 'Previous products', next: 'More products', list: 'Products for this step' };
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
  function card(p) {
    var v = (p.variants || []).filter(function (x) { return x.available !== false; })[0] || (p.variants || [])[0] || {};
    var t = p.title || '', b = p.vendor || '', m = /^\[([^\]]+)\]\s*(.*)$/.exec(t); if (m) { b = m[1]; t = m[2]; }
    var src = p.images && p.images[0] && p.images[0].src;
    return '<a class="bp-rp__pc" href="' + esc((window.Shopify && Shopify.routes && Shopify.routes.root || '/') + 'products/' + p.handle) + '"><span class="bp-rp__im">' + (src ? '<img src="' + esc(img(src, 300)) + '" alt="" width="150" height="150" loading="lazy">' : '') + '</span><span class="bp-rp__br">' + esc(b) + '</span><span class="bp-rp__tt">' + esc(t) + '</span><span class="bp-rp__pr">' + money(Number(v.price) || 0) + '</span></a>';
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
    sh.innerHTML = '<div class="bp-rp__row" aria-busy="true">' + [0, 1, 2, 3].map(function () { return '<span class="bp-rp__sk"></span>'; }).join('') + '</div>';
    load(u).then(function (ps) {
      if (step._u !== key) return;
      ps = ps.filter(function (p) { return p.images && p.images.length && (p.variants || []).some(function (x) { return x.available !== false; }) && (!tag || tags(p).indexOf(tag) > -1); });
      if (!ps.length) { sh.hidden = true; return; }
      var more = ps.length > ROWN;
      sh.innerHTML = '<button type="button" class="bp-rp__rsa bp-rp__rsa--l" data-rps="-1" aria-label="' + T.prev + '" hidden>' + svg('<path d="M15 6l-6 6 6 6"/>') + '</button>' +
        '<div class="bp-rp__row" role="list" aria-label="' + T.list + '">' + ps.slice(0, ROWN).map(function (p) { return '<div role="listitem">' + card(p) + '</div>'; }).join('') +
        (more ? '<div role="listitem"><a class="bp-rp__all" href="' + esc(shop.getAttribute('href')) + '">' + T.all + ' ' + svg('<path d="M5 12h14M13 6l6 6-6 6"/>') + '</a></div>' : '') + '</div>' +
        '<button type="button" class="bp-rp__rsa bp-rp__rsa--r" data-rps="1" aria-label="' + T.next + '" hidden>' + svg('<path d="M9 6l6 6-6 6"/>') + '</button>';
      arrows(sh);
    });
  }
  function arrows(sh) {
    var r = sh.querySelector('.bp-rp__row'); if (!r) return;
    var up = function () { var l = sh.querySelector('.bp-rp__rsa--l'), g = sh.querySelector('.bp-rp__rsa--r'), over = r.scrollWidth > r.clientWidth + 2; if (l) l.hidden = !over || r.scrollLeft < 4; if (g) g.hidden = !over || r.scrollLeft > r.scrollWidth - r.clientWidth - 4; };
    r.addEventListener('scroll', up, { passive: true }); up();
    if (window.ResizeObserver) new ResizeObserver(up).observe(r);
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-rps]'); if (!b) return;
    var r = b.parentNode.querySelector('.bp-rp__row'); if (r) r.scrollBy({ left: +b.getAttribute('data-rps') * r.clientWidth * .8, behavior: reduce ? 'auto' : 'smooth' });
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
