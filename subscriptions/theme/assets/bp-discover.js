/*
  Discover: the marketplace of beauty plans (sections/bp-discover-page.liquid, /pages/discover).
  Browse, search and filter plans, look inside one, then join it. Joining COPIES the plan into the customer's own
  plans (profile keys `goals` and `routine`, see assets/bp-plan.js); the published plan is never changed by that, and
  later changes to it do not reach the copy. The copy keeps `src` (where it came from).

  Where plans come from:
    official   made here from the catalogue and the customer's beauty profile, one per goal (id "bp-<goal>")
    expert, brand, community   published from My plans, read from the app proxy (/apps/beauty-profile?market=1,
               profile/sync-app in the repository). A published plan holds no free text.
  Saved plans are kept in the profile (`saved`). Ratings and join counts need a signed-in customer.
*/
(function () {
  'use strict';
  var KEY = 'bp-beauty-profile', API = '/apps/beauty-profile';
  function profile() { try { return JSON.parse(localStorage.getItem(KEY)) || null; } catch (e) { return null; } }
  function setProfile(fn) {
    var p = profile() || { v: 1 };
    fn(p);
    p.updated = new Date().toISOString().slice(0, 10);
    try { localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) {}
    document.dispatchEvent(new CustomEvent('bp:profile', { detail: p }));
  }
  function esc(s) { var d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML.replace(/"/g, '&quot;'); }
  function init(el) {
    if (el.dataset.ready) return;
    el.dataset.ready = '1';
    var L = JSON.parse(el.querySelector('[data-dc-labels]').textContent), body = el.querySelector('[data-dc-body]');
    var lang = document.documentElement.lang || 'en', root = (window.Shopify && Shopify.routes && Shopify.routes.root) || '/';
    var cache = window.BPItemCache = window.BPItemCache || {};
    var T = function (k, o) { var s = L[k] || ''; for (var n in (o || {})) s = s.split('[' + n + ']').join(o[n]); return s; };
    var S = { q: '', by: 'all', cat: 'all', cost: 0, sort: 'rec', open: null, rows: null, msg: '', stars: 0, tags: [], market: [], rated: {}, signedIn: !!el.querySelector('[data-dc-customer]'), busy: false, view: 'a', io: null, sheet: null, back: '' };
    var mq = /[?&]q=([^&#]*)/.exec(location.search); if (mq) { try { S.q = decodeURIComponent(mq[1].replace(/\+/g, ' ')).slice(0, 80); } catch (e) {} }
    try { var vw = localStorage.getItem('bp-dc-view'); if (vw === 'b' || vw === 'd') S.view = vw; } catch (e) {}
    var D = null, PLANS = [], SIG = '';
    function money(c) { try { return new Intl.NumberFormat(lang, { style: 'currency', currency: (window.Shopify && Shopify.currency && Shopify.currency.active) || 'USD' }).format(c / 100); } catch (e) { return (c / 100).toFixed(2); } }
    function load(h) {
      if (!cache[h]) cache[h] = fetch(root + 'products/' + encodeURIComponent(h) + '?view=bp-item', { credentials: 'same-origin' }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).catch(function () { delete cache[h]; return null; });
      return cache[h];
    }
    function goalsOf(p) { return Array.isArray(p.goals) ? p.goals : []; }
    function slug(v) { return 'x-' + String(v).replace(/^attr:/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }

    /* ---- the goals a plan can be about: skin concerns, and the make-up, hair and body preferences ---- */
    function goalMap() {
      var m = {};
      (D.tax.concerns || []).forEach(function (k) { m[k.h] = { c: k.h, label: k.label, cat: 'skin', col: 5, i: k.i }; });
      (D.tax.prefs || []).forEach(function (sec) { (sec.groups || []).forEach(function (gr) {
        var cat = gr.k === 'hair' ? 'hair' : gr.k === 'body' ? 'body' : gr.k === 'finish' ? 'makeup' : '';
        if (cat) (gr.options || []).forEach(function (o) { m[slug(o.v)] = { c: slug(o.v), label: o.label, cat: cat, col: 9, i: o.i, pref: o.v }; });
      }); });
      return m;
    }
    /* ---- official plans: the best product per step for each goal, by the site's matching rules ---- */
    function official(G) {
      var pf = profile() || {}, types = D.tax.types || [], ti = function (t) { return types.indexOf(t); };
      var MK = ['Primer', 'Base makeup', 'Concealer & setting', 'Blush & cheek', 'Eye & brow makeup', 'Lip makeup'].map(ti), HAIR = ti('Hair care'), BODY = ti('Body care');
      var mix = function (t) { var x = 7; for (var k = 0; k < t.length; k++) x = (x * 31 + t.charCodeAt(k)) | 0; return x; };
      var list = [];        // every usable product once: handle, score for this profile, row
      Object.keys(D.p).forEach(function (h) {
        var r = D.p[h]; if (!r[3]) return;
        var e = window.BPProfile.evaluate(h); if (!e || e.alerts.length || e.level === 'allergen') return;
        list.push({ h: h, r: r, skin: !!e.cosmetic && e.level !== 'review', s: (e.level === 'great' ? 2 : e.level === 'good' ? 1 : 0) + (r[4] === 0 ? 0.5 : 0) + (pf.budget && r[3] <= pf.budget ? 0.5 : 0) });
      });
      var pick = function (ok, g, n) {          // the n best products that pass `ok`, those that match the goal first
        return list.filter(ok).map(function (c) { return { h: c.h, s: c.s + ((c.r[g.col] || []).indexOf(g.i) >= 0 ? 3 : 0), t: (c.r[g.col] || []).indexOf(g.i) >= 0 }; })
          .sort(function (a, b) { return b.s - a.s || mix(a.h) - mix(b.h); }).slice(0, n);
      };
      return Object.keys(G).map(function (c) {
        var g = G[c], hs = [];
        if (g.cat === 'skin') [0, 2, 3, 4].forEach(function (st) { var b = pick(function (x) { return x.skin && x.r[2] === st; }, g, 1)[0]; if (b && (b.t || st !== 2)) hs.push(b.h); });
        else if (g.cat === 'makeup') MK.forEach(function (t) { var b = t >= 0 && pick(function (x) { return x.r[1] === t; }, g, 1)[0]; if (b) hs.push(b.h); });
        else pick(function (x) { return x.r[1] === (g.cat === 'hair' ? HAIR : BODY); }, g, 3).forEach(function (b) { if (b.t) hs.push(b.h); });
        return { id: 'bp-' + c, c: c, k: 'official', by: '', hs: hs, w: g.cat === 'skin' ? 12 : 8, at: '' };
      }).filter(function (p) { return p.hs.length >= (G[p.c].cat === 'skin' ? 3 : 2); });
    }
    function build() {
      var pf = profile() || {}, sig = JSON.stringify([pf.skin_type, pf.concerns, pf.avoid, pf.groups, pf.budget, pf.types, S.market.length, S.market.map(function (m) { return m.id + m.j + m.rn + m.rs; }).join()]);
      if (sig === SIG) return;
      SIG = sig;
      var G = goalMap(), stat = {}; S.market.forEach(function (m) { stat[m.id] = m; });
      var all = official(G).concat(S.market.filter(function (m) { return m.k !== 'official' && G[m.c]; }).map(function (m) {
        return { id: m.id, c: m.c, k: m.k, by: m.by, hs: (m.hs || []).filter(function (h) { return D.p[h]; }), w: m.w, at: m.at };
      }).filter(function (p) { return p.hs.length >= 2; }));
      var mine = (pf.concerns || []).concat((pf.types || []).map(slug));
      PLANS = all.map(function (p) {
        var g = G[p.c], st = stat[p.id] || {};
        p.label = g.label; p.cat = g.cat; p.cost = Math.round(p.hs.reduce(function (a, h) { return a + D.p[h][3]; }, 0) * 100);
        p.title = T(p.k === 'official' || !p.by ? 'title' : 'title_by', { goal: g.label, name: p.by });
        p.j = st.j || 0; p.rn = st.rn || 0; p.rs = st.rs || 0; p.tg = st.tg || [0, 0, 0];
        p.fit = mine.indexOf(p.c) >= 0;
        p.brands = p.hs.map(function (h) { return (D.tax.brands || [])[D.p[h][0]] || ''; }).join(' ');
        return p;
      });
    }
    function find(id) { return PLANS.filter(function (p) { return p.id === id; })[0] || null; }
    function creator(p) { return p.k === 'official' ? L.by_official : p.k === 'expert' ? T('by_expert', { name: p.by }) : p.k === 'brand' ? T('by_brand', { name: p.by }) : p.by ? T('by_member', { name: p.by }) : L.by_anon; }
    function joined(p) { return goalsOf(profile() || {}).filter(function (g) { return g.c === p.c; })[0] || null; }
    function isSaved(id) { return ((profile() || {}).saved || []).indexOf(id) >= 0; }
    function stars(p) { return p.rn ? '<span class="bp-dc__stars" aria-label="' + esc(T('rating_a', { n: (p.rs / p.rn).toFixed(1), c: p.rn })) + '">★ ' + (p.rs / p.rn).toFixed(1) + ' <small>(' + p.rn + ')</small></span>' : ''; }

    /* ---- browse ---- */
    function filtered() {
      var q = S.q.trim().toLowerCase();
      var out = PLANS.filter(function (p) {
        if (S.by === 'saved' ? !isSaved(p.id) : S.by !== 'all' && p.k !== S.by) return false;
        if (S.cat !== 'all' && p.cat !== S.cat) return false;
        if (S.cost && p.cost > S.cost * 100) return false;
        return !q || (p.title + ' ' + p.label + ' ' + creator(p) + ' ' + p.brands + ' ' + L['cat_' + p.cat]).toLowerCase().indexOf(q) >= 0;
      });
      var key = { rec: function (p) { return (p.fit ? 100 : 0) + (p.k === 'official' ? 5 : 0) + Math.min(20, p.j) + (p.rn ? p.rs / p.rn : 0); }, pop: function (p) { return p.j; }, top: function (p) { return p.rn ? p.rs / p.rn + Math.min(1, p.rn / 50) : 0; }, new: function (p) { return p.at ? Number(p.at.replace(/-/g, '')) : 0; }, cost: function (p) { return -p.cost; } }[S.sort];
      return out.map(function (p, i) { return [key(p), i, p]; }).sort(function (a, b) { return b[0] - a[0] || a[1] - b[1]; }).map(function (x) { return x[2]; });
    }
    /* ---- cards: three looks the visitor can switch between (S.view): a = shelf (default), b = poster, d = detailed.
       Every card is illustrated with the routine's own products (first three), tinted in its area's colour ---- */
    var ICON = { skin: '<path d="M12 3c3 4 6 7.2 6 11a6 6 0 01-12 0c0-3.8 3-7 6-11z"/>', hair: '<path d="M6 21c0-6 3-8 3-12S8 4 8 3M12 21c0-6 3-8 3-12s-1-5-1-6M18 21c0-5 2-7 2-10"/>',
      makeup: '<path d="M9 21h6V11H9zM10 11V7l4-3v7"/>', body: '<path d="M5 19c0-8 6-14 14-14 0 8-6 14-14 14zM5 19l7-7"/>' };
    function icon(cat) { return '<svg class="bp-dc__ico" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + (ICON[cat] || ICON.skin) + '</svg>'; }
    var IMG = {};                 // handle -> image url, once loaded
    function pic(h, cls, big) { var u = IMG[h]; return '<img class="' + cls + '" data-dc-img="' + esc(h) + '"' + (big ? ' data-big' : '') + (u ? ' src="' + esc(big ? u.replace(/width=\d+/, 'width=480') : u) + '"' : '') + ' alt="" loading="lazy">'; }
    function steps(p) {           // what the routine involves, in a few words
      var seen = [], out = [];
      if (p.cat === 'skin') p.hs.map(function (h) { return D.p[h][2]; }).sort().forEach(function (i) { if (seen.indexOf(i) < 0) { seen.push(i); out.push(String(L['step_' + (i + 1)] || '').replace(/^[^·]*·\s*/, '')); } });
      else if (p.cat === 'makeup') { var MK = ['Primer', 'Base makeup', 'Concealer & setting', 'Blush & cheek', 'Eye & brow makeup', 'Lip makeup'], ty = D.tax.types || [];
        p.hs.forEach(function (h) { var i = MK.indexOf(ty[D.p[h][1]]); if (i >= 0 && seen.indexOf(i) < 0) { seen.push(i); out.push(L.mk[i]); } }); }
      else { p.hs.forEach(function (h) { var b = (D.tax.brands || [])[D.p[h][0]]; if (b && out.indexOf(b) < 0) out.push(b); }); return out.length ? T('with', { b: out.join(', ') }) : ''; }
      return out.filter(Boolean).join(' · ');
    }
    function card(p) {
      var mineG = joined(p), v = S.view, sv = isSaved(p.id), soc = stars(p) + (p.j ? '<span>' + esc(T(p.j === 1 ? 'joined_1' : 'joined_n', { n: p.j })) + '</span>' : '');
      var tags = '<span class="bp-dc__tags"><span class="bp-pl__tag">' + esc(creator(p)) + '</span>' + (mineG ? '<span class="bp-pl__tag bp-dc__tag--on">' + esc(L.in_my) + '</span>' : p.fit ? '<span class="bp-pl__tag bp-dc__tag--fit">' + esc(L.fits) + '</span>' : '') + '</span>';
      var chip = '<span class="bp-dc__chip">' + icon(p.cat) + esc(L['cat_' + p.cat]) + '</span>', meta = '<span class="bp-dc__meta">' + esc(T('meta', { n: p.hs.length, price: money(p.cost), w: p.w })) + '</span>';
      var three = p.hs.slice(0, 3), more = p.hs.length > 3 ? '+' + (p.hs.length - 3) : '', inner;
      if (v === 'b') inner = '<span class="bp-dc__cover">' + chip + pic(p.hs[0], 'bp-dc__hero', true) + '<span class="bp-dc__scrim"><span class="bp-dc__by">' + esc(creator(p)) + (mineG ? ' · ' + esc(L.in_my) : p.fit ? ' · ' + esc(L.fits) : '') + '</span><strong>' + esc(p.title) + '</strong>' + meta + '<span class="bp-dc__social">' + soc + '</span></span></span>';
      else if (v === 'd') inner = '<span class="bp-dc__band">' + chip + '<span class="bp-dc__dots">' + three.map(function (h) { return '<span class="bp-dc__dot">' + pic(h, '') + '</span>'; }).join('') + (more ? '<span class="bp-dc__dot bp-dc__dot--n">' + more + '</span>' : '') + '</span></span>' +
        '<span class="bp-dc__txt">' + tags + '<strong>' + esc(p.title) + '</strong><span class="bp-dc__steps">' + esc(steps(p)) + '</span>' + meta + '<span class="bp-dc__social">' + soc + '</span></span>';
      else inner = '<span class="bp-dc__cover">' + chip + '<span class="bp-dc__shelf">' + three.map(function (h) { return pic(h, ''); }).join('') + '</span></span>' +
        '<span class="bp-dc__txt">' + tags + '<strong>' + esc(p.title) + '</strong>' + meta + '<span class="bp-dc__social">' + soc + '</span></span>';
      return '<div class="bp-dc__c bp-dc__c--' + v + ' bp-dc__c--' + p.cat + '"><button type="button" class="bp-dc__card" data-dc-open="' + esc(p.id) + '" data-k="c-' + esc(p.id) + '">' + inner + '</button>' +
        '<button type="button" class="bp-dc__fav" data-dc-fav="' + esc(p.id) + '" data-k="fav-' + esc(p.id) + '" aria-pressed="' + sv + '" aria-label="' + esc((sv ? L.saved : L.save) + ': ' + p.title) + '"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 017-2.6A4 4 0 0119 10c0 5.6-7 10-7 10z" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg></button></div>';
    }
    function row(title, list, sub) { return list.length ? '<section class="bp-dc__row"><div class="bp-pl__prodh"><h2>' + esc(title) + '</h2><span>' + list.length + '</span></div>' + (sub ? '<p class="bp-pl__p">' + esc(sub) + '</p>' : '') + '<div class="bp-dc__grid bp-dc__grid--' + S.view + '">' + list.map(card).join('') + '</div></section>' : ''; }
    function views() { return '<label class="bp-dc__sel bp-dc__sel--view"><span>' + esc(L.v_label) + '</span><select data-dc-view data-k="view">' + ['a', 'b', 'd'].map(function (k) { return '<option value="' + k + '"' + (S.view === k ? ' selected' : '') + '>' + esc(L['v_' + k]) + '</option>'; }).join('') + '</select></label>'; }
    function hydrate() {          // fill in product photos as cards come into view
      var imgs = [].filter.call(body.querySelectorAll('img[data-dc-img]'), function (i) { return !i.getAttribute('src'); });
      if (!imgs.length) return;
      var fill = function (img) { var h = img.getAttribute('data-dc-img'); load(h).then(function (it) {
        var u = it && it.image; if (!u) { img.classList.add('is-none'); return; } IMG[h] = u;
        [].forEach.call(body.querySelectorAll('img[data-dc-img="' + h.replace(/"/g, '') + '"]'), function (x) { if (!x.getAttribute('src')) x.src = x.hasAttribute('data-big') ? u.replace(/width=\d+/, 'width=480') : u; });
      }); };
      if (!('IntersectionObserver' in window)) return imgs.forEach(fill);
      if (S.io) S.io.disconnect();
      S.io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { S.io.unobserve(e.target); fill(e.target); } }); }, { rootMargin: '400px' });
      imgs.forEach(function (i) { S.io.observe(i); });
    }
    function chips(name, cur, opts) { return '<div class="bp-pl__chips bp-dc__chips" role="group" aria-label="' + esc(L['f_' + name]) + '">' + opts.map(function (o) { return '<button type="button" data-dc-f="' + name + '" data-v="' + esc(o[0]) + '" data-k="f-' + name + '-' + esc(o[0]) + '" aria-pressed="' + (String(cur) === String(o[0])) + '">' + esc(o[1]) + '</button>'; }).join('') + '</div>'; }
    /* ---- phones: a title line with search and card-style icons, category tabs, and one slim line with the count, Sort and Filter.
       Sort, Filter, Search and Card style open a bottom sheet (S.sheet). Desktop keeps the full bar (.bp-dc__desk) ---- */
    var SORTS = ['rec', 'pop', 'top', 'new', 'cost'], COSTS = [0, 50, 100, 150], BYS = ['all', 'official', 'expert', 'brand', 'community', 'saved'];
    function ico(d, n) { return '<svg width="' + (n || 22) + '" height="' + (n || 22) + '" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + d + '</svg>'; }
    var IC = { clock: '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>', search: '<circle cx="11" cy="11" r="7"/><path d="M16.5 16.5L21 21"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>', sort: '<path d="M7 4v16M3 16l4 4 4-4M17 20V4M13 8l4-4 4 4"/>',
      filter: '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
      a: '<rect x="4" y="4" width="16" height="9" rx="2"/><path d="M4 17h16M4 20h10"/>', b: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M5 15h14"/>', d: '<rect x="4" y="4" width="16" height="6" rx="2"/><circle cx="8" cy="13" r="2"/><circle cx="13" cy="13" r="2"/><path d="M4 18h16"/>' };
    function costName(n) { return n ? T('cost_under', { price: money(n * 100).replace(/[.,]00$/, '') }) : L.cost_any; }
    function byName(k) { return k === 'all' ? L.by_all : L['k_' + k]; }
    function nOf(n) { return T(n === 1 ? 'm_n1' : 'm_nn', { n: n }); }
    function mobHtml(list) {
      var nf = (S.cost ? 1 : 0) + (S.by !== 'all' ? 1 : 0);
      return '<div class="bp-dc__mob"><div class="bp-dc__mhead"><p class="bp-dc__mtitle" aria-hidden="true">' + esc(L.m_title) + '</p>' +
        '<button type="button" class="bp-dc__ibtn" data-dc-sheet="search" data-k="m-search" aria-label="' + esc(L.m_search) + '">' + ico(IC.search) + '</button>' +
        '<button type="button" class="bp-dc__ibtn" data-dc-sheet="view" data-k="m-view" aria-label="' + esc(L.v_label + ': ' + L['v_' + S.view]) + '">' + ico(IC[S.view]) + '</button></div>' +
        (S.q.trim() ? '<p class="bp-dc__mq"><span>' + esc(L.m_for) + '</span> <b>“' + esc(S.q.trim()) + '”</b><button type="button" class="bp-dc__ibtn bp-dc__ibtn--s" data-dc-clearq data-k="m-clearq" aria-label="' + esc(L.m_clearq) + '">' + ico(IC.x, 16) + '</button></p>' : '') +
        '<div class="bp-dc__mbar"><div class="bp-dc__tabs" role="group" aria-label="' + esc(L.f_cat) + '">' + [['all', L.m_all], ['skin', L.cat_skin], ['makeup', L.cat_makeup], ['hair', L.cat_hair], ['body', L.cat_body]].map(function (o) {
          return '<button type="button" data-dc-f="cat" data-v="' + o[0] + '" data-k="mt-' + o[0] + '" aria-pressed="' + (S.cat === o[0]) + '">' + esc(o[1]) + '</button>'; }).join('') + '</div>' +
        '<div class="bp-dc__mline"><span class="bp-dc__mcount" role="status">' + esc(nOf(list.length)) + '</span>' +
        '<button type="button" class="bp-dc__tbtn" data-dc-sheet="sort" data-k="m-sort" aria-label="' + esc(L.f_sort + ': ' + L['s_' + S.sort]) + '">' + ico(IC.sort, 16) + '<span>' + esc(L['s_' + S.sort]) + '</span></button><span class="bp-dc__msep" aria-hidden="true"></span>' +
        '<button type="button" class="bp-dc__tbtn" data-dc-sheet="filter" data-k="m-filter" aria-label="' + esc(nf ? T('m_filter_a', { n: nf }) : L.m_filter) + '">' + ico(IC.filter, 16) + '<span>' + esc(L.m_filter) + '</span>' + (nf ? '<span class="bp-dc__badge">' + nf + '</span>' : '') + '</button></div></div></div>';
    }
    function radios(name, cur, opts) { return '<div class="bp-dc__radios" role="radiogroup">' + opts.map(function (o) { return '<button type="button" role="radio" data-dc-pick="' + name + '" data-v="' + esc(o[0]) + '" data-k="r-' + name + '-' + esc(o[0]) + '" aria-checked="' + (String(cur) === String(o[0])) + '"><span>' + esc(o[1]) + '</span><i aria-hidden="true"></i></button>'; }).join('') + '</div>'; }
    function pchips(name, cur, opts) { return '<div class="bp-pl__chips bp-pl__chips--wrap" role="group">' + opts.map(function (o) { return '<button type="button" data-dc-pick="' + name + '" data-v="' + esc(o[0]) + '" data-k="p-' + name + '-' + esc(o[0]) + '" aria-pressed="' + (String(cur) === String(o[0])) + '">' + esc(o[1]) + '</button>'; }).join('') + '</div>'; }
    /* ---- phones: full-screen routine search (S.sheet === 'search'). Before typing: recent searches, goals to solve,
       popular routines and creators; while typing: suggestions, matching routines and creators; "Show N routines" ---- */
    var RKEY = 'bp-dc-recent';
    function recent() { try { return JSON.parse(localStorage.getItem(RKEY)) || []; } catch (e) { return []; } }
    function remember(q) { q = String(q || '').trim(); if (!q) return; var r = recent().filter(function (x) { return x.toLowerCase() !== q.toLowerCase(); }); r.unshift(q); try { localStorage.setItem(RKEY, JSON.stringify(r.slice(0, 4))); } catch (e) {} }
    function markq(t, q) { var s = String(t), i = q ? s.toLowerCase().indexOf(q.toLowerCase()) : -1; return i < 0 ? esc(s) : esc(s.slice(0, i)) + '<mark>' + esc(s.slice(i, i + q.length)) + '</mark>' + esc(s.slice(i + q.length)); }
    function byName(p) { return p.k === 'official' || !p.by ? 'beauty plan' : p.by; }
    function srow(p, q) {
      var g = joined(p);
      return '<button type="button" class="bp-dc__srow bp-dc__c--' + p.cat + '" data-dc-open="' + esc(p.id) + '" data-k="s-' + esc(p.id) + '"><span class="bp-dc__sthumb">' + pic(p.hs[0], '') + '</span><span class="bp-dc__stx"><b>' + markq(p.title, q) + '</b>' +
        '<small>' + esc(byName(p) + ' · ' + L['cat_' + p.cat]) + '</small><small>' + esc(T('meta', { n: p.hs.length, price: money(p.cost), w: p.w })) + (g ? ' <span class="bp-dc__sbadge bp-dc__sbadge--on">' + esc(L.in_my) + '</span>' : p.fit ? ' <span class="bp-dc__sbadge">' + esc(L.sp_fit) + '</span>' : '') + '</small></span></button>';
    }
    function ssec(t, inner, right) { return '<section class="bp-dc__ssec"><div class="bp-dc__ssech"><h3>' + esc(t) + '</h3>' + (right || '') + '</div>' + inner + '</section>'; }
    function creators() {
      var seen = {}, out = [];
      PLANS.filter(function (p) { return S.cat === 'all' || p.cat === S.cat; }).forEach(function (p) { var n = byName(p); if (seen[n]) return; seen[n] = 1; var kd = p.k === 'official' ? L.k_official : L['k_' + p.k] || ''; out.push([n, kd.toLowerCase() === n.toLowerCase() ? '' : kd]); });
      return out;
    }
    function mix(arr) {          // keep the order inside each area, but take the areas in turn so every area shows up
      var by = {}, cats = ['skin', 'makeup', 'hair', 'body'], out = [], any = true;
      arr.forEach(function (x) { (by[x.cat] = by[x.cat] || []).push(x); });
      for (var i = 0; any; i++) { any = false; cats.forEach(function (c) { if (by[c] && by[c][i]) { out.push(by[c][i]); any = true; } }); }
      return out;
    }
    function searchHtml(list) {
      var q = S.q.trim(), h = '';
      if (!q) {
        var r = recent();
        if (r.length) h += ssec(L.sp_recent, '<ul class="bp-dc__slist">' + r.map(function (t, i) { return '<li><button type="button" class="bp-dc__sline" data-dc-sq="' + esc(t) + '" data-k="sr-' + i + '">' + ico(IC.clock, 18) + '<span>' + esc(t) + '</span></button></li>'; }).join('') + '</ul>', '<button type="button" class="bp-pl__link" data-dc-srclear data-k="sr-clear">' + esc(L.m_clear) + '</button>');
        var gs = {}, goals = [];
        var inArea = PLANS.filter(function (p) { return S.cat === 'all' || p.cat === S.cat; });
        inArea.forEach(function (p) { if (!gs[p.c]) { gs[p.c] = { c: p.c, label: p.label, cat: p.cat, fit: p.fit, j: 0 }; goals.push(gs[p.c]); } gs[p.c].j += p.j; gs[p.c].fit = gs[p.c].fit || p.fit; });
        goals.sort(function (a, b) { return (b.fit ? 1 : 0) - (a.fit ? 1 : 0) || b.j - a.j; });
        if (S.cat === 'all') goals = mix(goals);
        h += ssec(L.sp_solve, '<div class="bp-dc__stiles">' + goals.slice(0, S.cat === 'all' ? 6 : 8).map(function (g) { return '<button type="button" class="bp-dc__stile bp-dc__c--' + g.cat + '" data-dc-sq="' + esc(g.label) + '" data-k="st-' + esc(g.c) + '"><b>' + esc(g.label) + '</b><small>' + esc(L['cat_' + g.cat]) + '</small></button>'; }).join('') + '</div>');
        var pop = (S.cat === 'all' ? mix : function (x) { return x; })(inArea.slice().sort(function (a, b) { return (b.fit ? 1 : 0) - (a.fit ? 1 : 0) || b.j - a.j; })).slice(0, 3);
        h += ssec(L.sp_popular, pop.map(function (p) { return srow(p, ''); }).join(''));
        h += ssec(L.sp_creators, '<div class="bp-dc__schips">' + creators().map(function (c, i) { return '<button type="button" class="bp-dc__schip" data-dc-sq="' + esc(c[0]) + '" data-k="sc-' + i + '">' + esc(c[0]) + (c[1] ? '<small>' + esc(c[1]) + '</small>' : '') + '</button>'; }).join('') + '</div>');
        return h;
      }
      var ql = q.toLowerCase(), terms = [], add = function (t) { if (t && t.toLowerCase() !== ql && t.toLowerCase().indexOf(ql) >= 0 && terms.indexOf(t) < 0) terms.push(t); };
      PLANS.forEach(function (p) { add(p.label); add(byName(p)); });
      PLANS.forEach(function (p) { p.hs.forEach(function (x) { add((D.tax.brands || [])[D.p[x][0]]); }); });
      if (terms.length) h += '<ul class="bp-dc__slist">' + terms.slice(0, 4).map(function (t, i) { return '<li><button type="button" class="bp-dc__sline" data-dc-sq="' + esc(t) + '" data-k="sg-' + i + '">' + ico(IC.search, 18) + '<span>' + markq(t, q) + '</span></button></li>'; }).join('') + '</ul>';
      if (list.length) h += ssec(L.sp_routines, list.slice(0, 8).map(function (p) { return srow(p, q); }).join(''), '<span class="bp-dc__scount">' + list.length + '</span>');
      var cs = creators().filter(function (c) { return (c[0] + ' ' + c[1]).toLowerCase().indexOf(ql) >= 0; });
      if (cs.length) h += ssec(L.sp_creators, '<div class="bp-dc__schips">' + cs.map(function (c, i) { return '<button type="button" class="bp-dc__schip" data-dc-sq="' + esc(c[0]) + '" data-k="scq-' + i + '">' + markq(c[0], q) + (c[1] ? '<small>' + esc(c[1]) + '</small>' : '') + '</button>'; }).join('') + '</div>');
      if (!list.length) h += '<div class="bp-dc__snone"><strong>' + esc(T('sp_none', { q: q })) + '</strong><p>' + esc(L.sp_none_x) + '</p></div>';
      return h;
    }
    function searchPanel(list) {
      var q = S.q.trim();
      return '<div class="bp-dc__sp" role="dialog" aria-modal="true" aria-label="' + esc(L.m_search) + '"><div class="bp-dc__sphead"><button type="button" class="bp-dc__ibtn" data-dc-close data-k="sh-close" aria-label="' + esc(L.m_close) + '">' + ico('<path d="M15 5l-7 7 7 7"/>', 22) + '</button>' +
        '<label class="bp-dc__spfield"><span class="visually-hidden">' + esc(L.search) + '</span>' + ico(IC.search, 18) + '<input type="search" placeholder="' + esc(L.sp_ph) + '" value="' + esc(S.q) + '" data-dc-q data-k="mq" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">' +
        (q ? '<button type="button" class="bp-dc__ibtn bp-dc__ibtn--s" data-dc-clearq data-k="sp-clearq" aria-label="' + esc(L.m_clearq) + '">' + ico(IC.x, 18) + '</button>' : '') + '</label></div>' +
        '<div class="bp-dc__spcats" role="group" aria-label="' + esc(L.f_cat) + '">' + [['all', L.m_all], ['skin', L.cat_skin], ['makeup', L.cat_makeup], ['hair', L.cat_hair], ['body', L.cat_body]].map(function (o) { return '<button type="button" data-dc-f="cat" data-v="' + o[0] + '" data-k="sp-cat-' + o[0] + '" aria-pressed="' + (S.cat === o[0]) + '">' + esc(o[1]) + '</button>'; }).join('') + '</div>' +
        '<div class="bp-dc__spbody">' + searchHtml(list) + '</div>' +
        (q && list.length ? '<div class="bp-dc__spfoot"><button type="button" class="bp-pl__go" data-dc-close data-dc-keep data-k="sh-show">' + esc(T(list.length === 1 ? 'm_show1' : 'm_shown', { n: list.length })) + '</button></div>' : '') +
        '<p class="visually-hidden" role="status">' + (q ? esc(nOf(list.length)) : '') + '</p></div>';
    }
    function sheetHtml(list) {
      var k = S.sheet; if (!k) return '';
      if (k === 'search') return searchPanel(list);
      var t = { search: L.m_search, sort: L.f_sort, filter: L.m_filter, view: L.v_label }[k], inner = '', foot = '';
      if (k === 'search') { inner = '<label class="bp-dc__msearch"><span class="visually-hidden">' + esc(L.search) + '</span>' + ico(IC.search, 18) + '<input type="search" placeholder="' + esc(L.search) + '" value="' + esc(S.q) + '" data-dc-q data-k="mq" autocomplete="off" enterkeyhint="search"></label>'; foot = 'show'; }
      if (k === 'sort') inner = radios('sort', S.sort, SORTS.map(function (x) { return [x, L['s_' + x]]; }));
      if (k === 'filter') { inner = '<h3 class="bp-dc__sh3">' + esc(L.f_cost) + '</h3>' + pchips('cost', S.cost, COSTS.map(function (n) { return [n, costName(n)]; })) + '<h3 class="bp-dc__sh3">' + esc(L.f_by) + '</h3>' + pchips('by', S.by, BYS.map(function (x) { return [x, byName(x)]; })); foot = 'both'; }
      if (k === 'view') inner = '<div class="bp-dc__vtiles" role="radiogroup">' + ['a', 'b', 'd'].map(function (x) { return '<button type="button" role="radio" data-dc-pick="view" data-v="' + x + '" data-k="r-view-' + x + '" aria-checked="' + (S.view === x) + '">' + ico(IC[x], 26) + '<span>' + esc(L['v_' + x]) + '</span></button>'; }).join('') + '</div>';
      return '<div class="bp-dc__scrim2" data-dc-close></div><div class="bp-dc__sheet" role="dialog" aria-modal="true" aria-labelledby="bp-dc-sh"><div class="bp-dc__shead"><h2 id="bp-dc-sh">' + esc(t) + '</h2><button type="button" class="bp-dc__ibtn" data-dc-close data-k="sh-close" aria-label="' + esc(L.m_close) + '">' + ico(IC.x) + '</button></div>' +
        '<div class="bp-dc__sbody">' + inner + '</div>' + (foot ? '<div class="bp-dc__sfoot">' + (foot === 'both' ? '<button type="button" class="bp-pl__link" data-dc-clearf data-k="sh-clear">' + esc(L.m_clear) + '</button>' : '') + '<button type="button" class="bp-pl__go" data-dc-close data-k="sh-show">' + esc(T(list.length === 1 ? 'm_show1' : 'm_shown', { n: list.length })) + '</button></div>' : '') + '</div>';
    }
    function browseHtml() {
      var pf = profile() || {}, list = filtered(), plain = !S.q.trim() && S.by === 'all' && S.cat === 'all' && !S.cost && S.sort === 'rec';
      var h = mobHtml(list) + '<div class="bp-dc__desk"><div class="bp-dc__bar"><label class="bp-dc__search"><span class="visually-hidden">' + esc(L.search) + '</span><input class="bp-pl__input" type="search" placeholder="' + esc(L.search) + '" value="' + esc(S.q) + '" data-dc-q data-k="q" autocomplete="off"></label>' +
        '<label class="bp-dc__sel"><span>' + esc(L.f_sort) + '</span><select data-dc-sort data-k="sort">' + ['rec', 'pop', 'top', 'new', 'cost'].map(function (k) { return '<option value="' + k + '"' + (S.sort === k ? ' selected' : '') + '>' + esc(L['s_' + k]) + '</option>'; }).join('') + '</select></label>' +
        '<label class="bp-dc__sel"><span>' + esc(L.f_cost) + '</span><select data-dc-cost data-k="cost">' + [0, 50, 100, 150].map(function (n) { return '<option value="' + n + '"' + (S.cost === n ? ' selected' : '') + '>' + esc(n ? T('cost_under', { price: money(n * 100).replace(/[.,]00$/, '') }) : L.cost_any) + '</option>'; }).join('') + '</select></label>' + views() + '</div>' +
        chips('cat', S.cat, [['all', L.cat_all], ['skin', L.cat_skin], ['makeup', L.cat_makeup], ['hair', L.cat_hair], ['body', L.cat_body]]) +
        chips('by', S.by, [['all', L.by_all], ['official', L.k_official], ['expert', L.k_expert], ['brand', L.k_brand], ['community', L.k_community], ['saved', L.k_saved]]) + '</div>';
      if (plain) {
        var rec = list.filter(function (p) { return p.fit && !joined(p); }).slice(0, 4), trend = PLANS.filter(function (p) { return p.j > 0; }).sort(function (a, b) { return b.j - a.j; }).slice(0, 4);
        var fresh = PLANS.filter(function (p) { return p.k !== 'official' && p.at; }).sort(function (a, b) { return a.at < b.at ? 1 : -1; }).slice(0, 4);
        h += (rec.length ? row(L.r_rec, rec, L.r_rec_x) : '<div class="bp-pl__card bp-dc__hint"><p class="bp-pl__p"><b>' + esc(L.r_profile) + '</b></p><p class="bp-pl__p">' + esc(L.r_profile_x) + '</p><a class="bp-pl__btn bp-pl__btn--a" href="' + esc(L.profile_url) + '">' + esc(L.r_profile_go) + '</a></div>') +
          row(L.r_trend, trend) + row(L.r_new, fresh) + row(L.r_feat, PLANS.filter(function (p) { return p.k === 'official'; }).slice(0, 4), L.r_feat_x) + row(L.r_all, list);
      } else h += list.length ? row(T('r_found', { n: list.length }), list) : '<div class="bp-pl__card"><p class="bp-pl__p"><b>' + esc(S.by === 'expert' || S.by === 'brand' || S.by === 'community' ? L['none_' + S.by] : S.by === 'saved' ? L.none_saved : L.none) + '</b></p><button type="button" class="bp-pl__btn" data-dc-reset data-k="reset">' + esc(L.reset) + '</button></div>';
      h += sheetHtml(list);
      return h + '<div class="bp-pl__card bp-dc__pub"><p class="bp-pl__kick2">' + esc(L.pub_k) + '</p><p class="bp-pl__p"><b>' + esc(L.pub_h) + '</b></p><p class="bp-pl__p">' + esc(L.pub_x) + '</p><a class="bp-pl__btn bp-pl__btn--a" href="' + esc(L.plans_url) + '">' + esc(L.pub_go) + '</a></div>';
    }

    /* ---- one plan: what it is for, its products and schedule, what it costs, then Join ---- */
    function subOf(v) {           // the subscription closest to how long the product lasts
      var w = Number(v.weeks) || 0, best = null; (v.plans || []).forEach(function (pl) { var n = Number((/\d+/.exec(pl.name) || [0])[0]); if (!best || Math.abs(n - w) < Math.abs(best.n - w)) best = { n: n, pl: pl }; });
      return best ? best.pl : null;
    }
    function timeOf(pr) { return pr.step === 5 ? 'am' : pr.type === 'Sleeping mask' || pr.type === 'Cleansing oil & balm' || pr.step === 6 ? 'pm' : 'both'; }
    function openPlan(id, push) {
      var p = find(id); if (!p) return;
      S.open = id; S.rows = null; S.msg = ''; var r = S.rated[id]; S.stars = r ? r[0] : 0; S.tags = r ? (r[1] || []).slice() : [];
      if (push) { try { history.pushState({ plan: id }, '', location.pathname + '?plan=' + encodeURIComponent(id)); } catch (e) {} }
      render('back'); window.scrollTo(0, Math.max(0, el.getBoundingClientRect().top + window.pageYOffset - 120));
      Promise.all(p.hs.map(load)).then(function (ps) {
        if (S.open !== id) return;
        S.rows = ps.map(function (pr) { var v = pr && (pr.variants.filter(function (q) { return q.available; })[0] || pr.variants[0]); return pr && v ? { p: pr, v: v } : null; }).filter(Boolean);
        render();
      });
    }
    function planHtml(p) {
      var rows = S.rows, g = joined(p), full = goalsOf(profile() || {}).length >= 6, total = 0, sub = 0, subs = 0, month = 0;
      (rows || []).forEach(function (r) { var pl = subOf(r.v); total += r.v.price; sub += pl ? pl.price : r.v.price; if (pl) subs++; month += (pl ? pl.price : r.v.price) / ((Number(r.v.weeks) || 8) / 4.33); });
      var am = (rows || []).filter(function (r) { return timeOf(r.p) !== 'pm'; }).length, pm = (rows || []).filter(function (r) { return timeOf(r.p) !== 'am'; }).length;
      var act = g ? '<a class="bp-pl__go bp-pl__btn--a" href="' + esc(L.plans_url + '?tab=products&plan=' + encodeURIComponent(p.c)) + '" data-k="join">' + esc(L.open_mine) + '</a>' + (g.src && g.src.id === p.id ? '' : '<button type="button" class="bp-pl__btn" data-dc-join data-k="merge"' + (rows ? '' : ' disabled') + '>' + esc(T('merge', { goal: p.label })) + '</button>')
        : full ? '<p class="bp-pl__p"><b>' + esc(L.max) + '</b></p>' : '<button type="button" class="bp-pl__go" data-dc-join data-k="join"' + (rows ? '' : ' disabled') + '>' + esc(L.join) + '</button>';
      var mine = S.rated[p.id];
      return '<button type="button" class="bp-pl__link" data-dc-back data-k="back">← ' + esc(L.back) + '</button>' +
        '<div class="bp-pl__card bp-dc__head"><span class="bp-dc__tags"><span class="bp-pl__tag">' + esc(creator(p)) + '</span><span class="bp-pl__tag">' + esc(L['cat_' + p.cat]) + '</span></span><h1 class="bp-pl__wizh">' + esc(p.title) + '</h1>' +
        '<p class="bp-pl__p">' + esc(T(p.k === 'official' ? 'desc_official' : 'desc_shared', { goal: p.label.toLowerCase() })) + '</p>' +
        '<p class="bp-pl__left">' + esc(rows ? T('meta', { n: rows.length, price: money(total), w: p.w }) : L.loading) + '</p>' +
        '<p class="bp-dc__social">' + stars(p) + (p.j ? '<span>' + esc(T(p.j === 1 ? 'joined_1' : 'joined_n', { n: p.j })) + '</span>' : '') + '</p>' +
        '<div class="bp-pl__acts">' + act + '<button type="button" class="bp-pl__link" data-dc-save data-k="save" aria-pressed="' + isSaved(p.id) + '">' + esc(isSaved(p.id) ? L.saved : L.save) + '</button><button type="button" class="bp-pl__link" data-dc-share data-k="share">' + esc(L.share) + '</button></div>' +
        '<p class="bp-pl__status" role="status">' + esc(S.msg) + '</p><p class="bp-pl__meta">' + esc(g ? L.copy_have : L.copy_note) + '</p></div>' +
        '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.p_products) + '</h3><span>' + (rows ? rows.length : '') + '</span></div>' + (rows ? rows.map(function (r, i) {
          var pl = subOf(r.v), t = timeOf(r.p);
          return '<div class="bp-pl__steprow"><a class="bp-pl__step" href="' + esc(r.p.url) + '"><span class="bp-pl__num">' + (i + 1) + '</span>' + (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') +
            '<span class="bp-pl__st"><b>' + esc(r.p.title) + '</b><small>' + esc([L['step_' + r.p.step] || r.p.type || '', L['t_' + t] + ' · ' + (r.p.step === 6 ? L.twice : L.daily)].filter(Boolean).join(' · ')) + '</small>' +
            '<small>' + esc(pl ? T('sub_yes', { name: pl.name, price: money(pl.price) }) : L.sub_no) + '</small></span></a><strong class="bp-pl__price">' + esc(money(r.v.price)) + '</strong></div>'; }).join('') : '<p class="bp-pl__p">' + esc(L.loading) + '</p>') + '</div>' +
        (rows ? '<div class="bp-pl__cols"><div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.p_cost) + '</p><p class="bp-dc__big">' + esc(money(total)) + '</p><p class="bp-pl__p">' + esc(subs ? T('cost_sub', { price: money(sub), n: subs }) : L.cost_once) + '</p><p class="bp-pl__p">' + esc(T('cost_month', { price: money(Math.round(month)) })) + '</p></div>' +
          '<div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.p_sched) + '</p><p class="bp-pl__p"><b>' + esc(T('sched_am', { n: am })) + '</b></p><p class="bp-pl__p"><b>' + esc(T('sched_pm', { n: pm })) + '</b></p><p class="bp-pl__p">' + esc(T('sched_w', { w: p.w })) + '</p></div></div>' : '') +
        '<div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.p_join) + '</p><p class="bp-pl__p">' + esc(L.j1) + '</p><p class="bp-pl__p">' + esc(L.j2) + '</p><p class="bp-pl__p">' + esc(L.j3) + '</p></div>' +
        '<div class="bp-pl__card" data-dc-ratebox><div class="bp-pl__cardh"><h3>' + esc(L.p_rate) + '</h3><span>' + (p.rn ? esc(T('rating_a', { n: (p.rs / p.rn).toFixed(1), c: p.rn })) : '') + '</span></div>' +
        (p.rn ? '<p class="bp-dc__tagsum">' + [0, 1, 2].filter(function (i) { return p.tg[i]; }).map(function (i) { return '<span class="bp-pl__tag">' + esc(L.rtags[i]) + ' · ' + p.tg[i] + '</span>'; }).join('') + '</p>' : '<p class="bp-pl__p">' + esc(L.rate_none) + '</p>') +
        (S.signedIn ? '<p class="bp-pl__kick2">' + esc(mine ? L.rate_yours : L.rate_ask) + '</p><div class="bp-dc__starrow" role="group" aria-label="' + esc(L.rate_ask) + '">' + [1, 2, 3, 4, 5].map(function (n) { return '<button type="button" data-dc-star="' + n + '" data-k="star-' + n + '" aria-pressed="' + (S.stars >= n) + '" aria-label="' + esc(T('star_n', { n: n })) + '">★</button>'; }).join('') + '</div>' +
          '<div class="bp-pl__chips bp-pl__chips--wrap">' + L.rtags.map(function (t, i) { return '<button type="button" data-dc-rtag="' + i + '" data-k="rt-' + i + '" aria-pressed="' + (S.tags.indexOf(i) >= 0) + '">' + esc(t) + '</button>'; }).join('') + '</div>' +
          '<button type="button" class="bp-pl__btn" data-dc-rate data-k="rate"' + (S.stars && !S.busy ? '' : ' disabled') + '>' + esc(mine ? L.rate_update : L.rate_send) + '</button>'
          : '<a class="bp-pl__btn bp-pl__btn--a" href="' + esc(L.login_url) + '">' + esc(L.rate_login) + '</a>') + '<p class="bp-pl__meta">' + esc(L.rate_note) + '</p></div>';
    }
    /* ---- join: copy the plan into the customer's own plans. An existing plan for the same goal gets the products added ---- */
    function join(p) {
      var rows = S.rows || [], td = new Date(), iso = td.getFullYear() + '-' + ('0' + (td.getMonth() + 1)).slice(-2) + '-' + ('0' + td.getDate()).slice(-2), G = goalMap()[p.c];
      setProfile(function (pf) {
        var l = goalsOf(pf).slice(), has = l.some(function (g) { return g.c === p.c; });
        if (!has && l.length < 6) {
          var g = { c: p.c, w: p.w, d: iso, src: { id: p.id, k: p.k } }; if (p.by) g.src.by = p.by;
          if (G && G.pref) { pf.types = pf.types || []; if (pf.types.indexOf(G.pref) < 0) { pf.types.push(G.pref); g.a = 1; } } else if ((pf.concerns || []).indexOf(p.c) < 0) pf.concerns = (pf.concerns || []).concat(p.c);
          l.push(g); pf.goals = l; delete pf.goal; pf.past = (pf.past || []).filter(function (o) { return o.c !== p.c; });
        }
        pf.routine = Array.isArray(pf.routine) ? pf.routine : [];
        rows.forEach(function (r) {
          var ex = pf.routine.filter(function (x) { return x.h === r.p.handle; })[0];
          if (!ex) { if (pf.routine.length >= 30) return; ex = { h: r.p.handle, v: r.v.id, w: Number(r.v.weeks) || 0, q: 1, s: true, g: [] }; pf.routine.push(ex); }
          else if (!Array.isArray(ex.g)) ex.g = l.filter(function (g) { return g.c !== p.c; }).map(function (g) { return g.c; }).filter(function (c) { var k = goalMap()[c]; return k && (D.p[ex.h][k.col] || []).indexOf(k.i) >= 0; });
          if (ex.g.indexOf(p.c) < 0) ex.g.push(p.c);
        });
      });
      try { sessionStorage.setItem('bp-plan-joined', p.label); sessionStorage.setItem('bp-plan-tab', 'plan'); } catch (e) {}
      var go = function () { location.href = L.plans_url + '?tab=products&plan=' + encodeURIComponent(p.c); };
      if (!S.signedIn) return go();
      var done = false, end = function () { if (!done) { done = true; go(); } };
      post({ market: 'join', id: p.id }).then(end, end); setTimeout(end, 2500);
    }
    function toggleSave(id) { setProfile(function (pf) { var l = Array.isArray(pf.saved) ? pf.saved : [], i = l.indexOf(id); if (i >= 0) l.splice(i, 1); else l.push(id); pf.saved = l.slice(-60); }); }
    function post(b) { return fetch(API, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(b) }).then(function (r) { return r.json(); }); }
    function pull() {
      return fetch(API + '?market=1', { credentials: 'same-origin', headers: { Accept: 'application/json' } }).then(function (r) { return r.json(); }).then(function (j) {
        if (!j || !Array.isArray(j.plans)) return;
        S.market = j.plans; S.rated = j.rated || {}; if (j.signedIn) S.signedIn = true;
      }).catch(function () {});
    }
    function render(focusKey) {
      if (!D) { body.innerHTML = '<p class="bp-pl__p">' + esc(L.loading) + '</p>'; return; }
      build();
      var act = document.activeElement, key = focusKey || (act && el.contains(act) && act.getAttribute('data-k')) || '', pos = act && act.selectionStart;
      var p = S.open && find(S.open);
      if (S.open && !p) S.open = null;
      el.classList.toggle('is-plan', !!p);
      body.innerHTML = p ? planHtml(p) : browseHtml();
      if (!p) hydrate();
      document.documentElement.classList.toggle('bp-dc-lock', !p && !!S.sheet);
      var f = key && body.querySelector('[data-k="' + key.replace(/"/g, '') + '"]');
      if (f) { try { f.focus({ preventScroll: true }); if ((key === 'q' || key === 'mq') && pos != null) f.setSelectionRange(pos, pos); } catch (e) {} }
    }
    el.addEventListener('keydown', function (e) { if (e.key === 'Escape' && S.sheet) { e.preventDefault(); var bk = S.back; S.sheet = null; render(bk); } else if (e.key === 'Enter' && S.sheet === 'search' && e.target.matches && e.target.matches('[data-dc-q]')) { e.preventDefault(); remember(S.q); S.sheet = null; render('m-search'); } });
    el.addEventListener('input', function (e) { if (e.target.matches('[data-dc-q]')) { S.q = e.target.value; render(); } });
    el.addEventListener('change', function (e) {
      if (e.target.matches('[data-dc-sort]')) { S.sort = e.target.value; render(); }
      if (e.target.matches('[data-dc-cost]')) { S.cost = Number(e.target.value) || 0; render(); }
      if (e.target.matches('[data-dc-view]')) { S.view = /^[abd]$/.test(e.target.value) ? e.target.value : 'a'; try { localStorage.setItem('bp-dc-view', S.view); } catch (e2) {} render('view'); }
    });
    el.addEventListener('click', function (e) {
      var q = function (s) { return e.target.closest(s); }, b, p = S.open && find(S.open);
      if ((b = q('[data-dc-fav]'))) return toggleSave(b.dataset.dcFav);
      if ((b = q('[data-dc-sheet]'))) { S.sheet = b.dataset.dcSheet; S.back = b.getAttribute('data-k'); return render(S.sheet === 'search' ? 'mq' : 'sh-close'); }
      if ((b = q('[data-dc-sq]'))) { S.q = b.getAttribute('data-dc-sq'); remember(S.q); return render('mq'); }
      if (q('[data-dc-srclear]')) { try { localStorage.removeItem(RKEY); } catch (e4) {} return render('mq'); }
      if (q('[data-dc-close]')) { var bk = S.back; if (S.sheet === 'search') remember(S.q); S.sheet = null; return render(bk); }
      if (q('[data-dc-clearq]')) { S.q = ''; return render(S.sheet === 'search' ? 'mq' : 'm-search'); }
      if (q('[data-dc-clearf]')) { S.cost = 0; S.by = 'all'; return render('sh-clear'); }
      if ((b = q('[data-dc-pick]'))) {
        var nm = b.dataset.dcPick, v = b.dataset.v, bk2 = S.back;
        if (nm === 'cost') S.cost = Number(v) || 0; else if (nm === 'view') { S.view = /^[abd]$/.test(v) ? v : 'a'; try { localStorage.setItem('bp-dc-view', S.view); } catch (e3) {} } else S[nm] = v;
        if (nm === 'sort' || nm === 'view') { S.sheet = null; return render(bk2); }
        return render(b.getAttribute('data-k'));
      }
      if ((b = q('[data-dc-open]'))) { if (S.sheet === 'search') { remember(S.q); S.sheet = null; } return openPlan(b.dataset.dcOpen, true); }
      if (q('[data-dc-back]')) { var id = S.open; S.open = null; S.rows = null; try { history.pushState({}, '', location.pathname); } catch (e2) {} return render('c-' + id); }
      if ((b = q('[data-dc-f]'))) { S[b.dataset.dcF] = b.dataset.v; return render(); }
      if (q('[data-dc-reset]')) { S.q = ''; S.by = 'all'; S.cat = 'all'; S.cost = 0; S.sort = 'rec'; return render('q'); }
      if (!p) return;
      if (q('[data-dc-join]')) return join(p);
      if (q('[data-dc-save]')) return toggleSave(p.id);
      if (q('[data-dc-share]')) {
        var url = location.origin + location.pathname + '?plan=' + encodeURIComponent(p.id);
        if (navigator.share) { navigator.share({ title: p.title, url: url }).catch(function () {}); return; }
        var ok = function () { S.msg = L.share_done; render(); }, no = function () { S.msg = url; render(); };
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(ok, no); else no();
        return;
      }
      if ((b = q('[data-dc-star]'))) { S.stars = Number(b.dataset.dcStar); return render(); }
      if ((b = q('[data-dc-rtag]'))) { var t = Number(b.dataset.dcRtag), i = S.tags.indexOf(t); if (i >= 0) S.tags.splice(i, 1); else S.tags.push(t); return render(); }
      if (q('[data-dc-rate]') && S.stars && !S.busy) {
        S.busy = true; render();
        post({ market: 'rate', id: p.id, stars: S.stars, tags: S.tags }).then(function (j) {
          S.busy = false;
          if (j && j.plan) { S.rated[p.id] = j.rated; S.market = S.market.filter(function (m) { return m.id !== j.plan.id; }).concat(j.plan); S.msg = L.rate_done; }
          else S.msg = j && j.signedIn === false ? L.rate_login : L.rate_fail;
          render();
        }).catch(function () { S.busy = false; S.msg = L.rate_fail; render(); });
      }
    });
    window.addEventListener('popstate', function () { var m = /[?&]plan=([a-z0-9-]+)/.exec(location.search); if (m && find(m[1])) openPlan(m[1], false); else { S.open = null; render(); } });
    document.addEventListener('bp:profile', function () { if (D) render(); });
    render();
    if (window.BPProfile && window.BPProfile.ready) Promise.all([window.BPProfile.ready(), pull()]).then(function (r) {
      D = r[0]; build();
      var m = /[?&]plan=([a-z0-9-]+)/.exec(location.search);
      if (m && find(m[1])) openPlan(m[1], false); else render();
    }).catch(function () { body.innerHTML = '<p class="bp-pl__p">' + esc(L.fail) + '</p>'; });
  }
  function boot() { [].forEach.call(document.querySelectorAll('[data-bp-discover]'), init); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  document.addEventListener('shopify:section:load', boot);
})();
