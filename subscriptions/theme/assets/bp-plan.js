/*
  beauty plan: "My beauty plan" page (sections/bp-plan-page.liquid, snippets/bp-my-plan.liquid). One page with a goal
  filter and three tabs; the product list and the goal cards themselves are drawn by assets/bp-subscribe.js (not used on this page)
  (snippets/bp-my-routine.liquid) and shown under Routine and Progress by assets/bp-plan.css.
    Today      next-up card, progress rings, running-low card, morning and evening checklists (each step opens the
               product behind it) and the guided step-by-step player
    Routine    the product list, missing steps and the cart button (bp-subscribe.js)
    Progress   results only: one card per goal (week, review date, review when due), the last 5 weeks of check-offs,
               streaks, and ready-made questions
               answered from the customer's own data (no AI model)
    Setup      for the goal selected in the filter: length, products, review reminder, order, pause, archive
  "Add a goal" opens four short steps (what, how long, products, start). Product lists come from window.BPGoals.
  The goal filter narrows all three: a product counts toward a goal when it targets that goal's concern or preference.
  Storage: part of My Beauty Profile (localStorage bp-beauty-profile, saved to the account by bp-profile-sync.js):
    day  { d: 'YYYY-MM-DD', a: [handles ticked this morning], p: [handles ticked this evening] }
    log  { 'YYYY-MM-DD': [morning done, morning steps, evening done, evening steps] }   last 120 days
    routine[].b   the day the customer started the pack they are using
    routine[].u   the day the customer said an ordered product arrived
  Locked products: a step can be ticked only once its product is unlocked. States, in this order:
    own      "I already own this" (routine[].o), "It arrived" (routine[].u), or a fulfilled order of the signed-in customer
    ordered  a paid, not yet fulfilled order (the list is printed by snippets/bp-my-plan.liquid into [data-plan-orders])
    cart     the product is in the cart (/cart.js)
    locked   everything else
  Locked steps are left out of the day's totals, so they never break a streak. A cancelled or refunded order is not
  in the printed list, so its product is locked again.
  Product data: /products/<handle>?view=bp-item (templates/product.bp-item.liquid). Copy: data-plan-labels.
*/
(function () {
  var KEY = 'bp-beauty-profile', root = (window.Shopify && Shopify.routes && Shopify.routes.root) || '/';
  var ORDER = { 'Cleansing oil & balm': 10, 'Cleanser': 12, 'Toner': 20, 'Toner pad': 21, 'Mist': 22, 'Essence': 25, 'Serum & ampoule': 30, 'Spot care': 32,
    'Eye care': 34, 'Lotion & emulsion': 40, 'Cream': 42, 'Face oil': 44, 'Lip care': 46, 'Sleeping mask': 48, 'Sunscreen': 50, 'Sun stick': 51, 'Sun cushion': 52 };
  function profile() { try { return JSON.parse(localStorage.getItem(KEY)) || null; } catch (e) { return null; } }
  function setProfile(fn) {
    var p = profile() || { v: 1 };
    fn(p);
    p.updated = new Date().toISOString().slice(0, 10);
    try { localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) {}
    document.dispatchEvent(new CustomEvent('bp:profile', { detail: p }));
  }
  function esc(s) { var d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML.replace(/"/g, '&quot;'); }
  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function fromIso(s) { var a = String(s).split('-'); return new Date(+a[0], a[1] - 1, +a[2]); }
  function addDays(d, n) { var x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() + n); return x; }
  function daysSince(s) { return Math.round((fromIso(iso(new Date())) - fromIso(s)) / 86400000); }
  function weeksOf(t) {
    var m = /(\d+)\s*(week|semana|month|mes|day|d[ií]a)/i.exec(t || ''); if (!m) return 0;
    var n = +m[1], u = m[2].charAt(0).toLowerCase();
    return u === 'w' || u === 's' ? n : u === 'm' ? n * 4 : Math.round(n / 7);
  }
  function goalsOf(p) { return Array.isArray(p.goals) ? p.goals : (p.goal ? [p.goal] : []); }
  function orderOf(p) { return p.step === 6 ? 60 : (ORDER[p.type] || p.step * 10 + 5); }
  function timeOf(r) {
    if (r.x.t === 'am' || r.x.t === 'pm' || r.x.t === 'both') return r.x.t;
    if (r.p.step === 5) return 'am';
    if (r.p.type === 'Sleeping mask' || r.p.type === 'Cleansing oil & balm' || r.p.step === 6) return 'pm';
    return 'both';
  }

  function init(el) {
    if (el.dataset.ready) return;
    el.dataset.ready = '1';
    var L = JSON.parse(el.querySelector('[data-plan-labels]').textContent), body = el.querySelector('[data-plan-body]');
    var lang = document.documentElement.lang || 'en', cache = window.BPItemCache = window.BPItemCache || {}, run = 0;
    var page = el.closest('[data-bp-plan-page]') || el.parentNode, tabsBox = page.querySelector('[data-plan-tabs]'), panel = page.querySelector('[data-plan-panel]');
    var mrBody = page.querySelector('[data-mr-body]'), headSub = el.querySelector('[data-plan-sub]');
    var S = { tab: 'today', rows: [], goal: 'all', open: null, sel: null, asked: [], play: null, msg: '', cart: {}, cartN: 0, sheet: null, cele: null, just: null }, TABS = ['today', 'routine', 'progress'];       // plus 'setup' while one goal is selected
    (function () {       // which tab to open: ?tab=, #routine / #progress, else the last one used
      var m = /[?&]tab=(today|routine|progress)/.exec(location.search), hs = location.hash.replace('#', '');
      try { S.tab = sessionStorage.getItem('bp-plan-tab') || 'today'; } catch (e) {}
      if (TABS.indexOf(S.tab) < 0) S.tab = 'today';
      if (hs === 'my-routine' || hs === 'routine') S.tab = 'routine';
      if (hs === 'progress' || hs === 'goals') S.tab = 'progress';
      if (m) S.tab = m[1];
    })();
    var T = function (k, o) { var s = L[k] || ''; for (var n in (o || {})) s = s.split('[' + n + ']').join(o[n]); return s; };
    var fmtDate = function (d, opt) { try { return d.toLocaleDateString(lang, opt || { day: 'numeric', month: 'short' }); } catch (e) { return iso(d); } };
    function load(h) {
      if (!cache[h]) cache[h] = (function get(n) {       // shared with the other bp- script on the page; a throttled request is retried, only a 404 means the product is gone
        return fetch(root + 'products/' + encodeURIComponent(h) + '?view=bp-item', { credentials: 'same-origin' }).then(function (r) { if (r.status === 404) return null; if (!r.ok) throw 0; return r.json(); })
          .catch(function () { if (n) return new Promise(function (ok) { setTimeout(ok, 1500); }).then(function () { return get(n - 1); }); delete cache[h]; return undefined; });
      })(2);
      return cache[h];
    }
    function refresh() {
      var p = profile() || {}, list = Array.isArray(p.routine) ? p.routine : [], mine = ++run;
      if (!list.length) { S.rows = []; S.play = null; render(); return; }
      Promise.all(list.map(function (x) { return load(x.h); })).then(function (prods) {
        if (mine !== run) return;
        var rows = [];
        list.forEach(function (x, i) {
          var pr = prods[i]; if (!pr) return;
          var v = pr.variants.filter(function (q) { return q.id === x.v; })[0] || pr.variants[0];
          if (v) rows.push({ x: x, p: pr, v: v, i: i });
        });
        rows.sort(function (a, b) { return orderOf(a.p) - orderOf(b.p) || a.i - b.i; });
        S.rows = rows; celebrate(); render();
      });
    }

    /* ---- goals: a product counts toward a goal when it targets that goal's skin concern or preference ---- */
    function goalKey(c) {
      var D = window.BPProfile && window.BPProfile._D, hit = null;
      if (!D || !D.tax) return null;
      if (D.tax.conBy && D.tax.conBy[c]) return { col: 5, i: D.tax.conBy[c].i };
      (D.tax.prefs || []).forEach(function (sec) { (sec.groups || []).forEach(function (gr) { (gr.options || []).forEach(function (o) {
        if ('x-' + String(o.v).replace(/^attr:/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') === c) hit = { col: 9, i: o.i }; }); }); });
      return hit;
    }
    function supports(h, c) {
      var D = window.BPProfile && window.BPProfile._D, k = goalKey(c), r = D && D.p && D.p[h];
      return !!(k && r && r[k.col] && r[k.col].indexOf(k.i) >= 0);
    }
    function activeGoals(pf) { return goalsOf(pf).filter(function (g) { return g.d && g.w; }); }
    function inGoal(r) { return S.goal === 'all' || supports(r.x.h, S.goal); }
    function goalsFor(pf, h) { return activeGoals(pf).filter(function (g) { return !g.p && !g.r && supports(h, g.c); }).map(function (g) { return goalLabel(g.c); }); }
    function weekOf(g) { var ds = Math.max(0, daysSince(g.d) - (g.p ? daysSince(g.p) : 0)); return { w: Math.min(g.w, Math.floor(ds / 7) + 1), pct: Math.min(100, ds * 100 / (g.w * 7)) }; }
    function topHtml(pf) {            // the goal list (it only selects a goal) and Add a goal
      var gl = activeGoals(pf);
      if (S.goal !== 'all' && !gl.some(function (g) { return g.c === S.goal; })) S.goal = 'all';
      var add = gl.length >= 6 ? '' : '<button type="button" class="bp-pl__addgoal" data-plan-goals-open data-k="goals-add" aria-pressed="' + !!S.wiz + '">' + esc(L.add_goal) + '</button>';
      if (!gl.length) return '<p class="bp-pl__p">' + esc(L.no_goals_p) + '</p><div class="bp-pl__chips bp-pl__goals">' + add + '</div>';
      return '<div class="bp-pl__chips bp-pl__goals" role="group" aria-label="' + esc(L.goal_filter) + '">' + [{ c: 'all' }].concat(gl).map(function (g) {
        return '<button type="button" data-plan-goal="' + esc(g.c) + '" data-k="g-' + esc(g.c) + '" aria-pressed="' + (!S.wiz && S.goal === g.c) + '">' + esc(g.c === 'all' ? L.all_goals : goalLabel(g.c) + (g.p ? ' ' + L.paused_tag : '')) + '</button>'; }).join('') + add + '</div>' +
        (gl.length >= 6 ? '<p class="bp-pl__p bp-pl__max">' + esc(L.max_goals) + '</p>' : '');
    }
    function goalStrip(pf) {          // on Today, for the goal chosen in the list: where it stands, and pause or resume
      var g = activeGoals(pf).filter(function (x) { return x.c === S.goal; })[0];
      if (!g) return '';
      var w = weekOf(g), txt = g.r ? L.g_reviewed : T(g.p ? 'g_paused' : 'g_week', { w: w.w, n: g.w });
      return '<div class="bp-pl__goalstrip"><div><strong>' + esc(goalLabel(g.c)) + '</strong><span>' + esc(txt) + '</span><div class="bp-pl__bar" role="img" aria-label="' + esc(txt) + '"><i style="width:' + Math.max(4, Math.round(w.pct)) + '%"></i></div></div>' +
        (g.r ? '' : '<button type="button" class="bp-pl__btn" data-plan-pause="' + esc(g.c) + '" data-k="pause">' + esc(g.p ? L.resume : L.pause) + '</button>') + '</div>';
    }
    /* ---- new goal: four short steps (what, how long, products, start), shown in the main column in place of the tabs ---- */
    function openWiz(from) {
      S.wiz = { step: 1, c: '', w: 12, item: null, groups: null, added: 0, from: from || '' };
      render();
      if (window.BPGoals) window.BPGoals.list().then(function (gr) { if (S.wiz) { S.wiz.groups = gr; render(); } });
    }
    function closeWiz() { var f = S.wiz && S.wiz.from; S.wiz = null; render(f); }
    function wizHtml(pf) {
      var W = S.wiz, used = {}, body2 = '', dis = '';
      goalsOf(pf).forEach(function (g) { used[g.c] = 1; });
      if (W.step === 1) {
        (W.groups || []).forEach(function (gr) {
          var items = gr.items.filter(function (k) { return !used[k.id]; });
          if (items.length) body2 += '<p class="bp-pl__kick2">' + esc(L['grp_' + gr.g] || gr.g) + '</p><div class="bp-pl__chips bp-pl__chips--wrap">' + items.map(function (k) {
            return '<button type="button" data-plan-wiz-c="' + esc(k.id) + '" data-k="wc-' + esc(k.id) + '" aria-pressed="' + (W.c === k.id) + '">' + esc(k.label) + '</button>'; }).join('') + '</div>';
        });
        if (!W.c) dis = ' disabled';
      } else if (W.step === 2) {
        body2 = '<div class="bp-pl__chips bp-pl__chips--wrap">' + [4, 8, 12, 16].map(function (n) { return '<button type="button" data-plan-wiz-w="' + n + '" data-k="ww-' + n + '" aria-pressed="' + (W.w === n) + '">' + esc(T('weeks', { n: n })) + '</button>'; }).join('') + '</div>';
      } else if (W.step === 3) {
        body2 = '<div class="bp-pl__picks" data-plan-picks="' + esc(W.c) + '"><p class="bp-pl__p">' + esc(L.no_picks) + '</p></div>';
      } else {
        body2 = '<div class="bp-pl__card"><strong>' + esc(W.item ? W.item.label : '') + '</strong><p class="bp-pl__p">' + esc(T('w_sum', { n: W.w, date: fmtDate(addDays(new Date(), W.w * 7), { day: 'numeric', month: 'long', year: 'numeric' }) })) + '</p>' +
          (W.added ? '<p class="bp-pl__p">' + esc(T('w_added', { n: W.added })) + '</p>' : '') + '</div>';
      }
      var bars = ''; for (var k = 1; k <= 4; k++) bars += '<i class="' + (k < W.step ? 'is-done' : k === W.step ? 'is-now' : '') + '"></i>';
      return '<div class="bp-pl__wiz" role="region" aria-label="' + esc(L.add_goal) + '" tabindex="-1" data-plan-wiz>' +
        '<div class="bp-pl__bars">' + bars + '</div><p class="bp-pl__kick2">' + esc(T('wiz_new', { i: W.step })) + '</p><h2 class="bp-pl__wizh">' + esc(L['w' + W.step + '_t']) + '</h2><p class="bp-pl__p">' + esc(L['w' + W.step + '_h']) + '</p>' +
        '<div class="bp-pl__wizbody">' + body2 + '</div><div class="bp-pl__wizfoot"><button type="button" class="bp-pl__btn" data-plan-wiz-back data-k="wiz-back">' + esc(W.step === 1 ? L.cancel : L.back) + '</button>' +
        '<button type="button" class="bp-pl__go" data-plan-wiz-next data-k="wiz-next"' + dis + '>' + esc(W.step === 4 ? L.start_goal : L.wnext) + '</button></div></div>';
    }
    function startGoal() {
      var W = S.wiz, it = W.item, t = iso(new Date());
      setProfile(function (p) {
        var l = goalsOf(p).slice();
        if (l.length >= 6 || l.some(function (g) { return g.c === W.c; })) return;
        var g = { c: W.c, w: W.w, d: t };
        if (it && it.pref) { p.types = p.types || []; if (p.types.indexOf(it.pref) < 0) { p.types.push(it.pref); g.a = 1; } }      // a hair, body or make-up goal joins the preferences
        else if ((p.concerns || []).indexOf(W.c) < 0) p.concerns = (p.concerns || []).concat(W.c);
        l.push(g); p.goals = l; delete p.goal;
        p.past = (p.past || []).filter(function (o) { return o.c !== W.c; });
      });
      S.goal = W.c; S.tab = 'progress'; S.wiz = null;
      document.dispatchEvent(new CustomEvent('bp:routine'));
    }
    /* ---- Setup tab of one goal: length, products, review reminder, order, pause, archive ---- */
    function setupHtml(pf) {
      var gl = activeGoals(pf), idx = -1;
      gl.forEach(function (x, i) { if (x.c === S.goal) idx = i; });
      var g = gl[idx]; if (!g) return '';
      var name = goalLabel(g.c), end = addDays(fromIso(g.d), g.w * 7 + (g.p ? Math.max(0, daysSince(g.p)) : 0)), endS = iso(end).replace(/-/g, ''), nextS = iso(addDays(end, 1)).replace(/-/g, '');
      var cal = 'https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + encodeURIComponent(T('cal_title', { goal: name })) + '&dates=' + endS + '/' + nextS + '&details=' + encodeURIComponent(location.origin + location.pathname + '?tab=progress');
      return '<div class="bp-pl__cols"><div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.su_len) + '</p><p class="bp-pl__p">' + esc(T('su_started', { n: g.w, date: fmtDate(fromIso(g.d), { day: 'numeric', month: 'short', year: 'numeric' }) })) + '</p>' +
        '<div class="bp-pl__chips bp-pl__chips--wrap">' + [4, 8, 12, 16].map(function (n) { return '<button type="button" data-plan-len="' + n + '" data-k="len-' + n + '" aria-pressed="' + (g.w === n) + '">' + esc(T('weeks', { n: n })) + '</button>'; }).join('') + '</div></div>' +
        '<div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.su_rev) + '</p><p class="bp-pl__p">' + esc(T('review_on', { date: fmtDate(end, { day: 'numeric', month: 'long', year: 'numeric' }) })) + '</p>' +
        '<a class="bp-pl__btn bp-pl__btn--a" href="' + esc(cal) + '" target="_blank" rel="noopener">' + esc(L.su_cal) + '</a></div></div>' +
        '<div class="bp-pl__card"><div class="bp-pl__picks" data-plan-picks="' + esc(g.c) + '"><p class="bp-pl__kick2">' + esc(L.su_prod) + '</p><p class="bp-pl__p">' + esc(L.no_picks) + '</p></div></div>' +
        '<div class="bp-pl__acts">' + (idx > 0 ? '<button type="button" class="bp-pl__link" data-plan-up="' + esc(g.c) + '" data-k="su-up">' + esc(L.move_up) + '</button>' : '') +
        (g.r ? '' : '<button type="button" class="bp-pl__link" data-plan-pause="' + esc(g.c) + '" data-k="su-pause">' + esc(g.p ? L.resume : L.pause) + '</button>') +
        '<button type="button" class="bp-pl__link" data-plan-archive="' + esc(g.c) + '" data-k="su-arch">' + esc(L.archive) + '</button></div>';
    }
    function setGoals(fn) {
      setProfile(function (p) { var l = goalsOf(p).slice(); fn(l, p); p.goals = l; delete p.goal; });
      document.dispatchEvent(new CustomEvent('bp:routine'));
    }
    function drawPicks() {            // the ranked products of the goal, drawn by bp-subscribe.js into our box
      var pb = page.querySelector('[data-plan-picks]');
      if (pb && window.BPGoals) window.BPGoals.picks(pb.getAttribute('data-plan-picks'), pb);
    }
    function trackHtml(pf, I) {       // results only: where each goal stands, and its review when the weeks are up
      var gl = activeGoals(pf).filter(function (g) { return S.goal === 'all' || g.c === S.goal; });
      if (!gl.length) return '<div class="bp-pl__empty"><h2>' + esc(L.no_goals_h) + '</h2><p class="bp-pl__p">' + esc(L.no_goals_p) + '</p><button type="button" class="bp-pl__go" data-plan-goals-open data-k="goals-add2">' + esc(L.add_goal) + '</button></div>';
      return '<div class="bp-pl__cols">' + gl.map(function (g) {
        var w = weekOf(g), due = w.pct >= 100, name = goalLabel(g.c), end = addDays(fromIso(g.d), g.w * 7 + (g.p ? Math.max(0, daysSince(g.p)) : 0));
        var st = g.r ? L['st_' + g.r] : g.p ? L.st_paused : due ? L.st_due : w.w < 2 ? L.st_new : L.st_on;
        var mine = I.am.concat(I.pm).filter(function (r) { return counted(r) && supports(r.x.h, g.c); }), done = 0;
        I.am.forEach(function (r) { if (counted(r) && supports(r.x.h, g.c) && I.day.a.indexOf(r.x.h) >= 0) done++; });
        I.pm.forEach(function (r) { if (counted(r) && supports(r.x.h, g.c) && I.day.p.indexOf(r.x.h) >= 0) done++; });
        var h = '<div class="bp-pl__card bp-pl__track"><div class="bp-pl__cardh"><h3>' + esc(name) + '</h3><span class="bp-pl__pill">' + esc(st) + '</span></div>' +
          '<p class="bp-pl__p">' + esc(T(g.p ? 'g_paused' : 'g_week', { w: w.w, n: g.w }) + ' · ' + T('review_on', { date: fmtDate(end, { day: 'numeric', month: 'short', year: 'numeric' }) })) + '</p>' +
          '<div class="bp-pl__bar" role="img" aria-label="' + Math.round(w.pct) + '%"><i style="width:' + Math.max(4, Math.round(w.pct)) + '%"></i></div>' +
          '<p class="bp-pl__p">' + esc(mine.length ? T('goal_today', { d: done, t: mine.length }) : L.goal_noprod) + '</p>';
        if (g.r) h += '<p class="bp-pl__p">' + esc(L['after_' + g.r]) + '</p>' + (g.r === 'same' ? '<button type="button" class="bp-pl__btn" data-plan-extend="' + esc(g.c) + '" data-k="ext-' + esc(g.c) + '">' + esc(L.extend) + '</button>' : '');
        else if (due && !g.p) h += '<p class="bp-pl__p"><b>' + esc(T('due_ask', { n: g.w })) + '</b></p><div class="bp-pl__acts">' + ['better', 'same', 'worse'].map(function (k) {
          return '<button type="button" class="bp-pl__btn" data-plan-review="' + k + '" data-c="' + esc(g.c) + '" data-k="rv-' + k + '-' + esc(g.c) + '">' + esc(L[k]) + '</button>'; }).join('') + '</div>';
        return h + '</div>'; }).join('') + '</div>';
    }
    function applyFilter() {          // the goal filter also narrows the Routine list drawn by bp-subscribe.js
      if (!mrBody) return;
      var pf = profile() || {}, list = Array.isArray(pf.routine) ? pf.routine : [], gl = goalsOf(pf);
      [].forEach.call(mrBody.querySelectorAll('.bp-mr__row[data-i]'), function (li) { var x = list[Number(li.dataset.i)], hide = !!(x && S.goal !== 'all' && !supports(x.h, S.goal)); if (li.hidden !== hide) li.hidden = hide; });
      var rowsAll = mrBody.querySelectorAll('.bp-mr__row[data-i]'), intro = tabsBox.querySelector('.bp-pl__intro');       // a goal with no product in the list: say so instead of showing an empty list
      if (intro && S.tab === 'routine') intro.textContent = S.goal !== 'all' && rowsAll.length && !mrBody.querySelector('.bp-mr__row[data-i]:not([hidden])') ? L.none_goal_routine : L.routine_intro;
    }

    /* ---- locked products: states, cart, what is new ---- */
    var OWNED = {}, LOCK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7.5 11V8a4.5 4.5 0 019 0v3" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"></path><rect x="5" y="11" width="14" height="10" rx="2.5" fill="currentColor"></rect></svg>';
    try { var od = document.querySelector('[data-plan-orders]'); if (od) JSON.parse(od.textContent).forEach(function (o) { if (OWNED[o[0]] !== 'f') OWNED[o[0]] = o[1]; }); } catch (e) {}
    function stateOf(r) { var x = r.x, o = OWNED[x.h]; return x.o || x.u || o === 'f' ? 'own' : o === 'p' ? 'ordered' : S.cart[x.h] ? 'cart' : 'locked'; }
    function unlocked(r) { return stateOf(r) === 'own'; }
    function rowOf(h) { return S.rows.filter(function (r) { return r.x.h === h; })[0]; }
    function money(c) { try { return new Intl.NumberFormat(lang, { style: 'currency', currency: (window.Shopify && Shopify.currency && Shopify.currency.active) || 'USD' }).format(c / 100); } catch (e) { return (c / 100).toFixed(2); } }
    function stepName(r) { return L['step_' + r.p.step] || L.step_9; }
    function loadCart() {
      return fetch(root + 'cart.js', { headers: { Accept: 'application/json' }, credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (c) {
        var m = {}; (c.items || []).forEach(function (it) { m[it.handle] = 1; });
        S.cart = m; S.cartN = c.item_count || 0; render();
      }).catch(function () {});
    }
    function unlockStats() {
      var o = { total: S.rows.length, own: 0, locked: [], cart: [], ordered: [] };
      S.rows.forEach(function (r) { var st = stateOf(r); if (st === 'own') o.own++; else o[st].push(r); });
      o.buy = o.locked.filter(function (r) { return r.v.available; });
      return o;
    }
    function celebrate() {         // a product seen unlocked for the first time gets one banner; the first visit only records what is there
      var own = S.rows.filter(unlocked).map(function (r) { return r.x.h; }), seen = null;
      try { seen = JSON.parse(localStorage.getItem('bp-plan-seen')); } catch (e) {}
      if (Array.isArray(seen)) {
        var fresh = own.filter(function (h) { return seen.indexOf(h) < 0; });
        if (fresh.length) {
          var r = rowOf(fresh[fresh.length - 1]), n = own.length, t = S.rows.length;
          S.just = r.x.h;
          S.cele = { t: n === t ? L.cele_full : n === 3 && t > 3 ? L.cele_trio : T('cele_step', { step: stepName(r) }), x: T('cele_text', { name: r.p.title }) + ' ' + (n === t ? L.cele_all : T('cele_left', { n: t - n })) };
        }
      }
      try { localStorage.setItem('bp-plan-seen', JSON.stringify(own)); } catch (e) {}
    }
    function buy(rows, btn) {       // add locked products to the cart, each with the refill plan chosen in the routine
      var items = rows.filter(function (r) { return r.v.available; }).map(function (r) {
        var x = r.x, it = { id: r.v.id, quantity: x.q || 1, properties: { _routine: '1' } };
        var pl = x.s ? r.v.plans.filter(function (q) { return weeksOf(q.name) === x.w; })[0] : null;
        if (pl) it.selling_plan = pl.id;
        return it;
      });
      if (!items.length) return;
      if (btn) btn.disabled = true;
      S.msg = L.adding; var st = page.querySelector('.bp-pl__status'); if (st) st.textContent = S.msg;
      fetch(root + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, credentials: 'same-origin', body: JSON.stringify({ items: items }) })
        .then(function (r) { if (!r.ok) throw 0; return r.json(); })
        .then(function () { S.msg = ''; S.sheet = null; document.dispatchEvent(new CustomEvent('cart:update', { bubbles: true })); return loadCart(); })
        .catch(function () { S.msg = L.error; render(); });
    }
    function actBtn(r, st, pre, short) {      // the one action a product that is not unlocked offers
      var h = esc(r.x.h);
      if (st === 'locked') return r.v.available ? '<button type="button" class="bp-pl__btn" data-plan-sheet="' + h + '" data-k="' + pre + 'a-' + h + '">' + esc(short ? L.a_unlock_s : T('a_unlock', { price: money(r.v.price * (r.x.q || 1)) })) + '</button>' : '<span class="bp-pl__meta">' + esc(L.sh_soldout) + '</span>';
      if (st === 'cart') return '<a class="bp-pl__btn bp-pl__btn--a" href="' + esc(root + 'cart') + '" data-k="' + pre + 'a-' + h + '">' + esc(L.a_incart) + '</a>';
      if (st === 'ordered') return '<button type="button" class="bp-pl__btn" data-plan-arrived="' + h + '" data-k="' + pre + 'a-' + h + '">' + esc(L.a_arrived) + '</button>';
      return '';
    }
    function thumb(r, cls) { return (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" width="64" height="64" loading="lazy">' : '<span class="bp-pl__noimg"></span>') + (unlocked(r) ? '' : '<span class="' + cls + '">' + LOCK + '</span>'); }
    function unlockHtml() {            // how much of the routine is unlocked, and the one-tap ways to finish it
      var u = unlockStats(); if (!u.total || u.own === u.total) return '';
      var left = u.locked.length + u.cart.length, sub = (u.ordered.length ? T('u_sub_way', { n: u.ordered.length }) + ' ' : '') + (left ? T('u_sub_left', { n: left }) : '');
      var sum = u.buy.reduce(function (a, r) { return a + r.v.price * (r.x.q || 1); }, 0);
      return '<div class="bp-pl__unlock"><div class="bp-pl__unlockrow"><span class="bp-pl__uring" style="--p:' + Math.round(u.own * 100 / u.total) + '" role="img" aria-label="' + esc(T('u_head', { n: u.own, t: u.total })) + '"><span>' + u.own + '/' + u.total + '</span></span>' +
        '<div><span class="bp-pl__kick">' + esc(L.u_kick) + '</span><strong>' + esc(T('u_head', { n: u.own, t: u.total })) + '</strong><span>' + esc(sub) + '</span></div></div>' +
        (u.buy.length ? '<button type="button" class="bp-pl__nextgo" data-plan-unlock-all data-k="u-all">' + esc(T(u.buy.length === 1 ? 'u_rest1' : 'u_rest', { n: u.buy.length, price: money(sum) })) + '</button>' : '') +
        (u.cart.length ? '<a class="bp-pl__ucart" href="' + esc(root + 'cart') + '" data-k="u-cart">' + esc(T('u_checkout', { n: u.cart.length })) + '</a>' : '') +
        '<p class="bp-pl__status" role="status">' + esc(S.sheet ? '' : S.msg) + '</p></div>';
    }
    function pathHtml() {              // the routine as a path: one stop per product, in order of use, ending at the full routine
      var rows = S.rows.filter(inGoal), u = unlockStats(), all = u.total && u.own === u.total;
      if (!rows.length) return '';
      return '<div class="bp-pl__card bp-pl__pathcard"><div class="bp-pl__cardh"><h3>' + esc(L.path_h) + '</h3><span>' + u.own + '/' + u.total + '</span></div><ol class="bp-pl__path">' + rows.map(function (r) {
        var st = stateOf(r), h = esc(r.x.h);
        return '<li class="bp-pl__stop is-' + st + (S.just === r.x.h ? ' is-new' : '') + '"><button type="button" class="bp-pl__node" data-plan-sheet="' + h + '" data-k="n-' + h + '" aria-label="' + esc(r.p.title + ': ' + L['st_' + st]) + '">' + thumb(r, 'bp-pl__lock') + '</button>' +
          '<div class="bp-pl__stopt"><span class="bp-pl__kick2">' + esc(stepName(r)) + '</span><b>' + esc(r.p.title) + '</b><div class="bp-pl__stopf"><span class="bp-pl__state"><i></i>' + esc(L['st_' + st]) + '</span>' + actBtn(r, st, 'n') + '</div></div></li>';
      }).join('') + '<li class="bp-pl__stop bp-pl__stop--goal' + (all ? ' is-own' : '') + '"><span class="bp-pl__node bp-pl__node--star" aria-hidden="true">\u2605</span><div class="bp-pl__stopt"><b>' + esc(L.full_h) + '</b><span class="bp-pl__p">' + esc(all ? L.full_done : T('full_left', { n: u.total - u.own })) + '</span></div></li></ol></div>';
    }
    function milestonesHtml(H) {
      var u = unlockStats(), list = [[L.ms_first, u.own >= 1]];
      if (u.total > 3) list.push([L.ms_trio, u.own >= 3]);
      list.push([L.ms_full, u.total > 0 && u.own === u.total], [L.ms_7, H.best >= 7], [L.ms_30, H.best >= 30]);
      return '<div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.ms_h) + '</p><ul class="bp-pl__badges">' + list.map(function (b) { return '<li class="' + (b[1] ? 'is-on' : '') + '"><span aria-hidden="true">' + (b[1] ? '\u2605' : '\u25cb') + '</span> ' + esc(b[0]) + '<span class="visually-hidden"> (' + esc(b[1] ? L.ms_done : L.ms_todo) + ')</span></li>'; }).join('') + '</ul></div>';
    }
    function celeHtml() {
      return S.cele ? '<div class="bp-pl__cele" role="status"><span class="bp-pl__celestar" aria-hidden="true">\u2605</span><div><strong>' + esc(S.cele.t) + '</strong><span>' + esc(S.cele.x) + '</span></div><button type="button" class="bp-pl__celeok" data-plan-cele data-k="cele">' + esc(L.ok) + '</button></div>' : '';
    }
    function sheetHtml(pf) {           // the product behind a stop or a locked step: why it is in the plan, what it unlocks, how to get it
      var r = rowOf(S.sheet); if (!r) return '';
      var st = stateOf(r), h = esc(r.x.h), t = timeOf(r), whys = goalsFor(pf, r.x.h).map(function (g) { return T('sh_target', { goal: g }); }), e = null;
      try { e = window.BPProfile && window.BPProfile._D && window.BPProfile.evaluate(r.x.h); } catch (x) {}
      if (e && L['why_' + e.level]) whys.push(L['why_' + e.level]);
      whys.push(T('why_step', { step: stepName(r) }));
      var main = st === 'locked' ? (r.v.available ? '<button type="button" class="bp-pl__nextgo" data-plan-buy="' + h + '" data-k="sh-buy">' + esc(T('sh_add', { price: money(r.v.price * (r.x.q || 1)) })) + '</button>' : '<p class="bp-pl__p">' + esc(L.sh_soldout) + '</p>')
        : st === 'cart' ? '<a class="bp-pl__go" href="' + esc(root + 'cart') + '" data-k="sh-buy">' + esc(T('u_checkout', { n: unlockStats().cart.length })) + '</a>'
        : st === 'ordered' ? '<p class="bp-pl__p">' + esc(L.sh_ordered) + '</p><button type="button" class="bp-pl__go" data-plan-arrived="' + h + '" data-k="sh-buy">' + esc(L.a_arrived) + '</button>'
        : '<p class="bp-pl__p">' + esc(L.sh_own) + '</p>';
      return '<div class="bp-pl__backdrop" data-plan-sheet-close></div><div class="bp-pl__sheet" role="dialog" aria-modal="true" aria-label="' + esc(r.p.title) + '" tabindex="-1" data-plan-sheetbox>' +
        '<div class="bp-pl__sheeth"><span class="bp-pl__kick2">' + esc(stepName(r)) + '</span><button type="button" class="bp-pl__link" data-plan-sheet-close data-k="sh-close">' + esc(L.close) + '</button></div>' +
        '<div class="bp-pl__sheetp is-' + st + '"><span class="bp-pl__sheetimg">' + thumb(r, 'bp-pl__lock') + '</span><div><b>' + esc(r.p.title) + '</b><span>' + esc([money(r.v.price * (r.x.q || 1)), r.v.pack].filter(Boolean).join(' \u00b7 ')) + '</span><span class="bp-pl__state"><i></i>' + esc(L['st_' + st]) + '</span></div></div>' +
        '<div class="bp-pl__sheetc"><p class="bp-pl__kick2">' + esc(L.sh_why) + '</p><ul>' + whys.map(function (w) { return '<li>' + esc(w) + '</li>'; }).join('') + '</ul></div>' +
        '<div class="bp-pl__sheetc"><p class="bp-pl__kick2">' + esc(L.sh_unlocks) + '</p><p class="bp-pl__p">' + esc(T('sh_unl_text', { step: stepName(r), when: L['when_' + t] })) + '</p></div>' +
        main + '<p class="bp-pl__status" role="status">' + esc(S.msg) + '</p>' +
        '<div class="bp-pl__acts">' + (st === 'locked' || st === 'cart' ? '<button type="button" class="bp-pl__link" data-plan-have="' + h + '" data-k="sh-have">' + esc(L.sh_have) + '</button>' : '') +
        '<a class="bp-pl__link" href="' + esc(r.p.url) + '">' + esc(L.sh_page) + '</a><button type="button" class="bp-pl__link" data-plan-tab="routine" data-k="sh-other">' + esc(L.sh_other) + '</button></div></div>';
    }

    /* ---- today ---- */
    function dayOf(p) {
      var t = iso(new Date()), d = p.day;
      return d && d.d === t ? { d: t, a: (d.a || []).slice(), p: (d.p || []).slice() } : { d: t, a: [], p: [] };
    }
    function listFor(time) { return S.rows.filter(function (r) { var t = timeOf(r); return t === 'both' || t === time; }); }
    function counted(r) { return r.p.step !== 6 && unlocked(r); }           // weekly care is optional on any given day; a locked step cannot be done yet
    function info(pf) {
      var d = dayOf(pf), am = listFor('am'), pm = listFor('pm'), n = function (l, arr) { return l.filter(function (r) { return counted(r) && arr.indexOf(r.x.h) >= 0; }).length; };
      var o = { day: d, am: am, pm: pm, amT: am.filter(counted).length, pmT: pm.filter(counted).length };
      o.amD = n(am, d.a); o.pmD = n(pm, d.p);
      return o;
    }
    function tick(time, h, on) {
      setProfile(function (p) {
        var d = dayOf(p), k = time === 'am' ? 'a' : 'p';
        d[k] = d[k].filter(function (x) { return x !== h; });
        if (on) d[k].push(h);
        p.day = d;
        var I = info(p);
        p.log = p.log && typeof p.log === 'object' ? p.log : {};
        p.log[d.d] = [I.amD, I.amT, I.pmD, I.pmT];
        var keys = Object.keys(p.log).sort();
        while (keys.length > 120) delete p.log[keys.shift()];
        if (on) (p.routine || []).forEach(function (x) { if (x.h === h && !x.b && !(x.o && x.d)) x.b = d.d; });   // first use starts the pack
      });
    }
    function logState(e) { if (!e) return 'miss'; var d = e[0] + e[2], t = e[1] + e[3]; return t && d >= t ? 'all' : d ? 'some' : 'miss'; }
    function history(pf) {       // streaks and counts over every tracked day
      var log = pf.log || {}, keys = Object.keys(log).sort(), o = { first: keys[0] || null, streak: 0, best: 0, full: 0, miss: [0, 0, 0, 0, 0, 0, 0], days: 0 };
      if (!o.first) return o;
      var t = iso(new Date()), runLen = 0;
      for (var d = fromIso(o.first); iso(d) <= t; d = addDays(d, 1)) {
        var k = iso(d), st = logState(log[k]);
        if (st === 'all') o.full++;
        if (st === 'miss') { if (k !== t) { runLen = 0; o.miss[d.getDay()]++; } } else runLen++;
        if (runLen > o.best) o.best = runLen;
        o.days++;
      }
      o.streak = runLen;
      return o;
    }
    function weekPct(pf) {
      var log = pf.log || {}, keys = Object.keys(log).sort(), sum = 0, n = 0, today = new Date();
      if (!keys.length) return 0;
      for (var i = 0; i < 7; i++) {
        var k = iso(addDays(today, -i)); if (k < keys[0]) break;
        var e = log[k]; n++;
        if (e && e[1] + e[3]) sum += Math.min(1, (e[0] + e[2]) / (e[1] + e[3]));
      }
      return n ? Math.round(sum * 100 / n) : 0;
    }
    function goalLabel(c) {
      var out = String(c).replace(/^x-/, '').replace(/-/g, ' ');
      try {
        var D = window.BPProfile && window.BPProfile._D;
        if (D && D.tax) {
          (D.tax.concerns || []).forEach(function (k) { if (k.h === c) out = k.label; });
          (D.tax.prefs || []).forEach(function (sec) { (sec.groups || []).forEach(function (gr) { (gr.options || []).forEach(function (o) {
            if ('x-' + String(o.v).replace(/^attr:/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') === c) out = o.label; }); }); });
        }
      } catch (e) {}
      return out;
    }
    function ring(pct, label, mid) {
      pct = Math.max(0, Math.min(100, pct));
      return '<div class="bp-pl__ring"><span class="bp-pl__dial" style="--p:' + pct + '" role="img" aria-label="' + esc(label + ': ' + mid) + '"><span>' + esc(mid) + '</span></span><span class="bp-pl__rl">' + esc(label) + '</span></div>';
    }
    function shelfOne(r) {
      var x = r.x, start = x.o && x.d ? x.d : x.b, total = r.v.days ? r.v.days * (x.q || 1) : 0, o = { r: r, start: start, state: 'new', pct: 100, rem: null };
      if (start && total) { o.rem = total - daysSince(start); o.pct = Math.max(0, Math.min(100, Math.round(o.rem * 100 / total))); o.state = o.rem <= 14 ? 'low' : 'ok'; }
      else if (start) o.state = 'ok';
      return o;
    }
    function shelf() { return S.rows.map(shelfOne); }
    function leftText(o) {
      if (o.rem === null) return o.start ? '' : L.unknown;
      return o.rem <= 0 ? L.out : o.rem <= 20 ? T('left_d', { n: o.rem }) : T('left_w', { n: Math.round(o.rem / 7) });
    }
    function stepRow(r, time, d, pf) {      // a step of today; "Details" opens the product behind it
      var on = d[time === 'am' ? 'a' : 'p'].indexOf(r.x.h) >= 0, id = time + '-' + r.x.h, open = S.open === id, x = r.x, st = stateOf(r);
      if (st !== 'own') return '<div class="bp-pl__steprow is-locked"><button type="button" class="bp-pl__step bp-pl__step--locked" data-plan-sheet="' + esc(x.h) + '" data-k="l-' + esc(id) + '"><span class="bp-pl__lockbox">' + LOCK + '</span>' +
        (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') +
        '<span class="bp-pl__st"><b>' + esc(r.p.title) + '</b><small>' + esc(stepName(r) + ' \u00b7 ' + L['st_' + st]) + '</small></span></button>' + actBtn(r, st, 'l' + time, true) + '</div>';
      var h = '<div class="bp-pl__steprow' + (S.just === x.h ? ' is-new' : '') + '"><label class="bp-pl__step' + (on ? ' is-on' : '') + '"><input type="checkbox" data-plan-tick="' + time + '" data-h="' + esc(x.h) + '" data-k="t-' + esc(id) + '"' + (on ? ' checked' : '') + '>' +
        (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') +
        '<span class="bp-pl__st"><b>' + esc(r.p.title) + '</b><small>' + esc([counted(r) ? (L['step_' + r.p.step] || L.step_9) : L.optional].concat(goalsFor(pf, x.h)).join(' · ')) + '</small></span></label>' +
        '<button type="button" class="bp-pl__link" data-plan-more="' + esc(id) + '" data-k="m-' + esc(id) + '" aria-expanded="' + open + '">' + esc(open ? L.close : L.details) + '</button></div>';
      if (open) {
        var o = shelfOne(r), plan = x.o ? L.plan_own : x.s && x.w && r.v.plans.length ? T('plan_sub', { n: x.w }) : L.plan_once, lt = leftText(o);
        h += '<div class="bp-pl__detail">' + (o.rem === null ? '' : '<div class="bp-pl__bar" role="img" aria-label="' + o.pct + '%"><i class="' + (o.state === 'low' ? 'is-low' : '') + '" style="width:' + o.pct + '%"></i></div>') +
          (lt ? '<p class="bp-pl__left">' + esc(lt) + '</p>' : '') +
          '<p class="bp-pl__meta">' + esc([r.v.pack, plan, o.start ? T('since', { date: fmtDate(fromIso(o.start)) }) : ''].filter(Boolean).join(' · ')) + '</p>' +
          '<div class="bp-pl__acts"><button type="button" class="bp-pl__btn" data-plan-open="' + esc(x.h) + '" data-k="o-' + esc(id) + '">' + esc(o.start ? L.reset : L.opened) + '</button>' +
          '<button type="button" class="bp-pl__link" data-plan-tab="routine" data-k="e-' + esc(id) + '">' + esc(L.edit_routine) + '</button>' +
          '<a class="bp-pl__link" href="' + esc(r.p.url) + '">' + esc(L.view_product) + '</a></div></div>';
      }
      return h;
    }
    function nextTime(I) {
      var a = I.amT - I.amD, p = I.pmT - I.pmD;
      if (a && (new Date().getHours() < 15 || !p)) return 'am';
      return p ? 'pm' : '';
    }
    function todayHtml(pf, I) {
      if (!S.rows.length) return '<div class="bp-pl__empty"><h2>' + esc(L.empty_h) + '</h2><p class="bp-pl__p">' + esc(L.empty_p) + '</p><a class="bp-pl__go" href="' + esc(L.planner_url) + '">' + esc(L.empty_cta) + '</a></div>';
      var nt = nextTime(I), H = history(pf), uh = unlockHtml(), h = celeHtml() + goalStrip(pf) + '<div class="bp-pl__journey">' + pathHtml() + '<div class="bp-pl__jside">' + uh + '<div class="bp-pl__hero">';
      if (nt) {            // next up: the routine to do now
        var dn = I.day[nt === 'am' ? 'a' : 'p'], left = listFor(nt).filter(function (r) { return counted(r) && dn.indexOf(r.x.h) < 0; }), gs = {};
        left.forEach(function (r) { goalsFor(pf, r.x.h).forEach(function (n) { gs[n] = 1; }); });
        var k = Object.keys(gs).length;
        h += '<div class="bp-pl__next' + (uh ? ' bp-pl__next--soft' : '') + '"><span class="bp-pl__kick">' + esc(L.next_up) + '</span><strong>' + esc(L['next_' + nt]) + '</strong><span>' + esc(T(k > 1 ? 'next_text' : k ? 'next_text1' : 'next_text0', { n: left.length, k: k })) + '</span>' +
          '<button type="button" class="bp-pl__nextgo" data-plan-start="' + nt + '" data-k="start">' + esc(L.start) + '</button></div>';
      } else if (I.amT + I.pmT || !uh) {
        h += '<div class="bp-pl__next' + (uh ? ' bp-pl__next--soft' : '') + '"><span class="bp-pl__kick">' + esc(L.t_today) + '</span><strong>' + esc(I.amT + I.pmT ? L.done_title : L.none_time) + '</strong><span>' + esc(H.streak > 1 ? T('streak_line', { n: H.streak }) : L.done_text) + '</span></div>';
      }
      h += '<div class="bp-pl__rings">' + ring(I.amT ? I.amD * 100 / I.amT : 0, L.am, I.amD + '/' + I.amT) + ring(I.pmT ? I.pmD * 100 / I.pmT : 0, L.pm, I.pmD + '/' + I.pmT) + ring(weekPct(pf), L.r_week, weekPct(pf) + '%');
      activeGoals(pf).filter(function (g) { return !g.p && !g.r && (S.goal === 'all' || g.c === S.goal); }).slice(0, 2).forEach(function (g) { var w = weekOf(g); h += ring(w.pct, goalLabel(g.c), T('r_goal', { w: w.w, n: g.w })); });
      h += '</div></div>' + milestonesHtml(H) + '</div></div>';
      var low = shelf().filter(function (o) { return o.state === 'low' && unlocked(o.r); }), can = low.filter(function (o) { return o.r.v.available; }).length;
      if (low.length) h += '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.low_h) + '</h3></div>' + low.map(function (o) { return '<p class="bp-pl__p"><b>' + esc(o.r.p.title) + '</b> · ' + esc(leftText(o)) + '</p>'; }).join('') +
        (can ? '<button type="button" class="bp-pl__btn" data-plan-restock data-k="restock">' + esc(T('restock', { n: can })) + '</button>' : '') + '</div>';
      var cols = '';
      [['am', I.am, I.amD, I.amT], ['pm', I.pm, I.pmD, I.pmT]].forEach(function (c) {
        var rows = c[1].filter(inGoal);
        if (S.goal !== 'all' && !rows.length) return;
        cols += '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L[c[0]]) + '</h3><span>' + c[2] + '/' + c[3] + '</span></div>' +
          (rows.length ? rows.map(function (r) { return stepRow(r, c[0], I.day, pf); }).join('') : '<p class="bp-pl__none">' + esc(L.none_time) + '</p>') + '</div>';
      });
      return h + (cols ? '<div class="bp-pl__cols">' + cols + '</div>' : '<p class="bp-pl__none">' + esc(L.none_goal) + '</p>');
    }

    function restock(btn) {
      var items = shelf().filter(function (o) { return o.state === 'low' && o.r.v.available; }).map(function (o) {
        var x = o.r.x, it = { id: o.r.v.id, quantity: 1, properties: { _routine: '1' } };
        var pl = x.s && !x.o ? o.r.v.plans.filter(function (q) { return weeksOf(q.name) === x.w; })[0] : null;
        if (pl) it.selling_plan = pl.id;
        return it;
      });
      if (!items.length) return;
      btn.disabled = true; S.msg = L.adding; var st = page.querySelector('.bp-pl__status'); if (st) st.textContent = S.msg;
      fetch(root + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, credentials: 'same-origin', body: JSON.stringify({ items: items }) })
        .then(function (r) { if (!r.ok) throw 0; return r.json(); })
        .then(function () { location.href = root + 'cart'; })
        .catch(function () { S.msg = L.error; render(); });
    }

    /* ---- calendar ---- */
    function calHtml(pf) {
      var log = pf.log || {}, H = history(pf), today = new Date(), t = iso(today);
      var start = addDays(today, -((today.getDay() + 6) % 7) - 28), cells = '', full = 0, n = 0, heads = '';
      for (var i = 0; i < 7; i++) heads += '<span class="bp-pl__wd">' + esc(fmtDate(addDays(start, i), { weekday: 'narrow' })) + '</span>';
      for (var k = 0; k < 35; k++) {
        var d = addDays(start, k), key = iso(d), st = key > t ? 'future' : !H.first || key < H.first ? 'before' : logState(log[key]);
        if (st === 'all') full++;
        if (st === 'all' || st === 'some' || (st === 'miss' && key !== t)) n++;
        cells += '<button type="button" class="bp-pl__cell is-' + st + '" data-plan-day="' + key + '" data-k="d-' + key + '" aria-pressed="' + (S.sel === key) + '" aria-label="' + esc(fmtDate(d, { weekday: 'long', day: 'numeric', month: 'long' }) + ': ' + L['d_' + st]) + '">' + d.getDate() + '</button>';
      }
      var sel = S.sel || t, sst = sel > t ? 'future' : !H.first || sel < H.first ? 'before' : logState(log[sel]), e = log[sel];
      var h = '<div class="bp-pl__calrow"><div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.cal_h) + '</h3><span>' + esc(n ? T('rate', { n: Math.round(full * 100 / n) }) : '') + '</span></div>' +
        '<div class="bp-pl__grid">' + heads + cells + '</div>' +
        '<p class="bp-pl__legend"><span class="is-all"></span>' + esc(L.lg_all) + '<span class="is-some"></span>' + esc(L.lg_some) + '<span class="is-miss"></span>' + esc(L.lg_miss) + '</p></div>' +
        '<div class="bp-pl__calside"><div class="bp-pl__stats">' + [[H.streak, L.s_streak], [H.best, L.s_best], [H.full, L.s_full]].map(function (s) { return '<div><strong>' + s[0] + '</strong><span>' + esc(s[1]) + '</span></div>'; }).join('') + '</div>' +
        '<div class="bp-pl__card"><strong>' + esc(fmtDate(fromIso(sel), { weekday: 'long', day: 'numeric', month: 'long' })) + '</strong><p class="bp-pl__p">' + esc(L['d_' + sst]) +
        (e && (sst === 'all' || sst === 'some') ? ' ' + esc(T('d_counts', { a: e[0], at: e[1], p: e[2], pt: e[3] })) : '') + '</p></div>';
      var tip = L.insight_wait;
      if (H.days >= 14) {
        var worst = 0; H.miss.forEach(function (m, w) { if (m > H.miss[worst]) worst = w; });
        var top = H.miss[worst], ties = H.miss.filter(function (m) { return m === top; }).length;
        tip = top >= 2 && ties === 1 ? T('insight_day', { day: fmtDate(addDays(new Date(2024, 0, 7), worst), { weekday: 'long' }) }) : L.insight_good;   // 7 Jan 2024 is a Sunday
      }
      return h + '<div class="bp-pl__card"><strong>' + esc(L.insight_h) + '</strong><p class="bp-pl__p">' + esc(tip) + '</p></div></div></div>';
    }

    /* ---- companion: fixed questions, answers worked out from the customer's own data ---- */
    function answer(q, pf, I) {
      var names = function (l) { return l.map(function (r) { return r.p.title; }).join('; '); };
      if (q === 'today') {
        var a = I.am.filter(function (r) { return counted(r) && I.day.a.indexOf(r.x.h) < 0; }), p = I.pm.filter(function (r) { return counted(r) && I.day.p.indexOf(r.x.h) < 0; });
        if (!a.length && !p.length) return L.a_today_none;
        return [a.length ? L.am + ': ' + names(a) + '.' : '', p.length ? L.pm + ': ' + names(p) + '.' : ''].filter(Boolean).join(' ');
      }
      if (q === 'low') {
        var sh = shelf(), low = sh.filter(function (o) { return o.state === 'low'; }), un = sh.filter(function (o) { return o.state === 'new'; }).length;
        return (low.length ? low.map(function (o) { return o.r.p.title + ': ' + leftText(o); }).join('. ') + '.' : L.a_low_none) + (un ? ' ' + T('a_low_unknown', { n: un }) : '');
      }
      if (q === 'goal') {
        var gl = goalsOf(pf).filter(function (g) { return g.d && g.w; });
        if (!gl.length) return L.a_goal_none;
        return gl.map(function (g) {
          var ds = Math.max(0, daysSince(g.d) - (g.p ? daysSince(g.p) : 0)), o = { w: Math.min(g.w, Math.floor(ds / 7) + 1), n: g.w, goal: goalLabel(g.c), date: fmtDate(addDays(fromIso(g.d), g.w * 7), { day: 'numeric', month: 'long' }) };
          return g.p ? T('a_goal_paused', o) : g.r ? T('a_goal_done', o) : T('a_goal', o);
        }).join(' ');
      }
      if (q === 'gaps') {
        var have = {}, own = pf.have || [], names5 = L.gap_names || [];
        S.rows.forEach(function (r) { have[r.p.step] = 1; });
        var miss = [1, 2, 3, 4, 5].filter(function (s) { return !have[s] && own.indexOf(s) < 0; });
        return miss.length ? T('a_gaps', { list: miss.map(function (s) { return names5[s - 1]; }).join(', ') }) : L.a_gaps_none;
      }
      var H = history(pf);
      return H.first ? T('a_streak', { n: H.streak, b: H.best, f: H.full }) : L.insight_wait;
    }
    function chatHtml(pf, I) {
      var qs = ['today', 'low', 'goal', 'gaps', 'streak'], left = I.amT - I.amD + I.pmT - I.pmD;
      var h = '<div class="bp-pl__chat"><p class="bp-pl__csub">' + esc(L.c_sub) + '</p><div class="bp-pl__msgs" aria-live="polite"><p class="bp-pl__bot">' + esc(T('c_hi', { n: S.rows.length, s: left })) + '</p>';
      S.asked.forEach(function (q) { h += '<p class="bp-pl__me">' + esc(L['q_' + q]) + '</p><p class="bp-pl__bot">' + esc(answer(q, pf, I)) + '</p>'; });
      h += '</div><div class="bp-pl__chips bp-pl__chips--wrap">';
      var rest = qs.filter(function (q) { return S.asked.indexOf(q) < 0; });
      h += rest.map(function (q) { return '<button type="button" data-plan-ask="' + q + '" data-k="q-' + q + '">' + esc(L['q_' + q]) + '</button>'; }).join('') +
        (rest.length ? '' : '<button type="button" data-plan-ask="reset" data-k="q-reset">' + esc(L.q_reset) + '</button>');
      return h + '</div></div>';
    }

    /* ---- guided player ---- */
    function playerHtml(pf, I) {
      var P = S.play, n = P.list.length, h = '<div class="bp-pl__player" role="dialog" aria-modal="true" aria-label="' + esc(L[P.time]) + '" tabindex="-1" data-plan-dialog><div class="bp-pl__pin">';
      if (P.i >= n) {
        var H = history(pf), low = shelf().filter(function (o) { return o.state === 'low'; })[0];
        h += '<div class="bp-pl__pbody"><h3 class="bp-pl__ph">' + esc(L.done_h) + '</h3><p class="bp-pl__pp">' + esc(T('done_line', { n: P.time === 'am' ? I.amD : I.pmD, t: P.time === 'am' ? I.amT : I.pmT })) + ' ' + esc(H.streak > 1 ? T('streak_line', { n: H.streak }) : '') + '</p>' +
          (low ? '<div class="bp-pl__pcard"><strong>' + esc(L.low_h) + '</strong><span>' + esc(low.r.p.title + ': ' + leftText(low)) + '</span></div>' : '') +
          '</div><div class="bp-pl__pfoot"><button type="button" class="bp-pl__pmain" data-plan-close data-k="p-next">' + esc(L.back_today) + '</button></div>';
        return h + '</div></div>';
      }
      var r = S.rows.filter(function (x) { return x.x.h === P.list[P.i]; })[0], p = r.p, bars = '';
      for (var k = 0; k < n; k++) bars += '<i class="' + (k < P.i ? 'is-done' : k === P.i ? 'is-now' : '') + '"></i>';
      var how = (p.steps && p.steps.length) ? '<ol class="bp-pl__how">' + p.steps.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ol>' : '<p class="bp-pl__pp">' + esc(p.how || L.how_none) + '</p>';
      h += '<div class="bp-pl__phead"><div class="bp-pl__prow"><strong>' + esc(L[P.time]) + '</strong><span>' + esc(T('step_of', { i: P.i + 1, n: n })) + '</span></div><div class="bp-pl__bars">' + bars + '</div></div>' +
        '<div class="bp-pl__pbody"><div class="bp-pl__media">' + (p.video ? '<video controls playsinline preload="metadata"' + (p.poster ? ' poster="' + esc(p.poster) + '"' : '') + ' src="' + esc(p.video) + '"></video>' : p.image ? '<img src="' + esc(p.image) + '" alt="" width="240" height="240">' : '') + '</div>' +
        '<p class="bp-pl__pk">' + esc(L['step_' + p.step] || L.step_9) + '</p><h3 class="bp-pl__ph">' + esc(p.title) + '</h3>' + how + '</div>' +
        '<div class="bp-pl__pfoot"><button type="button" class="bp-pl__pghost" data-plan-back data-k="p-back">' + esc(P.i ? L.back : L.close) + '</button>' +
        '<button type="button" class="bp-pl__pghost" data-plan-skip data-k="p-skip">' + esc(L.skip) + '</button>' +
        '<button type="button" class="bp-pl__pmain" data-plan-next data-k="p-next">' + esc(P.i === n - 1 ? L.finish : L.next) + '</button></div>';
      return h + '</div></div>';
    }

    function render(focusKey) {
      var pf = profile() || {}, by = {};
      (pf.routine || []).forEach(function (x) { by[x.h] = x; });
      S.rows.forEach(function (r) { if (by[r.x.h]) r.x = by[r.x.h]; });
      var I = info(pf), act = document.activeElement, key = focusKey || (act && page.contains(act) && act.getAttribute('data-k')) || '', H = history(pf);
      var tabs = TABS.concat(S.goal !== 'all' ? ['setup'] : []);
      if (tabs.indexOf(S.tab) < 0) S.tab = 'progress';
      page.setAttribute('data-bp-tab', S.wiz ? 'new' : S.tab);
      if (headSub) headSub.textContent = H.streak > 1 ? T('streak_head', { n: H.streak }) : L.sub;
      body.innerHTML = topHtml(pf);
      tabsBox.innerHTML = S.wiz ? '' : '<div class="bp-pl__tabs" role="tablist" aria-label="' + esc(L.h) + '">' + tabs.map(function (t) {
        return '<button type="button" role="tab" id="bp-pl-tab-' + t + '" aria-selected="' + (S.tab === t) + '" aria-controls="bp-pl-panel" tabindex="' + (S.tab === t ? 0 : -1) + '" data-plan-tab="' + t + '" data-k="tab-' + t + '">' + esc(L['t_' + t]) + '</button>'; }).join('') + '</div>' +
        (S.tab === 'routine' ? '<p class="bp-pl__intro">' + esc(L.routine_intro) + '</p>' : S.tab === 'progress' ? '<p class="bp-pl__intro">' + esc(L.progress_intro) + '</p>' : S.tab === 'setup' ? '<p class="bp-pl__intro">' + esc(T('setup_intro', { goal: goalLabel(S.goal) })) + '</p>' : '');
      var h = '<div class="bp-pl__panel" id="bp-pl-panel" role="tabpanel" aria-labelledby="bp-pl-tab-' + S.tab + '">' +
        (S.tab === 'today' ? todayHtml(pf, I) : S.tab === 'setup' ? setupHtml(pf) : S.tab === 'progress' ? trackHtml(pf, I) + calHtml(pf) + '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.ask_h) + '</h3></div>' + chatHtml(pf, I) + '</div>' : '') + '</div>';
      if (S.wiz) h = wizHtml(pf);
      if (S.play) h += playerHtml(pf, I);
      if (S.sheet && !S.wiz) h += sheetHtml(pf);
      panel.innerHTML = h;
      document.documentElement.classList.toggle('bp-pl-lock', !!S.play || !!S.sheet);
      applyFilter();
      var f = key && page.querySelector('[data-k="' + key.replace(/"/g, '') + '"]');
      if (!f && S.play) f = page.querySelector('[data-plan-dialog]');
      if (!f && S.wiz) f = page.querySelector('[data-plan-wiz]');
      if (S.sheet && !(f && f.closest('[data-plan-sheetbox]'))) f = page.querySelector('[data-plan-sheetbox]');
      drawPicks();
      if (f && (key || S.play || S.wiz || S.sheet)) { try { f.focus({ preventScroll: true }); } catch (e) { f.focus(); } }
      var wz = S.wiz && S.wiz.seen !== S.wiz.step && page.querySelector('[data-plan-wiz]');       // a new step starts at its top
      if (wz) { S.wiz.seen = S.wiz.step; var wr = wz.getBoundingClientRect(); if (wr.top < 0 || wr.top > window.innerHeight * .6) wz.scrollIntoView({ block: 'start' }); }
    }
    function setTab(t, focus) { S.tab = t; S.msg = ''; S.open = null; S.sheet = null; try { sessionStorage.setItem('bp-plan-tab', t); } catch (e) {} render(focus ? 'tab-' + t : ''); }

    page.addEventListener('change', function (e) {
      var c = e.target.closest('[data-plan-tick]');
      if (c) { tick(c.dataset.planTick, c.dataset.h, c.checked); render(); }
    });
    page.addEventListener('click', function (e) {
      var q = function (s) { return e.target.closest(s); }, b;
      if (S.play) {
        var P = S.play;
        if (q('[data-plan-next]')) { tick(P.time, P.list[P.i], true); P.i++; return render('p-next'); }
        if (q('[data-plan-skip]')) { P.i++; return render('p-next'); }
        if (q('[data-plan-back]')) { if (P.i) { P.i--; return render('p-back'); } S.play = null; return render('start'); }
        if (q('[data-plan-close]')) { S.play = null; return render('start'); }
        return;
      }
      if ((b = q('[data-plan-tab]'))) return setTab(b.dataset.planTab, b.getAttribute('role') !== 'tab');
      if (mrBody && mrBody.contains(e.target)) return;            // the Routine list handles its own buttons (bp-subscribe.js)
      if ((b = q('[data-mr-add]'))) {       // a product of a goal: add it to the routine
        var nh = b.dataset.mrAdd, nv = Number(b.dataset.v), nw = Number(b.dataset.w) || 0;
        setProfile(function (p) { p.routine = Array.isArray(p.routine) ? p.routine : []; if (!p.routine.some(function (x) { return x.h === nh; })) p.routine.push({ h: nh, v: nv, w: nw, q: 1, s: true }); });
        if (S.wiz) S.wiz.added++;
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if ((b = q('[data-goal-sort]'))) { if (window.BPGoals) window.BPGoals.sort(b.dataset.goalSort); return drawPicks(); }
      if (S.wiz) {
        var W = S.wiz;
        if ((b = q('[data-plan-wiz-c]'))) { W.c = b.dataset.planWizC; W.item = null; (W.groups || []).forEach(function (gr) { gr.items.forEach(function (k) { if (k.id === W.c) W.item = k; }); }); return render(); }
        if ((b = q('[data-plan-wiz-w]'))) { W.w = Number(b.dataset.planWizW); return render(); }
        if (q('[data-plan-wiz-back]')) { if (W.step === 1) return closeWiz(); W.step--; return render('wiz-back'); }
        if (q('[data-plan-wiz-next]')) { if (W.step === 1 && !W.c) return; if (W.step === 4) return startGoal(); W.step++; return render('wiz-next'); }
        if (q('[data-plan-goal]')) S.wiz = null;        // choosing a goal leaves the steps
        else return;
      }
      if ((b = q('[data-plan-goals-open]'))) return openWiz(b.getAttribute('data-k'));
      if ((b = q('[data-plan-len]'))) { var ln = Number(b.dataset.planLen); return setGoals(function (l) { l.forEach(function (g) { if (g.c === S.goal) { g.w = ln; delete g.r; delete g.rd; } }); }); }
      if ((b = q('[data-plan-up]'))) return setGoals(function (l) { for (var i = 1; i < l.length; i++) if (l[i].c === S.goal) { var x = l[i]; l[i] = l[i - 1]; l[i - 1] = x; break; } });
      if ((b = q('[data-plan-archive]'))) {
        var ac = b.dataset.planArchive;
        (window.BPGoals ? window.BPGoals.find(ac) : Promise.resolve(null)).then(function (it) {
          S.goal = 'all'; S.tab = 'progress';
          setGoals(function (l, p) {
            for (var i = 0; i < l.length; i++) if (l[i].c === ac) {
              if (l[i].a && it && it.pref) p.types = (p.types || []).filter(function (v) { return v !== it.pref; });      // a preference that only the goal added leaves with it
              p.past = [{ c: ac, w: l[i].w }].concat((p.past || []).filter(function (o) { return o.c !== ac; })).slice(0, 12);
              l.splice(i, 1); break;
            }
          });
        });
        return;
      }
      if ((b = q('[data-plan-review]')) || (b = q('[data-plan-extend]'))) {
        var rc = b.dataset.c || b.dataset.planExtend, rv = b.dataset.planReview, td0 = iso(new Date());
        setProfile(function (p) {
          var l = goalsOf(p).slice();
          l.forEach(function (g) { if (g.c !== rc) return; if (rv) { g.r = rv; g.rd = td0; } else { g.w = Math.min(26, g.w + 4); delete g.r; delete g.rd; } });
          p.goals = l; delete p.goal;
        });
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if (q('[data-plan-cele]')) { S.cele = null; S.just = null; return render(); }
      if (q('[data-plan-sheet-close]')) { var back = S.sheet; S.sheet = null; S.msg = ''; return render('n-' + back); }
      if ((b = q('[data-plan-sheet]'))) { S.sheet = b.dataset.planSheet; S.msg = ''; return render(); }
      if ((b = q('[data-plan-buy]'))) { var br = rowOf(b.dataset.planBuy); if (br) buy([br], b); return; }
      if ((b = q('[data-plan-unlock-all]'))) return buy(unlockStats().buy, b);
      if ((b = q('[data-plan-arrived], [data-plan-have]'))) {         // unlock by hand: the order arrived, or the customer has the product already
        var uh = b.dataset.planArrived || b.dataset.planHave, own = !!b.dataset.planHave, ud = iso(new Date());
        S.sheet = null;
        setProfile(function (p) { (p.routine || []).forEach(function (x) { if (x.h !== uh) return; if (own) x.o = true; else x.u = ud; }); });
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if ((b = q('[data-plan-goal]'))) { S.goal = b.dataset.planGoal; S.open = null; return render(); }
      if ((b = q('[data-plan-pause]'))) {
        var gc = b.dataset.planPause, td = iso(new Date());
        setProfile(function (p) {
          var l = goalsOf(p).slice();
          l.forEach(function (g) { if (g.c !== gc) return; if (g.p) { g.d = iso(addDays(fromIso(g.d), Math.max(0, daysSince(g.p)))); delete g.p; } else g.p = td; });       // paused weeks do not count
          p.goals = l; delete p.goal;
        });
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if ((b = q('[data-plan-more]'))) { S.open = S.open === b.dataset.planMore ? null : b.dataset.planMore; return render(); }
      if ((b = q('[data-plan-start]'))) {
        var time = b.dataset.planStart, d = dayOf(profile() || {})[time === 'am' ? 'a' : 'p'];
        var list = listFor(time).filter(function (r) { return counted(r) && d.indexOf(r.x.h) < 0; }).map(function (r) { return r.x.h; });
        if (list.length) { S.play = { time: time, list: list, i: 0 }; render(); }
        return;
      }
      if ((b = q('[data-plan-open]'))) {
        var h = b.dataset.planOpen, t = iso(new Date());
        setProfile(function (p) { (p.routine || []).forEach(function (x) { if (x.h === h) { if (x.o) x.d = t; else x.b = t; } }); });
        return render();
      }
      if ((b = q('[data-plan-restock]'))) return restock(b);
      if ((b = q('[data-plan-day]'))) { S.sel = b.dataset.planDay; return render(); }
      if ((b = q('[data-plan-ask]'))) { S.asked = b.dataset.planAsk === 'reset' ? [] : S.asked.concat(b.dataset.planAsk); return render(S.asked.length < 5 ? '' : 'q-reset'); }
    });
    page.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && S.sheet) { var bk = S.sheet; S.sheet = null; render('n-' + bk); return; }
      if (e.key === 'Tab' && S.sheet) {           // keep the keyboard inside the product panel
        var sb = page.querySelector('[data-plan-sheetbox]'), sf = sb ? [].filter.call(sb.querySelectorAll('button:not([disabled]), a[href]'), function (x) { return x.offsetParent; }) : [];
        if (!sf.length) return;
        if (e.shiftKey && (document.activeElement === sf[0] || document.activeElement === sb)) { e.preventDefault(); sf[sf.length - 1].focus(); }
        else if (!e.shiftKey && document.activeElement === sf[sf.length - 1]) { e.preventDefault(); sf[0].focus(); }
        return;
      }
      if (e.key === 'Escape' && S.play) { S.play = null; render('start'); return; }
      var tab = e.target.closest('[role="tab"][data-plan-tab]');
      if (tab && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) {
        var tl = TABS.concat(S.goal !== 'all' ? ['setup'] : []), i = tl.indexOf(S.tab) + (e.key === 'ArrowRight' ? 1 : tl.length - 1);
        e.preventDefault(); setTab(tl[i % tl.length], true);
      }
      if (e.key === 'Tab' && S.play) {            // keep the keyboard inside the player
        var f = page.querySelectorAll('[data-plan-dialog] button, [data-plan-dialog] video'), first = f[0], last = f[f.length - 1];
        if (!f.length) return;
        if (e.shiftKey && (document.activeElement === first || document.activeElement.hasAttribute('data-plan-dialog'))) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    if (mrBody && window.MutationObserver) new MutationObserver(applyFilter).observe(mrBody, { childList: true, subtree: true });
    document.addEventListener('bp:routine', refresh);
    loadCart();
    if (window.BPProfile && window.BPProfile.ready) window.BPProfile.ready().then(function (D) { window.BPProfile._D = D; render(); }).catch(function () {});
    refresh();
  }
  function boot() { [].forEach.call(document.querySelectorAll('[data-bp-my-plan]'), init); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
