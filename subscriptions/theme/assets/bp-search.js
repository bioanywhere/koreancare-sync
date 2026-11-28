/*
  Store search (snippets/bp-search.liquid): one panel for every search entry point. The phone tab bar's Search,
  the header search button (Horizon's #search-modal) and the desktop top-bar field all open it.
  - Before typing: recent searches, "What would you like to solve?" concern tiles, trending searches, categories,
    popular brands.
  - While typing (Shopify predictive search, /search/suggest.json): suggested searches, products (photo, brand,
    price, "Fits you", quick add), brands, ingredients, collections, and a link to matching routines in Discover.
  - A concern tile: a short explanation, its routine in Discover, and the best products for it grouped by step.
  - "Fits my profile" (on by default when a beauty profile exists) puts products that suit the profile first.
  Brands, concerns, steps and fit come from the beauty-profile data (window.BPProfile, snippets/bp-profile-head).
*/
(function () {
  'use strict';
  var el = document.querySelector('[data-bp-search]');
  if (!el || el.dataset.ready) return;
  el.dataset.ready = '1';
  var C = JSON.parse(el.querySelector('[data-bp-search-cfg]').textContent), L = C.labels;
  var RKEY = 'bp-search-recent', FKEY = 'bp-search-fit', PKEY = 'bp-beauty-profile';
  var S = { q: '', concern: null, res: null, busy: false, D: null, ing: null, conc: null, fit: true, opener: null, toast: '' };
  var timer = null, ctrl = null, seq = 0, items = {};
  try { S.fit = localStorage.getItem(FKEY) !== '0'; } catch (e) {}

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function T(k, o) { var s = L[k] || ''; for (var n in (o || {})) s = s.split('[' + n + ']').join(o[n]); return s; }
  function mark(t, q) { var s = String(t), i = q ? s.toLowerCase().indexOf(q.toLowerCase()) : -1; return i < 0 ? esc(s) : esc(s.slice(0, i)) + '<mark>' + esc(s.slice(i, i + q.length)) + '</mark>' + esc(s.slice(i + q.length)); }
  function slug(n) { return String(n).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }
  function money(v, cents) { var n = Number(v) / (cents ? 100 : 1); try { return new Intl.NumberFormat(document.documentElement.lang || 'en', { style: 'currency', currency: (window.Shopify && Shopify.currency && Shopify.currency.active) || 'USD' }).format(n); } catch (e) { return '$' + n.toFixed(2); } }
  function profile() { try { return JSON.parse(localStorage.getItem(PKEY)) || null; } catch (e) { return null; } }
  function hasProfile() { var p = profile(); return !!(p && (p.skin_type || (p.concerns || []).length)); }
  function recent() { try { return JSON.parse(localStorage.getItem(RKEY)) || []; } catch (e) { return []; } }
  function remember(q) { q = q.trim(); if (!q) return; var r = recent().filter(function (x) { return x.toLowerCase() !== q.toLowerCase(); }); r.unshift(q); try { localStorage.setItem(RKEY, JSON.stringify(r.slice(0, 5))); } catch (e) {} }
  function brandOf(title) { var m = /^\[([^\]]+)\]\s*/.exec(title || ''); return m ? m[1] : ''; }
  function nameOf(title) { return String(title || '').replace(/^\[[^\]]+\]\s*/, ''); }
  function img(u, w) { if (!u) return ''; u = String(u); if (u.indexOf('//') === 0) u = 'https:' + u; return u + (u.indexOf('?') < 0 ? '?' : '&') + 'width=' + (w || 160); }
  function ico(d, n) { return '<svg width="' + (n || 20) + '" height="' + (n || 20) + '" viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + d + '</svg>'; }
  var IC = { search: '<circle cx="11" cy="11" r="7"/><path d="M16.5 16.5L21 21"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>', back: '<path d="M15 5l-7 7 7 7"/>', clock: '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>', trend: '<path d="M4 16l6-6 4 4 6-6M14 8h6v6"/>', arrow: '<path d="M7 17L17 7M9 7h8v8"/>', plus: '<path d="M12 5v14M5 12h14"/>', spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>', ok: '<path d="M5 12l5 5 9-10"/>' };

  /* ---- the panel: built once; only the body is redrawn, so the field keeps focus and caret ---- */
  el.innerHTML = '<div class="bp-srch__scrim" data-bs-close></div><div class="bp-srch__panel" role="dialog" aria-modal="true" aria-label="' + esc(L.title) + '">' +
    '<form class="bp-srch__bar" role="search" action="' + esc(C.search_url) + '" method="get"><button type="button" class="bp-srch__ib bp-srch__back" data-bs-close aria-label="' + esc(L.close) + '">' + ico(IC.back, 22) + '</button>' +
    '<label class="bp-srch__field"><span class="visually-hidden">' + esc(L.title) + '</span>' + ico(IC.search, 18) + '<input type="search" name="q" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" placeholder="' + esc(L.placeholder) + '" data-bs-q>' +
    '<button type="button" class="bp-srch__ib bp-srch__clear" data-bs-clear aria-label="' + esc(L.clear) + '" hidden>' + ico(IC.x, 18) + '</button></label>' +
    '<button type="button" class="bp-srch__ib bp-srch__x" data-bs-close aria-label="' + esc(L.close) + '">' + ico(IC.x, 22) + '</button></form>' +
    '<div class="bp-srch__fit" data-bs-fitbar></div><div class="bp-srch__body" data-bs-body></div><div class="bp-srch__foot" data-bs-foot hidden></div>' +
    '<p class="visually-hidden" role="status" aria-live="polite" data-bs-status></p><div class="bp-srch__toast" role="status" data-bs-toast hidden></div></div>';
  var input = el.querySelector('[data-bs-q]'), body = el.querySelector('[data-bs-body]'), foot = el.querySelector('[data-bs-foot]'), fitbar = el.querySelector('[data-bs-fitbar]'), status = el.querySelector('[data-bs-status]'), clearB = el.querySelector('[data-bs-clear]'), toastEl = el.querySelector('[data-bs-toast]');

  /* ---- data: beauty-profile data (brands, concerns, steps, fit) and the ingredient index, loaded on first open ---- */
  function loadData() {
    if (!S.dataP && window.BPProfile && window.BPProfile.ready) S.dataP = window.BPProfile.ready().then(function (D) { S.D = D; draw(); }).catch(function () {});
    if (!S.ingP) S.ingP = fetch(C.ing_index).then(function (r) { return r.json(); }).then(function (d) { S.ing = d.items || []; if (S.q) draw(); }).catch(function () { S.ing = []; });
  }
  function fits(h) {
    if (!S.fit || !S.D || !hasProfile() || !window.BPProfile.evaluate) return false;
    try { var e = window.BPProfile.evaluate(h); return !!(e && !e.alerts.length && (e.level === 'great' || e.level === 'good')); } catch (er) { return false; }
  }
  function matchIng(q) {
    if (!S.ing || q.length < 2) return [];
    var ql = q.toLowerCase(), a = [], b = [];
    for (var i = 0; i < S.ing.length; i++) { var r = S.ing[i], n = r[0].toLowerCase(), p = n.indexOf(ql); if (p < 0) continue; (p === 0 || n.charAt(p - 1) === ' ' ? a : b).push(r); }
    var by = function (x, y) { return (y[3] || 0) - (x[3] || 0); };
    return a.sort(by).concat(b.sort(by)).slice(0, 3);
  }
  function matchBrands(q) {
    var B = (S.D && S.D.tax.brands) || C.brands, ql = q.toLowerCase();
    return q.length < 2 ? [] : B.filter(function (b) { return b.toLowerCase().indexOf(ql) >= 0; }).sort(function (x, y) { return x.toLowerCase().indexOf(ql) - y.toLowerCase().indexOf(ql); }).slice(0, 4);
  }
  function concernFor(q) { var ql = q.trim().toLowerCase(); return ql ? C.concerns.filter(function (k) { return k.name.toLowerCase() === ql || k.h === ql; })[0] || null : null; }

  /* ---- searching ---- */
  function search(q) {
    clearTimeout(timer); if (ctrl) ctrl.abort();
    var my = ++seq;
    if (!q.trim()) { S.res = null; S.busy = false; draw(); return; }
    S.busy = true;
    timer = setTimeout(function () {
      ctrl = window.AbortController ? new AbortController() : null;
      var u = C.suggest_url + '?q=' + encodeURIComponent(q.trim()) + '&resources[type]=product,query,collection&resources[limit]=8&resources[limit_scope]=each&resources[options][unavailable_products]=last';
      fetch(u, { signal: ctrl ? ctrl.signal : undefined, headers: { Accept: 'application/json' } }).then(function (r) { return r.json(); }).then(function (j) {
        if (my !== seq) return;
        var R = (j && j.resources && j.resources.results) || {};
        S.res = { products: R.products || [], queries: R.queries || [], collections: R.collections || [] }; S.busy = false; draw();
      }).catch(function (e) { if (e && e.name === 'AbortError') return; if (my === seq) { S.res = { products: [], queries: [], collections: [] }; S.busy = false; draw(); } });
    }, 160);
  }
  function concernProducts(k) {
    if (!S.D || !k) return null;
    var D = S.D, c = D.tax.conBy && D.tax.conBy[k.h];
    if (!c) return [];
    var rows = [];
    Object.keys(D.p).forEach(function (h) {
      var r = D.p[h]; if (!r[3] || (r[5] || []).indexOf(c.i) < 0) return;
      var e = null; try { e = window.BPProfile.evaluate(h); } catch (er) {}
      if (e && (e.alerts.length || e.level === 'allergen')) return;
      rows.push({ h: h, step: r[2], s: (e && e.level === 'great' ? 2 : e && e.level === 'good' ? 1 : 0) + (r[4] === 0 ? 0.5 : 0) });
    });
    var out = [];
    [0, 1, 2, 3, 4].forEach(function (st) { rows.filter(function (x) { return x.step === st; }).sort(function (a, b) { return b.s - a.s || (a.h < b.h ? -1 : 1); }).slice(0, 2).forEach(function (x) { out.push(x); }); });
    return out;
  }
  function loadItem(h) {
    if (!items[h]) items[h] = fetch(C.root + 'products/' + encodeURIComponent(h) + '?view=bp-item', { credentials: 'same-origin' }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (it) { items[h] = it; draw(); return it; }).catch(function () { items[h] = { failed: true }; });
    return items[h];
  }

  /* ---- drawing ---- */
  function chip(attrs, inner, cls) { return '<button type="button" class="bp-srch__chip' + (cls ? ' ' + cls : '') + '" ' + attrs + '>' + inner + '</button>'; }
  function sec(t, right, inner, cls) { return '<section class="bp-srch__sec' + (cls ? ' ' + cls : '') + '"><div class="bp-srch__sech"><h2>' + esc(t) + '</h2>' + (right || '') + '</div>' + inner + '</section>'; }
  function prodRow(p) {
    var f = fits(p.handle), brand = p.brand || brandOf(p.title), name = p.name || nameOf(p.title);
    return '<div class="bp-srch__prod"><a class="bp-srch__plink" href="' + esc(p.url) + '"><span class="bp-srch__thumb">' + (p.image ? '<img src="' + esc(img(p.image, 160)) + '" alt="" loading="lazy" width="56" height="56">' : '') + '</span>' +
      '<span class="bp-srch__pt">' + (brand ? '<small>' + esc(brand) + '</small>' : '') + '<span class="bp-srch__pn">' + mark(name, S.concern ? '' : S.q.trim()) + '</span><span class="bp-srch__pm"><b>' + esc(money(p.price, p.cents)) + '</b>' + (f ? '<span class="bp-srch__fitb">' + esc(L.fits_you) + '</span>' : '') + (p.available === false ? '<span class="bp-srch__oos">' + esc(L.sold_out) + '</span>' : '') + '</span></span></a>' +
      (p.available === false ? '' : '<button type="button" class="bp-srch__add" data-bs-add="' + esc(p.handle) + '" aria-label="' + esc(T('add_a', { name: name })) + '">' + ico(IC.plus, 18) + '</button>') + '</div>';
  }
  function fitBar() {
    if (!hasProfile()) return '<a class="bp-srch__fitlink" href="' + esc(C.profile_url) + '">' + ico(IC.spark, 16) + esc(L.fit_setup) + '</a>';
    var p = profile() || {}, sk = (S.D && p.skin_type && S.D.tax.skinBy && S.D.tax.skinBy[p.skin_type]) ? S.D.tax.skinBy[p.skin_type].label : '', cs = (p.concerns || []).map(function (h) { var k = S.D && S.D.tax.conBy && S.D.tax.conBy[h]; return k ? k.label : ''; }).filter(Boolean).slice(0, 2).join(', ');
    return '<button type="button" class="bp-srch__switch" role="switch" aria-checked="' + S.fit + '" data-bs-fit><span class="bp-srch__track" aria-hidden="true"><i></i></span>' + esc(L.fit) + '</button>' + (sk || cs ? '<span class="bp-srch__fitsum">' + esc([sk, cs].filter(Boolean).join(' · ')) + '</span>' : '');
  }
  /* Category icons, the same drawings as the area chips on Discover (drop, lipstick, hair strands, leaf). */
  var CAT_ICON = { skin: '<path d="M12 3c3 4 6 7.2 6 11a6 6 0 01-12 0c0-3.8 3-7 6-11z"/>', hair: '<path d="M6 21c0-6 3-8 3-12S8 4 8 3M12 21c0-6 3-8 3-12s-1-5-1-6M18 21c0-5 2-7 2-10"/>', makeup: '<path d="M9 21h6V11H9zM10 11V7l4-3v7"/>', body: '<path d="M5 19c0-8 6-14 14-14 0 8-6 14-14 14zM5 19l7-7"/>', well: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>' };
  function catIcon(a) { return '<svg class="bp-srch__catico" width="40" height="40" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' + (CAT_ICON[a] || CAT_ICON.skin) + '</svg>'; }
  function zero() {
    var r = recent(), h = '';
    if (r.length) h += sec(L.recent, '<button type="button" class="bp-srch__link" data-bs-recent-clear>' + esc(L.clear_all) + '</button>', '<ul class="bp-srch__list">' + r.map(function (t) { return '<li><button type="button" class="bp-srch__row" data-bs-q-set="' + esc(t) + '">' + ico(IC.clock, 18) + '<span>' + esc(t) + '</span></button><button type="button" class="bp-srch__ib bp-srch__rm" data-bs-recent-rm="' + esc(t) + '" aria-label="' + esc(T('remove_a', { q: t })) + '">' + ico(IC.x, 16) + '</button></li>'; }).join('') + '</ul>');
    h += sec(L.solve, '', '<div class="bp-srch__conc">' + C.concerns.map(function (k) { return '<button type="button" class="bp-srch__ctile bp-srch__ctile--' + esc(k.area) + '" data-bs-concern="' + esc(k.h) + '"><b>' + esc(k.name) + '</b><small>' + esc(k.sub) + '</small></button>'; }).join('') + '</div>');
    h += sec(L.trending, '', '<div class="bp-srch__chips">' + C.trending.map(function (t) { return chip('data-bs-q-set="' + esc(t) + '"', '<span class="bp-srch__acc">' + ico(IC.trend, 16) + '</span>' + esc(t)); }).join('') + '</div>');
    h += sec(L.categories, '', '<div class="bp-srch__cats">' + C.categories.map(function (k) { return '<a class="bp-srch__cat bp-srch__cat--' + esc(k.area) + '" href="' + esc(k.url) + '"><span>' + catIcon(k.area) + '</span>' + esc(k.name) + '</a>'; }).join('') + '</div>');
    h += sec(L.brands, '', '<div class="bp-srch__chips bp-srch__chips--row">' + C.brands_top.map(function (b) { return '<a class="bp-srch__chip" href="' + esc(C.root + 'collections/' + slug(b)) + '">' + esc(b) + '</a>'; }).join('') + '</div>');
    return h;
  }
  function concernView(k) {
    var list = concernProducts(k), h = '<div class="bp-srch__ccard"><span class="bp-srch__ck">' + ico(IC.spark, 16) + esc(T('for_c', { c: k.name.toLowerCase() })) + '</span><p>' + esc(k.text) + '</p><a class="bp-srch__btn" href="' + esc(C.discover_url + '?plan=bp-' + k.h) + '">' + esc(T('see_routine', { c: k.name.toLowerCase() })) + '</a></div>';
    if (!list) return h + '<p class="bp-srch__muted">' + esc(L.loading) + '</p>';
    var by = {};
    list.forEach(function (x) { var it = items[x.h]; if (!it) loadItem(x.h); if (!it || it.then || it.failed) return; (by[x.step] = by[x.step] || []).push(it); });
    Object.keys(by).sort().forEach(function (st) {
      h += sec(String(L['step_' + st] || ''), '', by[st].map(function (it) { var v = (it.variants || []).filter(function (q) { return q.available; })[0] || (it.variants || [])[0] || {}; return prodRow({ handle: it.handle, url: it.url, title: it.title, image: it.image, price: v.price, cents: true, available: !!v.id }); }).join(''));
    });
    return h;
  }
  function results() {
    var q = S.q.trim(), R = S.res, h = '';
    if (!R) return '<p class="bp-srch__muted">' + esc(L.searching) + '</p>';
    var k = concernFor(q);
    if (k) h += '<button type="button" class="bp-srch__ccard bp-srch__ccard--btn" data-bs-concern="' + esc(k.h) + '"><span class="bp-srch__ck">' + ico(IC.spark, 16) + esc(T('for_c', { c: k.name.toLowerCase() })) + '</span><p>' + esc(k.text) + '</p></button>';
    var qs = R.queries.filter(function (x) { return x.text.toLowerCase() !== q.toLowerCase(); }).slice(0, 4);
    if (qs.length) h += '<ul class="bp-srch__list bp-srch__sugs">' + qs.map(function (x) { return '<li><button type="button" class="bp-srch__row" data-bs-q-set="' + esc(x.text) + '">' + ico(IC.search, 18) + '<span>' + mark(x.text, q) + '</span><span class="bp-srch__go">' + ico(IC.arrow, 16) + '</span></button></li>'; }).join('') + '</ul>';
    var ps = R.products.slice();
    if (S.fit && S.D && hasProfile()) ps.sort(function (a, b) { return (fits(b.handle) ? 1 : 0) - (fits(a.handle) ? 1 : 0); });
    if (ps.length) h += sec(L.products, '', ps.map(function (p) { return prodRow({ handle: p.handle, url: p.url, title: p.title, image: p.image || (p.featured_image && p.featured_image.url), price: p.price, available: p.available }); }).join(''));
    var bs = matchBrands(q);
    if (bs.length) h += sec(L.brands_h, '', '<div class="bp-srch__chips">' + bs.map(function (b) { return '<a class="bp-srch__chip" href="' + esc(C.root + 'collections/' + slug(b)) + '"><span>' + mark(b, q) + '</span></a>'; }).join('') + '</div>');
    var ig = matchIng(q);
    if (ig.length) h += sec(L.ingredients, '', '<div class="bp-srch__chips">' + ig.map(function (r) { return '<a class="bp-srch__chip bp-srch__chip--soft" href="' + esc(C.ing_base + (r[1] || slug(r[0]))) + '"><span>' + mark(r[0], q) + '</span>' + (r[3] ? '<small>' + r[3] + '</small>' : '') + '</a>'; }).join('') + '</div>');
    if (R.collections.length) h += sec(L.collections, '', '<div class="bp-srch__chips">' + R.collections.slice(0, 3).map(function (c) { return '<a class="bp-srch__chip" href="' + esc(c.url) + '"><span>' + mark(c.title, q) + '</span></a>'; }).join('') + '</div>');
    if (ps.length || k) h += '<a class="bp-srch__rlink" href="' + esc(C.discover_url + '?q=' + encodeURIComponent(q)) + '">' + ico(IC.spark, 18) + '<span>' + esc(T('routines_for', { q: q })) + '</span>' + ico(IC.arrow, 16) + '</a>';
    if (!ps.length && !qs.length && !bs.length && !ig.length && !R.collections.length && !k) h += '<div class="bp-srch__none"><strong>' + esc(T('none', { q: q })) + '</strong><p>' + esc(L.none_x) + '</p><div class="bp-srch__chips">' + C.trending.map(function (t) { return chip('data-bs-q-set="' + esc(t) + '"', esc(t)); }).join('') + '</div></div>';
    return h;
  }
  function draw() {
    if (el.hidden) return;
    var q = S.q.trim();
    fitbar.innerHTML = fitBar();
    clearB.hidden = !S.q;
    body.innerHTML = S.concern ? concernView(S.concern) : q ? results() : zero();
    var showFoot = !!q && !S.concern && S.res && S.res.products.length;
    foot.hidden = !showFoot;
    foot.innerHTML = showFoot ? '<a class="bp-srch__btn bp-srch__btn--wide" href="' + esc(C.search_url + '?q=' + encodeURIComponent(q) + '&type=product&options[prefix]=last') + '" data-bs-all>' + esc(T('see_all', { q: q })) + '</a>' : '';
    status.textContent = S.concern ? T('for_c', { c: S.concern.name.toLowerCase() }) : q && S.res && !S.busy ? T(S.res.products.length === 1 ? 'n_1' : 'n_n', { n: S.res.products.length }) : '';
  }

  /* ---- open / close ---- */
  function open(opener, q) {
    if (!el.hidden) { input.focus(); return; }
    S.opener = opener || document.activeElement; S.concern = null;
    el.hidden = false; document.documentElement.classList.add('bp-srch-lock');
    loadData();
    input.value = q || ''; S.q = input.value; S.res = null;
    if (S.q.trim()) search(S.q);
    draw();
    requestAnimationFrame(function () { input.focus(); });
    var tb = document.querySelector('[data-bp-search-open]'); if (tb) tb.setAttribute('aria-expanded', 'true');
  }
  function close() {
    if (el.hidden) return;
    el.hidden = true; document.documentElement.classList.remove('bp-srch-lock');
    var tb = document.querySelector('[data-bp-search-open]'); if (tb) tb.setAttribute('aria-expanded', 'false');
    var o = S.opener && S.opener.id === 'bp-topbar-q' ? S.opener.form && S.opener.form.querySelector('button[type="submit"]') : S.opener;
    if (o && o.focus && document.contains(o)) { try { o.focus({ preventScroll: true }); } catch (e) {} }
  }
  function setQ(q, keep) { input.value = q; S.q = q; S.concern = null; if (!keep) remember(q); search(q); draw(); input.focus(); }
  function toast(t) { toastEl.textContent = t; toastEl.hidden = false; clearTimeout(S.tt); S.tt = setTimeout(function () { toastEl.hidden = true; }, 3200); }

  input.addEventListener('input', function () { S.q = input.value; S.concern = null; search(S.q); draw(); });
  el.addEventListener('submit', function (e) { if (!input.value.trim()) { e.preventDefault(); return; } remember(input.value); });
  el.addEventListener('click', function (e) {
    var b = e.target.closest('button,a'); if (!b || !el.contains(b)) return;
    if (b.hasAttribute('data-bs-close')) { e.preventDefault(); return close(); }
    if (b.hasAttribute('data-bs-clear')) { input.value = ''; S.q = ''; S.concern = null; S.res = null; draw(); return input.focus(); }
    if (b.hasAttribute('data-bs-q-set')) return setQ(b.getAttribute('data-bs-q-set'));
    if (b.hasAttribute('data-bs-recent-clear')) { try { localStorage.removeItem(RKEY); } catch (er) {} draw(); return input.focus(); }
    if (b.hasAttribute('data-bs-recent-rm')) { var t = b.getAttribute('data-bs-recent-rm'); try { localStorage.setItem(RKEY, JSON.stringify(recent().filter(function (x) { return x !== t; }))); } catch (er) {} draw(); return input.focus(); }
    if (b.hasAttribute('data-bs-concern')) { var k = C.concerns.filter(function (x) { return x.h === b.getAttribute('data-bs-concern'); })[0]; if (k) { S.concern = k; input.value = k.name; S.q = k.name; remember(k.name); loadData(); draw(); body.scrollTop = 0; input.focus(); status.textContent = T('for_c', { c: k.name.toLowerCase() }); } return; }
    if (b.hasAttribute('data-bs-fit')) { S.fit = !S.fit; try { localStorage.setItem(FKEY, S.fit ? '1' : '0'); } catch (er) {} draw(); var f = el.querySelector('[data-bs-fit]'); if (f) f.focus(); return; }
    if (b.hasAttribute('data-bs-add')) { e.preventDefault(); return add(b); }
    if (b.tagName === 'A' && S.q.trim()) remember(S.q);
  });
  /* quick add: the first available variant, then the cart icon is told the new count */
  function add(b) {
    var h = b.getAttribute('data-bs-add'); b.disabled = true;
    fetch(C.root + 'products/' + encodeURIComponent(h) + '.js', { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (p) {
      var v = (p.variants || []).filter(function (x) { return x.available; })[0]; if (!v) throw 0;
      return fetch(C.root + 'cart/add.js', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ items: [{ id: v.id, quantity: 1 }] }) }).then(function (r) { if (!r.ok) throw 0; return p; });
    }).then(function (p) {
      b.innerHTML = ico(IC.ok, 18); b.classList.add('is-done'); toast(T('added', { name: nameOf(p.title) }));
      return fetch(C.root + 'cart.js', { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (cart) {
        var ev = new Event('shopify:cart:lines-update', { bubbles: true });   // what the header cart icon listens for
        ev.promise = Promise.resolve({ cart: { totalQuantity: cart.item_count }, detail: { itemCount: cart.item_count } });
        document.dispatchEvent(ev);
      });
    }).catch(function () { b.disabled = false; toast(L.add_fail); });
  }
  el.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { e.preventDefault(); return close(); }
    if (e.key !== 'Tab') return;
    var f = [].filter.call(el.querySelectorAll('.bp-srch__panel button:not([hidden]):not([disabled]),.bp-srch__panel a[href],.bp-srch__panel input'), function (x) { return x.offsetParent !== null; });
    if (!f.length) return;
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  });

  /* ---- entry points: Horizon's search modal (header button, phone tab bar) and the desktop top-bar field ---- */
  function hook() {
    var m = document.getElementById('search-modal');
    if (m && !m.dataset.bpHooked) { m.dataset.bpHooked = '1'; m.showDialog = function () { open(document.activeElement); }; }
  }
  hook();
  if (window.customElements && customElements.whenDefined) customElements.whenDefined('dialog-component').then(hook).catch(function () {});
  window.addEventListener('load', hook);
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[on\\:click="#search-modal/showDialog"],[data-bp-search-open],[data-bp-search-bar]');
    if (t) { e.preventDefault(); e.stopImmediatePropagation(); open(t); }
  }, true);
  var top = document.getElementById('bp-topbar-q');
  if (top) top.addEventListener('focus', function () { var v = top.value; top.blur(); open(top, v); });
  window.BPSearch = { open: open, close: close };
  if (/[?&]bp_search=1(&|$)/.test(location.search)) open(null);
})();
