/*
  Korean Care: "My Korean Cares" page (sections/bp-plan-page.liquid, snippets/bp-my-plan.liquid).
  A plan is a goal plus the products added to it. There is no routine to build: each product has a time of day
  (morning, evening or both) and days of the week, and the daily schedule is worked out from all plans together.
    side list  All plans, one button per plan (products unlocked / in the plan), New plan
    Discover   starter plans by Korean Care, one per skin goal, built from the catalog by the matching rules; a plan can
               be read in full (products, schedule, cost) before it is followed. The landing tab while there is no plan.
    Progress   how much is unlocked, one card per plan (week, review), milestones, the last 5 weeks, streaks, questions
    Calendar   the schedule by day, week or month; today's page has the next routine, the checklists and the guided player
    Products   the product list of the selected plan (drawn by assets/bp-subscribe.js, snippets/bp-my-routine.liquid),
               each row with its state and schedule; for one plan also products to add, its length, pause and archive
  "New plan": goal, then for a skin goal one page per step (cleanse, tone, treat, moisturise, protect) and a last
  check of what is missing, then schedule and length. Other goals have one product page (window.BPGoals).
  A product belongs to a plan when the plan is listed in routine[].g; a product without g (added elsewhere on the
  site) belongs to every plan whose concern or preference it targets, and to "Essentials" when it targets none.
  Storage: part of My Beauty Profile (localStorage bp-beauty-profile, saved to the account by bp-profile-sync.js):
    day  { d: 'YYYY-MM-DD', a: [handles ticked this morning], p: [handles ticked this evening] }
    log  { 'YYYY-MM-DD': [morning done, morning steps, evening done, evening steps] }   last 120 days
    routine[].b   the day the customer started the pack they are using
    routine[].u   the day the customer said an ordered product arrived
    routine[].g   the plans (goal ids) the product was added to
    goals[].n     the name the customer gave the plan (default: the goal's label)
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
    var mrBody = page.querySelector('[data-mr-body]'), headSub = el.querySelector('[data-plan-sub]'), after = document.createElement('div');
    after.className = 'bp-pl bp-pl--after'; (panel.parentNode || page).appendChild(after);
    var mrTop = document.createElement('div'); mrTop.className = 'bp-pl bp-pl__mrtop';       // heading and step filter of the product list, kept inside the list's own box
    if (mrBody) mrBody.parentNode.insertBefore(mrTop, mrBody);
    var S = { tab: 'progress', rows: [], goal: 'all', open: null, sel: null, asked: [], play: null, msg: '', cart: {}, cartN: 0, sheet: null, cele: null, just: null, cview: 'day', cday: null, del: null, pstep: 'all', ppage: 0, fcat: 'all', fsel: [], fopen: null, pubMsg: '', pubName: false }, TABS = ['plan', 'progress', 'calendar', 'settings'], PF = null, DISCOVER = root + 'pages/discover', SIGNED = !!el.querySelector('[data-plan-orders]');       // S.tab is also 'plan': the screen of the plan chosen in the list, with its products
    var DB_OPEN = { today: true, routines: true, calendar: true, progress: false, products: false };
    try { var dbo = JSON.parse(sessionStorage.getItem('bp-db-open')); if (dbo && typeof dbo === 'object') DB_OPEN = Object.assign(DB_OPEN, dbo); } catch (e) {}
    try { var dbs = JSON.parse(sessionStorage.getItem('bp-db-sel')); if (Array.isArray(dbs)) S.fsel = dbs.filter(function (c) { return typeof c === 'string'; }); } catch (e) {}
    (function () {       // which tab to open: ?tab=, #routine / #progress, else the last one used
      var m = /[?&]tab=(today|calendar|routine|products|setup|progress|discover)/.exec(location.search), hs = location.hash.replace('#', '');
      var has = activeGoals(profile() || {}).length > 0;       // with a plan the page opens on today; without one, on Discover
      try { S.tab = sessionStorage.getItem('bp-plan-tab') || ''; } catch (e) {}
      if (TABS.indexOf(S.tab) < 0) S.tab = has ? 'calendar' : 'plan';
      if (hs === 'my-routine' || hs === 'routine') S.tab = 'plan';
      if (hs === 'progress' || hs === 'goals') S.tab = 'progress';
      if (m && m[1] === 'discover') { location.replace(DISCOVER); return; }       // Discover is its own page now
      if (m) S.tab = m[1] === 'products' || m[1] === 'setup' || m[1] === 'routine' ? 'plan' : m[1] === 'today' ? 'calendar' : m[1];
      var pm = /[?&]plan=([a-z0-9-]+)/.exec(location.search);                    // arriving from Discover after joining a plan
      if (pm) S.goal = pm[1];
      try { var jn = sessionStorage.getItem('bp-plan-joined'); if (jn) { sessionStorage.removeItem('bp-plan-joined'); S.cele = { t: String(L.tpl_followed || '').split('[goal]').join(jn), x: L.tpl_followed_x }; } } catch (e) {}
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
        if ('x-' + String(o.v).replace(/^attr:/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') === c) hit = { col: 9, i: o.i, sec: sec.k }; }); }); });
      return hit;
    }
    function supports(h, c) {
      var D = window.BPProfile && window.BPProfile._D, k = goalKey(c), r = D && D.p && D.p[h];
      return !!(k && r && r[k.col] && r[k.col].indexOf(k.i) >= 0);
    }
    function activeGoals(pf) { return goalsOf(pf).filter(function (g) { return g.d && g.w; }); }
    function planIds(pf, x) {          // the plans a product is in: the ones it was added to, or (added elsewhere) the ones it targets
      var gl = activeGoals(pf);
      return Array.isArray(x.g) ? x.g.filter(function (c) { return gl.some(function (g) { return g.c === c; }); }) : gl.filter(function (g) { return supports(x.h, g.c); }).map(function (g) { return g.c; });
    }
    function inPlan(pf, x, c) { return c === 'all' || (c === 'base' ? !planIds(pf, x).length : planIds(pf, x).indexOf(c) >= 0); }
    function inGoal(r) { return S.goal === 'all' || inPlan(PF || profile() || {}, r.x, S.goal); }
    function isPlan(pf) { return S.goal !== 'all' && S.goal !== 'base' && activeGoals(pf).some(function (g) { return g.c === S.goal; }); }
    function scopeName(pf) { return S.goal === 'all' ? L.all_goals : S.goal === 'base' ? L.base_plan : goalLabel(S.goal); }
    function goalsFor(pf, h) {
      var x = (pf.routine || []).filter(function (y) { return y.h === h; })[0], ids = x ? planIds(pf, x) : [];
      return activeGoals(pf).filter(function (g) { return !g.p && !g.r && ids.indexOf(g.c) >= 0; }).map(function (g) { return goalLabel(g.c); });
    }
    function weekOf(g) { var ds = Math.max(0, daysSince(g.d) - (g.p ? daysSince(g.p) : 0)); return { w: Math.min(g.w, Math.floor(ds / 7) + 1), pct: Math.min(100, ds * 100 / (g.w * 7)) }; }
    function topHtml(pf) {            // the plan list (it only selects a plan) and New plan
      var gl = activeGoals(pf), list = Array.isArray(pf.routine) ? pf.routine : [], base = gl.length && list.some(function (x) { return !planIds(pf, x).length; });
      if (S.goal !== 'all' && !(S.goal === 'base' ? base : gl.some(function (g) { return g.c === S.goal; }))) S.goal = 'all';
      var add = gl.length >= 6 ? '' : '<button type="button" class="bp-pl__addgoal" data-plan-goals-open data-k="goals-add" aria-pressed="' + !!S.wiz + '">' + esc(L.add_goal) + '</button>';
      if (!gl.length) return '<p class="bp-pl__p">' + esc(L.no_goals_p) + '</p><div class="bp-pl__chips bp-pl__goals">' + add + '</div>';
      var count = function (c) { var rs = S.rows.filter(function (r) { return inPlan(pf, r.x, c); }); return rs.length ? '<span class="bp-pl__cnt">' + rs.filter(unlocked).length + '/' + rs.length + '</span>' : ''; };
      return '<div class="bp-pl__chips bp-pl__goals" role="group" aria-label="' + esc(L.goal_filter) + '">' + [{ c: 'all' }].concat(gl, base ? [{ c: 'base' }] : []).map(function (g) {
        return '<button type="button" data-plan-goal="' + esc(g.c) + '" data-k="g-' + esc(g.c) + '" aria-pressed="' + (!S.wiz && S.goal === g.c) + '"><span>' + esc(g.c === 'all' ? L.all_goals : g.c === 'base' ? L.base_plan : goalLabel(g.c) + (g.p ? ' ' + L.paused_tag : '')) + '</span>' + count(g.c) + '</button>'; }).join('') + add + '</div>' +
        (gl.length >= 6 ? '<p class="bp-pl__p bp-pl__max">' + esc(L.max_goals) + '</p>' : '');
    }
    function goalStrip(pf) {          // on Today, for the goal chosen in the list: where it stands, and pause or resume
      var g = activeGoals(pf).filter(function (x) { return x.c === S.goal; })[0];
      if (!g) return '';
      var w = weekOf(g), txt = g.r ? L.g_reviewed : T(g.p ? 'g_paused' : 'g_week', { w: w.w, n: g.w });
      return '<div class="bp-pl__goalstrip"><div><strong>' + esc(goalLabel(g.c)) + '</strong><span>' + esc(txt) + '</span><div class="bp-pl__bar" role="img" aria-label="' + esc(txt) + '"><i style="width:' + Math.max(4, Math.round(w.pct)) + '%"></i></div></div>' +
        (g.r ? '' : '<button type="button" class="bp-pl__btn" data-plan-pause="' + esc(g.c) + '" data-k="pause">' + esc(g.p ? L.resume : L.pause) + '</button>') + '</div>';
    }
    /* ---- new plan: three steps (goal, products, schedule and length), shown in the main column in place of the tabs ---- */
    function openWiz(from) {
      if (activeGoals(profile() || {}).length >= 6) { S.cele = { t: L.max_goals, x: '' }; return render(); }      // six plans at most: say so
      S.wiz = { step: 1, c: '', w: 12, item: null, groups: null, added: [], from: from || '' };
      render();
      if (window.BPGoals) window.BPGoals.list().then(function (gr) { if (S.wiz) { S.wiz.groups = gr; render(); } });
    }
    function closeWiz() {             // leaving without creating the plan takes back the products added for it
      var W = S.wiz, f = W && W.from; S.wiz = null;
      if (W && W.added.length) {
        setProfile(function (p) { p.routine = (p.routine || []).filter(function (x) { if (W.added.indexOf(x.h) < 0 || !Array.isArray(x.g)) return true; x.g = x.g.filter(function (c) { return c !== W.c; }); return x.g.length > 0; }); });
        document.dispatchEvent(new CustomEvent('bp:routine'));
      }
      render(f);
    }
    function schedText(r) { var t = timeOf(r); return L['sc_' + t] + ' \u00b7 ' + (r.p.step === 6 ? L.sc_twice : L.sc_daily); }
    function wizSeq(W) {              // the pages of New plan: a skin goal goes step by step, then a last check; other goals have one product page
      var tr = W.c && track(W.c), seq = ['goal'];
      if (W.c && !tr) return ['goal', 'picks', 'plan'];
      for (var i = 1; i <= (tr ? tr.n : 5); i++) seq.push('s' + i);
      return seq.concat('miss', 'plan');
    }
    function inWizPlan(h) { var r = rowOf(h); return !!(r && Array.isArray(r.x.g) && r.x.g.indexOf(S.wiz.c) >= 0); }
    var WPER = 8;
    function wizStepHtml(st) {          // one step of the plan: every product of the step, best match first. The first one is shown large with its reasons; the rest as a list, eight to a page
      var W = S.wiz, all = (stepTop(W.c) || [])[st - 1] || [], pages = Math.max(1, Math.ceil(all.length / WPER)), waiting = false;
      W.pp = W.pp || {}; var pg = Math.min(pages - 1, Math.max(0, W.pp[st] || 0)); W.pp[st] = pg;
      var list = all.slice(pg * WPER, pg * WPER + WPER), hero = '';
      var rows = list.map(function (c, i) {
        var pr = GAPROW[c.h];
        if (pr === undefined) { GAPROW[c.h] = null; load(c.h).then(function (x) { GAPROW[c.h] = x || false; if (S.wiz) render(); }); }
        if (pr === null || pr === undefined) { waiting = true; return ''; }
        var v = pr && pr.variants.filter(function (q) { return q.available; })[0]; if (!v) return '';
        var on = inWizPlan(c.h), h = esc(c.h), tgt = c.t ? T('sh_target', { goal: goalLabel(W.c).toLowerCase() }) : '';
        var add = 'data-mr-add="' + h + '" data-v="' + v.id + '" data-w="' + (Number(v.weeks) || 0) + '" data-k="ws-' + h + '"', rm = 'data-plan-wiz-rm="' + h + '" data-k="ws-' + h + '" aria-pressed="true"';
        if (pg === 0 && i === 0) {
          var why = (tgt ? [tgt] : []).concat((c.rs || []).filter(function (t) { return t !== tgt; })).slice(0, 3);
          hero = '<div class="bp-mr__hero bp-pl__hero"><a class="bp-mr__hero-img" href="' + esc(pr.url) + '">' + (pr.image ? '<img src="' + esc(pr.image) + '" alt="" loading="lazy" width="240" height="240">' : '') +
            (c.lv ? '<span class="bp-mr__st bp-mr__st--' + c.lv + '"><i aria-hidden="true"></i>' + esc(L['lvb_' + c.lv]) + '</span>' : '') + '</a>' +
            '<div class="bp-mr__hero-main"><p class="bp-mr__hero-k">' + esc(L.best_k) + '</p><a class="bp-mr__title" href="' + esc(pr.url) + '">' + esc(pr.title) + '</a><p class="bp-mr__meta">' + esc([money(v.price), v.pack].filter(Boolean).join(' \u00b7 ')) + '</p>' +
            (why.length ? '<ul class="bp-mr__why" role="list">' + why.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
            (on ? '<button type="button" class="bp-pl__btn is-on bp-pl__heroadd" ' + rm + '>' + esc(L.in_plan) + '</button>' : '<button type="button" class="bp-btn bp-mr__hero-add" ' + add + '>' + esc(L.add_this) + '</button>') + '</div></div>';
          return '';
        }
        return '<div class="bp-pl__steprow"><a class="bp-pl__step" href="' + esc(pr.url) + '">' + (pr.image ? '<img src="' + esc(pr.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') +
          '<span class="bp-pl__st"><b>' + esc(pr.title) + '</b><small>' + esc([money(v.price), v.pack, c.lv ? L['lv_' + c.lv] : '', tgt].filter(Boolean).join(' \u00b7 ')) + '</small></span></a>' +
          (on ? '<button type="button" class="bp-pl__btn is-on" ' + rm + '>' + esc(L.in_plan) + '</button>' : '<button type="button" class="bp-pl__btn" ' + add + '>' + esc(L.add_this) + '</button>') + '</div>';
      }).join('');
      var pager = pages > 1 ? '<div class="bp-pl__pager"><button type="button" class="bp-pl__btn" data-plan-wiz-pg="-1" data-k="wpg-prev"' + (pg ? '' : ' disabled') + '>' + esc(L.pg_prev) + '</button><span>' + esc(T('pg_of', { i: pg + 1, n: pages, t: all.length })) + '</span>' +
        '<button type="button" class="bp-pl__btn" data-plan-wiz-pg="1" data-k="wpg-next"' + (pg < pages - 1 ? '' : ' disabled') + '>' + esc(L.pg_next) + '</button></div>' : '';
      if (!hero && !rows) return '<div class="bp-pl__card bp-pl__wizstep"><p class="bp-pl__p">' + esc(waiting || !stepTop(W.c) ? L.no_picks : L.ws_none) + '</p></div>' + pager;
      return hero + (rows ? '<div class="bp-pl__card bp-pl__wizstep">' + rows + '</div>' : '') + pager;
    }
    function wizHtml(pf) {
      var W = S.wiz, used = {}, body2 = '', dis = '', seq = wizSeq(W), pg = seq[W.step - 1], title = '', hint = '';
      goalsOf(pf).forEach(function (g) { used[g.c] = 1; });
      if (pg === 'goal') {
        title = L.w1_t; hint = L.w1_h;
        (W.groups || []).forEach(function (gr) {
          var items = gr.items.filter(function (k) { return !used[k.id]; });
          if (items.length) body2 += '<p class="bp-pl__kick2">' + esc(L['grp_' + gr.g] || gr.g) + '</p><div class="bp-pl__chips bp-pl__chips--wrap">' + items.map(function (k) {
            return '<button type="button" data-plan-wiz-c="' + esc(k.id) + '" data-k="wc-' + esc(k.id) + '" aria-pressed="' + (W.c === k.id) + '">' + esc(k.label) + '</button>'; }).join('') + '</div>';
        });
        if (!W.c) dis = ' disabled';
      } else if (pg === 'picks') {
        title = L.w2_t; hint = L.w2_h;
        body2 = '<div class="bp-pl__picks" data-plan-picks="' + esc(W.c) + '" data-add-label="' + esc(L.add_this) + '"><p class="bp-pl__p">' + esc(L.no_picks) + '</p></div>';
      } else if (pg.charAt(0) === 's') {
        var st = Number(pg.charAt(1));
        title = track(W.c).title(st - 1); hint = L.ws_h;
        body2 = wizStepHtml(st);
      } else if (pg === 'miss') {
        title = L.wm_t; hint = L.wm_h;
        body2 = gapsHtml(W.c) || '<div class="bp-pl__card"><p class="bp-pl__alldone">' + esc(L.wm_ok) + '</p></div>';
      } else {
        title = L.w3_t; hint = L.w3_h;
        var mine = S.rows.filter(function (r) { return Array.isArray(r.x.g) && r.x.g.indexOf(W.c) >= 0; });
        body2 = '<div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.w_sched) + '</p>' + (mine.length ? mine.map(function (r) { return '<p class="bp-pl__p"><b>' + esc(r.p.title) + '</b><br>' + esc(schedText(r)) + '</p>'; }).join('') : '<p class="bp-pl__p">' + esc(L.w_noprod) + '</p>') + '</div>' +
          '<div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.su_len) + '</p><div class="bp-pl__chips bp-pl__chips--wrap">' + [4, 8, 12, 16].map(function (n) { return '<button type="button" data-plan-wiz-w="' + n + '" data-k="ww-' + n + '" aria-pressed="' + (W.w === n) + '">' + esc(T('weeks', { n: n })) + '</button>'; }).join('') + '</div>' +
          '<p class="bp-pl__p">' + esc(T('w_sum', { n: W.w, date: fmtDate(addDays(new Date(), W.w * 7), { day: 'numeric', month: 'long', year: 'numeric' }) })) + '</p></div>';
      }
      var bars = ''; for (var k = 1; k <= seq.length; k++) bars += '<i class="' + (k < W.step ? 'is-done' : k === W.step ? 'is-now' : '') + '"></i>';
      var added = pg.charAt(0) === 's' && pg !== 'goal' && S.rows.some(function (r) { return track(W.c).idx(r.x.h) === Number(pg.charAt(1)) - 1 && inWizPlan(r.x.h); });
      return '<div class="bp-pl__wiz" role="region" aria-label="' + esc(L.add_goal) + '" tabindex="-1" data-plan-wiz>' +
        '<div class="bp-pl__bars">' + bars + '</div><p class="bp-pl__kick2">' + esc(T('wiz_new', { i: W.step, n: seq.length })) + '</p><h2 class="bp-pl__wizh">' + esc(title) + '</h2><p class="bp-pl__p">' + esc(hint) + '</p>' +
        '<div class="bp-pl__wizbody">' + body2 + '</div><div class="bp-pl__wizfoot"><button type="button" class="bp-pl__btn" data-plan-wiz-back data-k="wiz-back">' + esc(W.step === 1 ? L.cancel : L.back) + '</button>' +
        '<button type="button" class="bp-pl__go" data-plan-wiz-next data-k="wiz-next"' + dis + '>' + esc(pg === 'plan' ? L.start_goal : /^s\d$/.test(pg) && !added ? L.skip_step : L.wnext) + '</button></div></div>';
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
      S.goal = W.c; S.tab = 'plan'; S.wiz = null;
      document.dispatchEvent(new CustomEvent('bp:routine'));
    }
    /* ---- under the product list of one plan: products to add, length, review reminder, order, pause, archive ---- */
    function setupHtml(pf) {
      var gl = activeGoals(pf), idx = -1;
      gl.forEach(function (x, i) { if (x.c === S.goal) idx = i; });
      var g = gl[idx]; if (!g) return '';
      var name = goalLabel(g.c), end = addDays(fromIso(g.d), g.w * 7 + (g.p ? Math.max(0, daysSince(g.p)) : 0)), endS = iso(end).replace(/-/g, ''), nextS = iso(addDays(end, 1)).replace(/-/g, '');
      var cal = 'https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + encodeURIComponent(T('cal_title', { goal: name })) + '&dates=' + endS + '/' + nextS + '&details=' + encodeURIComponent(location.origin + location.pathname + '?tab=progress');
      var del = S.del === g.c ? '<div class="bp-pl__card"><p class="bp-pl__p"><b>' + esc(T('del_ask', { goal: name })) + '</b></p><div class="bp-pl__acts"><button type="button" class="bp-pl__go" data-plan-del-yes="' + esc(g.c) + '" data-k="del-yes">' + esc(L.del_yes) + '</button><button type="button" class="bp-pl__btn" data-plan-del-no data-k="su-del">' + esc(L.cancel) + '</button></div></div>' : '';
      if (S.tab !== 'settings') return '';       // products are suggested per step, inside the pending steps
      return '<div class="bp-pl__panel"><div class="bp-pl__card"><label class="bp-pl__kick2" for="bp-pl-name">' + esc(L.su_name) + '</label><div class="bp-pl__namerow"><input class="bp-pl__input" id="bp-pl-name" type="text" maxlength="40" value="' + esc(name) + '" data-plan-name data-k="su-name"><button type="button" class="bp-pl__btn" data-plan-rename="' + esc(g.c) + '" data-k="su-rename">' + esc(L.save) + '</button></div></div>' +
        '<div class="bp-pl__cols"><div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.su_len) + '</p><p class="bp-pl__p">' + esc(T('su_started', { n: g.w, date: fmtDate(fromIso(g.d), { day: 'numeric', month: 'short', year: 'numeric' }) })) + '</p>' +
        '<div class="bp-pl__chips bp-pl__chips--wrap">' + [4, 8, 12, 16].map(function (n) { return '<button type="button" data-plan-len="' + n + '" data-k="len-' + n + '" aria-pressed="' + (g.w === n) + '">' + esc(T('weeks', { n: n })) + '</button>'; }).join('') + '</div></div>' +
        '<div class="bp-pl__card"><p class="bp-pl__kick2">' + esc(L.su_rev) + '</p><p class="bp-pl__p">' + esc(T('review_on', { date: fmtDate(end, { day: 'numeric', month: 'long', year: 'numeric' }) })) + '</p>' +
        '<a class="bp-pl__btn bp-pl__btn--a" href="' + esc(cal) + '" target="_blank" rel="noopener">' + esc(L.su_cal) + '</a></div></div>' +
        '<div class="bp-pl__card bp-pl__pub"><p class="bp-pl__kick2">' + esc(L.pub_k) + '</p><p class="bp-pl__p">' + esc(g.pub ? L.pub_on : L.pub_x) + '</p>' +
        (SIGNED ? '<label class="bp-pl__check"><input type="checkbox" data-plan-pubname data-k="pub-name"' + (S.pubName ? ' checked' : '') + '> <span>' + esc(L.pub_name) + '</span></label>' +
          '<div class="bp-pl__acts"><button type="button" class="bp-pl__btn" data-plan-publish="' + esc(g.c) + '" data-k="pub-go">' + esc(g.pub ? L.pub_update : L.pub_go) + '</button>' + (g.pub ? '<button type="button" class="bp-pl__link" data-plan-unpublish="' + esc(g.c) + '" data-k="pub-off">' + esc(L.pub_off) + '</button><a class="bp-pl__link" href="' + esc(DISCOVER) + '">' + esc(L.pub_see) + '</a>' : '') + '</div>'
          : '<a class="bp-pl__btn bp-pl__btn--a" href="' + esc(root + 'account/login') + '">' + esc(L.pub_login) + '</a>') +
        '<p class="bp-pl__status" role="status">' + esc(S.pubMsg) + '</p></div>' +
        '<div class="bp-pl__acts">' + (idx > 0 ? '<button type="button" class="bp-pl__link" data-plan-up="' + esc(g.c) + '" data-k="su-up">' + esc(L.move_up) + '</button>' : '') +
        (g.r ? '' : '<button type="button" class="bp-pl__link" data-plan-pause="' + esc(g.c) + '" data-k="su-pause">' + esc(g.p ? L.resume : L.pause) + '</button>') +
        '<button type="button" class="bp-pl__link" data-plan-archive="' + esc(g.c) + '" data-k="su-arch">' + esc(L.archive) + '</button>' +
        '<button type="button" class="bp-pl__link" data-plan-del="' + esc(g.c) + '" data-k="su-del">' + esc(L.del) + '</button></div>' + del + '</div>';
    }
    function market(b) { return fetch('/apps/beauty-profile', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(b) }).then(function (r) { return r.json(); }); }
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
      if (S.goal === 'base') return '';
      if (!gl.length) return '<div class="bp-pl__empty"><h2>' + esc(L.no_goals_h) + '</h2><p class="bp-pl__p">' + esc(L.no_goals_p) + '</p><button type="button" class="bp-pl__go" data-plan-goals-open data-k="goals-add2">' + esc(L.add_goal) + '</button></div>';
      return '<div class="bp-pl__cols">' + gl.map(function (g) {
        var w = weekOf(g), due = w.pct >= 100, name = goalLabel(g.c), end = addDays(fromIso(g.d), g.w * 7 + (g.p ? Math.max(0, daysSince(g.p)) : 0));
        var st = g.r ? L['st_' + g.r] : g.p ? L.st_paused : due ? L.st_due : w.w < 2 ? L.st_new : L.st_on;
        var mine = I.am.concat(I.pm).filter(function (r) { return counted(r) && inPlan(pf, r.x, g.c); }), done = 0;
        I.am.forEach(function (r) { if (counted(r) && inPlan(pf, r.x, g.c) && I.day.a.indexOf(r.x.h) >= 0) done++; });
        I.pm.forEach(function (r) { if (counted(r) && inPlan(pf, r.x, g.c) && I.day.p.indexOf(r.x.h) >= 0) done++; });
        var h = '<div class="bp-pl__card bp-pl__track"><div class="bp-pl__cardh"><h3>' + esc(name) + '</h3><span class="bp-pl__pill">' + esc(st) + '</span></div>' +
          '<p class="bp-pl__p">' + esc(T(g.p ? 'g_paused' : 'g_week', { w: w.w, n: g.w }) + ' · ' + T('review_on', { date: fmtDate(end, { day: 'numeric', month: 'short', year: 'numeric' }) })) + '</p>' +
          '<div class="bp-pl__bar" role="img" aria-label="' + Math.round(w.pct) + '%"><i style="width:' + Math.max(4, Math.round(w.pct)) + '%"></i></div>' +
          '<p class="bp-pl__p">' + esc(mine.length ? T('goal_today', { d: done, t: mine.length }) : L.goal_noprod) + '</p>';
        if (g.r) h += '<p class="bp-pl__p">' + esc(L['after_' + g.r]) + '</p>' + (g.r === 'same' ? '<button type="button" class="bp-pl__btn" data-plan-extend="' + esc(g.c) + '" data-k="ext-' + esc(g.c) + '">' + esc(L.extend) + '</button>' : '');
        else if (due && !g.p) h += '<p class="bp-pl__p"><b>' + esc(T('due_ask', { n: g.w })) + '</b></p><div class="bp-pl__acts">' + ['better', 'same', 'worse'].map(function (k) {
          return '<button type="button" class="bp-pl__btn" data-plan-review="' + k + '" data-c="' + esc(g.c) + '" data-k="rv-' + k + '-' + esc(g.c) + '">' + esc(L[k]) + '</button>'; }).join('') + '</div>';
        return h + '</div>'; }).join('') + '</div>';
    }
    window.BPPlanScope = function (x) { var pf = profile() || {}, c = S.goal; if (c !== 'all' && c !== 'base' && !activeGoals(pf).some(function (g) { return g.c === c; })) c = 'all'; var r = rowOf(x.h); return inPlan(pf, x, c) && (!r || fIn(r)); };       // read by bp-subscribe.js: which products the total and Subscribe cover
    function applyFilter() {          // the product list is drawn by bp-subscribe.js: show the rows of the selected plan, each with its state and schedule
      if (!mrBody) return;
      var pf = profile() || {}, list = Array.isArray(pf.routine) ? pf.routine : [];
      [].forEach.call(mrBody.querySelectorAll('.bp-mr__row[data-i]'), function (li) {
        var x = list[Number(li.dataset.i)], r = x && rowOf(x.h), hide = !!(x && !inPlan(pf, x, S.goal)) || !!(r && S.pstep !== 'all' && stepKey(r) !== S.pstep) || !!(r && !fIn(r));
        if (li.hidden !== hide) li.hidden = hide;
        if (!r) return;
        var st = stateOf(r), ids = planIds(pf, x), box = li.querySelector('.bp-pl__rowinfo');
        var h = '<span class="bp-pl__state is-' + st + '"><i></i>' + esc(L['st_' + st]) + '</span><span class="bp-pl__meta">' + esc(schedText(r) + (ids.length > 1 ? ' \u00b7 ' + T('shared_n', { n: ids.length }) : '')) + '</span>' + actBtn(r, st, 'r', true) +
          (isPlan(pf) && ids.length > 1 ? '<button type="button" class="bp-pl__link" data-plan-unplan="' + esc(x.h) + '" data-k="up-' + esc(x.h) + '">' + esc(L.unplan) + '</button>' : '');
        if (!box) { box = document.createElement('div'); box.className = 'bp-pl bp-pl__rowinfo'; li.appendChild(box); }
        if (box.innerHTML !== h) box.innerHTML = h;
      });
      var foot = mrBody.querySelector('.bp-mr__foot');       // say which plan the total and the button cover
      if (foot) {
        var nb = S.rows.filter(function (r) { return inGoal(r) && fIn(r) && !r.x.o && r.v.available; }).length, st2 = T(nb === 1 ? 'sub_scope_1' : 'sub_scope_n', { name: isPlan(pf) ? T('tpl_title', { goal: scopeName(pf) }) : S.goal === 'all' && ((S.fcat && S.fcat !== 'all') || (S.fsel || []).length) ? (function () { var vis = (S.fsel || []).filter(function (c) { return c === 'base' || !S.fcat || S.fcat === 'all' || areaOfGoal(c) === S.fcat; }); return vis.length ? vis.map(function (c) { return c === 'base' ? L.base_plan : goalLabel(c); }).join(', ') : L.all_goals; })() + (S.fcat && S.fcat !== 'all' ? ' \u00b7 ' + L['f_' + S.fcat] : '') : scopeName(pf), n: nb });
        var sl = foot.querySelector('.bp-pl__scope'); if (!sl) { sl = document.createElement('p'); sl.className = 'bp-pl__scope'; foot.insertBefore(sl, foot.firstChild); }
        if (sl.textContent !== st2) sl.textContent = st2;
      }
      var rowsAll = mrBody.querySelectorAll('.bp-mr__row[data-i]'), intro = mrTop.querySelector('[data-plan-pintro]');       // a plan with no product yet: say so instead of showing an empty list
      if (intro) intro.textContent = S.goal !== 'all' && S.pstep === 'all' && rowsAll.length && !mrBody.querySelector('.bp-mr__row[data-i]:not([hidden])') ? L.none_goal_routine : L.routine_intro;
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
    function unlockStats(rows) {
      rows = rows || S.rows;
      var o = { total: rows.length, own: 0, locked: [], cart: [], ordered: [] };
      rows.forEach(function (r) { var st = stateOf(r); if (st === 'own') o.own++; else o[st].push(r); });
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
    function unlockHtml(pf) {          // how much of the selected plan (or of all plans) is unlocked, and the one-tap ways to finish it
      var u = unlockStats(S.rows.filter(inGoal)); if (!u.total) return '';
      var left = u.locked.length + u.cart.length, sub = u.own === u.total ? L.u_sub_all : (u.ordered.length ? T('u_sub_way', { n: u.ordered.length }) + ' ' : '') + (left ? T('u_sub_left', { n: left }) : '');
      var sum = u.buy.reduce(function (a, r) { return a + r.v.price * (r.x.q || 1); }, 0);
      return '<div class="bp-pl__card bp-pl__ucard"><div class="bp-pl__cardh"><p class="bp-pl__kick2">' + esc(scopeName(pf)) + '</p><span>' + esc(T('u_count', { n: u.own, t: u.total })) + '</span></div>' +
        '<div class="bp-pl__bar" role="img" aria-label="' + esc(T('u_head', { n: u.own, t: u.total })) + '"><i class="is-low" style="width:' + Math.round(u.own * 100 / u.total) + '%"></i></div><p class="bp-pl__p">' + esc(sub) + '</p>' +
        (u.buy.length || u.cart.length ? '<div class="bp-pl__acts">' + (u.buy.length ? '<button type="button" class="bp-pl__go" data-plan-unlock-all data-k="u-all">' + esc(T(u.buy.length === 1 ? 'u_rest1' : 'u_rest', { n: u.buy.length, price: money(sum) })) + '</button>' : '') +
        (u.cart.length ? '<a class="bp-pl__btn bp-pl__btn--a" href="' + esc(root + 'cart') + '" data-k="u-cart">' + esc(T('u_checkout', { n: u.cart.length })) + '</a>' : '') + '</div>' : '') +
        '<p class="bp-pl__status" role="status">' + esc(S.sheet ? '' : S.msg) + '</p></div>';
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
    function onDay(r, d) { return r.p.step !== 6 || d.getDay() === 0 || d.getDay() === 3; }       // weekly care: Wednesdays and Sundays; everything else every day
    function listFor(time, d) { d = d || new Date(); return S.rows.filter(function (r) { var t = timeOf(r); return (t === 'both' || t === time) && onDay(r, d); }); }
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
        var lr = {}, nr = 0;           // per routine [done, total], so the dashboard calendar and streak can follow the pills
        activeGoals(p).forEach(function (g) { var n = [0, 0]; ['am', 'pm'].forEach(function (t) { var arr = d[t === 'am' ? 'a' : 'p']; listFor(t).forEach(function (r) { if (counted(r) && planIds(p, r.x).indexOf(g.c) >= 0) { n[1]++; if (arr.indexOf(r.x.h) >= 0) n[0]++; } }); }); if (n[1]) { lr[g.c] = n; nr++; } });
        p.logr = p.logr && typeof p.logr === 'object' ? p.logr : {};
        if (nr) p.logr[d.d] = lr; else delete p.logr[d.d];
        var rk = Object.keys(p.logr).sort();
        while (rk.length > 45) delete p.logr[rk.shift()];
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
      var named = goalsOf(PF || profile() || {}).filter(function (g) { return g.c === c; })[0];       // a plan the customer renamed
      if (named && named.n) return named.n;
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
    function emptyHtml() { return '<div class="bp-pl__empty"><h2>' + esc(L.empty_h) + '</h2><p class="bp-pl__p">' + esc(L.empty_p) + '</p><button type="button" class="bp-pl__go" data-plan-goals-open data-k="goals-add3">' + esc(L.add_goal) + '</button><a class="bp-pl__btn bp-pl__btn--a" href="' + esc(DISCOVER) + '">' + esc(L.go_discover) + '</a></div>'; }
    function nextHtml(pf, I) {         // on today's page of the calendar: the routine to do now, with the guided player
      var nt = nextTime(I), H = history(pf);
      if (!nt) return I.amT + I.pmT ? '<div class="bp-pl__next"><span class="bp-pl__kick">' + esc(L.t_today) + '</span><strong>' + esc(L.done_title) + '</strong><span>' + esc(H.streak > 1 ? T('streak_line', { n: H.streak }) : L.done_text) + '</span></div>' : '';
      var dn = I.day[nt === 'am' ? 'a' : 'p'], left = listFor(nt).filter(function (r) { return counted(r) && dn.indexOf(r.x.h) < 0; }), gs = {};
      left.forEach(function (r) { goalsFor(pf, r.x.h).forEach(function (n) { gs[n] = 1; }); });
      var k = Object.keys(gs).length;
      return '<div class="bp-pl__next"><span class="bp-pl__kick">' + esc(L.next_up) + '</span><strong>' + esc(L['next_' + nt]) + '</strong><span>' + esc(T(k > 1 ? 'next_text' : k ? 'next_text1' : 'next_text0', { n: left.length, k: k })) + '</span>' +
        '<button type="button" class="bp-pl__nextgo" data-plan-start="' + nt + '" data-k="start">' + esc(L.start) + '</button></div>';
    }
    function lowHtml() {               // on Products: what is running low, with one button to restock
      var low = shelf().filter(function (o) { return o.state === 'low' && unlocked(o.r) && inGoal(o.r); }), can = low.filter(function (o) { return o.r.v.available; }).length;
      return low.length ? '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.low_h) + '</h3></div>' + low.map(function (o) { return '<p class="bp-pl__p"><b>' + esc(o.r.p.title) + '</b> \u00b7 ' + esc(leftText(o)) + '</p>'; }).join('') +
        (can ? '<button type="button" class="bp-pl__btn" data-plan-restock data-k="restock">' + esc(T('restock', { n: can })) + '</button>' : '') + '<p class="bp-pl__status" role="status">' + esc(S.msg) + '</p></div>' : '';
    }

    /* ---- Discover: starter plans by Korean Care, one per skin goal ---- */
    function goPlan(c, focus, keep) {  // choose a plan. From the list the open tab stays (Products, Progress, Calendar or Settings); from Discover it opens on Products
      var changed = S.goal !== c; if (changed) S.pstep = 'all';
      S.goal = c; if (!keep) S.tab = 'plan'; S.open = null; S.pubMsg = ''; S.sheet = null; S.msg = ''; render(focus || '');
      if (changed) document.dispatchEvent(new CustomEvent('bp:routine'));       // the product list recounts its total and its order for this plan
    }
    function headHtml(pf) {            // above the tabs: the plan chosen in the list (or all plans, or Essentials)
      var g = activeGoals(pf).filter(function (x) { return x.c === S.goal; })[0], src = g && g.src, t = src && src.k === 'official';       // src: the Discover plan this one was copied from
      var rows = S.rows.filter(inGoal), total = rows.reduce(function (a, r) { return a + r.v.price * (Number(r.x.q) || 1); }, 0), have = rows.filter(unlocked).length;
      var label = g ? goalLabel(g.c) : '';
      if (!g && !rows.length && !activeGoals(pf).length) return '';
      return '<div class="bp-pl__card bp-pl__head"><span class="bp-pl__tag">' + esc(g ? (t ? L.tpl_by : src ? T('src_from', { name: src.by || L.src_comm }) : L.tpl_own_k) : L.pl_yours) + '</span>' + (g && g.pub ? '<span class="bp-pl__tag bp-pl__tag--pub">' + esc(L.pub_tag) + '</span>' : '') + '<h2 class="bp-pl__wizh">' + esc(g ? (g.n || T('tpl_title', { goal: label })) : scopeName(pf)) + '</h2>' +
        (t && !g.n ? '<p class="bp-pl__p">' + esc(T('tpl_desc', { goal: label.toLowerCase() })) + '</p>' : '') +
        '<p class="bp-pl__left">' + esc(g ? T('tpl_meta', { n: rows.length, price: money(total), w: g.w }) : T('pl_meta', { n: rows.length, price: money(total) })) + '</p>' +
        (rows.length ? '<p class="bp-pl__p">' + esc(T('pl_have', { n: have, t: rows.length })) + '</p>' : '') + '</div>';
    }
    /* ---- the steps of the product list. One plan: the steps of its track (skin, make-up, hair & body); a step with no
       product yet is a dashed pill that opens the suggestions for it. All plans / Essentials: the routine steps in use ---- */
    function planTrack() { return isPlan(PF || profile() || {}) ? track(S.goal) : null; }
    function stepKey(r) { var tr = planTrack(); if (!tr) return String(r.p.step); var i = tr.idx(r.x.h); return i >= 0 ? 't' + i : 'o'; }
    function planSteps() {
      var tr = planTrack(), rows = S.rows.filter(inGoal), seen = {}, steps = [];
      rows.forEach(function (r) { var k = stepKey(r); seen[k] = (seen[k] || 0) + 1; });
      if (!tr) {
        rows.forEach(function (r) { var k = stepKey(r); if (seen[k] > 0) { steps.push({ k: k, n: Number(r.p.step) || 99, label: stepName(r) }); seen[k] = -1; } });
        return steps.sort(function (a, b) { return a.n - b.n; });
      }
      var need = tr.id === 'hb' ? [tr.k.sec === 'body' ? 1 : 0] : null;       // a hair plan needs hair care, a body plan body care; the other hair & body steps only show once they hold a product
      for (var i = 0; i < tr.n; i++) { if (seen['t' + i]) steps.push({ k: 't' + i, label: tr.title(i) }); else if (!need || need.indexOf(i) >= 0) steps.push({ k: 'm' + i, label: tr.title(i), miss: i }); }
      if (seen.o) steps.push({ k: 'o', label: L.step_9 });
      return steps;
    }
    function pendingHtml(i, gc, pcs, title) {          // the suggestions for a step not covered yet: best match first, eight to a page. gc: the goal the products are ranked for; pcs: the plans that receive the product
      gc = gc || S.goal; var tr = track(gc), all = (stepTop(gc) || [])[i] || [], pages = Math.max(1, Math.ceil(all.length / WPER)), pg = Math.min(pages - 1, Math.max(0, S.ppage || 0)), waiting = false;
      S.ppage = pg;
      var rows = all.slice(pg * WPER, pg * WPER + WPER).map(function (c, n) {
        var pr = GAPROW[c.h];
        if (pr === undefined) { GAPROW[c.h] = null; load(c.h).then(function (x) { GAPROW[c.h] = x || false; if (S.tab === 'plan' || S.goal === 'all') render(); }); }
        if (pr === null || pr === undefined) { waiting = true; return ''; }
        var v = pr && pr.variants.filter(function (q) { return q.available; })[0]; if (!v) return '';
        var h = esc(c.h), tgt = c.t ? T('sh_target', { goal: goalLabel(gc).toLowerCase() }) : '';
        return '<div class="bp-pl__steprow"><a class="bp-pl__step" href="' + esc(pr.url) + '">' + (pr.image ? '<img src="' + esc(pr.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') +
          '<span class="bp-pl__st">' + (pg === 0 && n === 0 ? '<em class="bp-pl__best">' + esc(L.best_k) + '</em>' : '') + '<b>' + esc(pr.title) + '</b><small>' + esc([money(v.price), v.pack, c.lv ? L['lv_' + c.lv] : '', tgt].filter(Boolean).join(' \u00b7 ')) + '</small></span></a>' +
          '<button type="button" class="bp-pl__btn" data-plan-add="' + h + '" data-v="' + v.id + '" data-w="' + (Number(v.weeks) || 0) + '"' + (pcs ? ' data-pc="' + esc(pcs.join(',')) + '"' : '') + ' data-k="pa-' + h + '">' + esc(L.add_this) + '</button></div>';
      }).join('');
      var pager = pages > 1 ? '<div class="bp-pl__pager"><button type="button" class="bp-pl__btn" data-plan-ppage="-1" data-k="ppg-prev"' + (pg ? '' : ' disabled') + '>' + esc(L.pg_prev) + '</button><span>' + esc(T('pg_of', { i: pg + 1, n: pages, t: all.length })) + '</span>' +
        '<button type="button" class="bp-pl__btn" data-plan-ppage="1" data-k="ppg-next"' + (pg < pages - 1 ? '' : ' disabled') + '>' + esc(L.pg_next) + '</button></div>' : '';
      return '<div class="bp-pl__pending"><p class="bp-pl__kick2">' + esc(L.pend_k) + '</p><h3>' + esc(title || T('gap_no', { name: tr ? tr.noun(i) : '' })) + '</h3><p class="bp-pl__p">' + esc(pcs && pcs.length > 1 ? T('f_add_n', { plans: pcs.map(goalLabel).join(', ') }) : L.pend_x) + '</p>' +
        '<div class="bp-pl__card bp-pl__wizstep">' + (rows || '<p class="bp-pl__p">' + esc(waiting || !stepTop(gc) ? L.no_picks : L.ws_none) + '</p>') + '</div>' + pager + '</div>';
    }
    /* ---- All plans (design F): every plan merged into one morning and one evening sequence, by area (skin, hair, make-up, body).
       Each product appears once with a dot per plan; a step no plan of the area covers is a dashed row that opens its suggestions ---- */
    var PCOL = ['#5B8DEF', '#E0A030', '#3FB28F', '#D97FA0', '#8C6BC8', '#D0715A'], AREAS = ['skin', 'hair', 'makeup', 'body'];
    var MKT = ['Primer', 'Base makeup', 'Concealer & setting', 'Blush & cheek', 'Eye & brow makeup', 'Lip makeup'], BDT = ['Body care', 'Fragrance', 'Nails'];
    var NEED = { skin: [0, 1, 2, 3, 4], makeup: [0, 1, 2, 3, 4, 5], hair: [0], body: [0] };
    function planCol(c) { var i = -1; activeGoals(PF || profile() || {}).forEach(function (g, n) { if (g.c === c) i = n; }); return i < 0 ? '#8E9BB0' : PCOL[i % PCOL.length]; }
    function areaOfGoal(c) { var k = goalKey(c); return !k ? '' : k.col === 5 ? 'skin' : k.sec === 'makeup' ? 'makeup' : k.sec === 'hair' ? 'hair' : 'body'; }
    function areaStep(r) {             // [area, step] of a product, from its routine step or its product type
      var D = window.BPProfile && window.BPProfile._D, row = D && D.p && D.p[r.x.h], t = row && row[1] >= 0 ? (D.tax.types || [])[row[1]] : r.p.type;
      var st = row ? row[2] : (r.p.step >= 1 && r.p.step <= 6 ? r.p.step - 1 : -1);
      if (st >= 0 && st <= 5) return ['skin', st];
      if (MKT.indexOf(t) >= 0) return ['makeup', MKT.indexOf(t)];
      if (t === 'Hair care') return ['hair', 0];
      if (BDT.indexOf(t) >= 0) return ['body', BDT.indexOf(t)];
      return ['skin', 6];
    }
    function areaStepName(a, i) {
      if (a === 'skin') return i < 5 ? String(L['step_' + (i + 1)] || '').split(' · ').pop() : i === 5 ? L.step_6 : L.f_other;
      if (a === 'makeup') return (L.mk_steps || [])[i] || '';
      return (L.hb_steps || [])[a === 'hair' ? 0 : i + 1] || '';
    }
    function fSel(r) {                 // the routines picked with the pills (none picked: all of them); 'base' is Essentials
      var sel = S.fsel || []; if (!sel.length) return true;
      var ids = planIds(PF || profile() || {}, r.x);
      return ids.length ? ids.some(function (c) { return sel.indexOf(c) >= 0; }) : sel.indexOf('base') >= 0;
    }
    function fIn(r) { return S.goal !== 'all' || ((!S.fcat || S.fcat === 'all' || areaStep(r)[0] === S.fcat) && fSel(r)); }
    function fData(useSel) {
      var pf = PF || profile() || {}, gl = activeGoals(pf), plansIn = {}, have = {}, one = useSel && S.goal !== 'all', sel = one ? [S.goal] : useSel ? S.fsel || [] : [];
      gl.forEach(function (g) { var a = areaOfGoal(g.c); if (a && (!sel.length || sel.indexOf(g.c) >= 0)) (plansIn[a] = plansIn[a] || []).push(g); });
      S.rows.forEach(function (r) { if (one ? planIds(pf, r.x).indexOf(S.goal) < 0 : useSel && !fSel(r)) return; var as = areaStep(r); have[as[0]] = have[as[0]] || {}; (have[as[0]][as[1]] = have[as[0]][as[1]] || []).push(r); });
      var areas = AREAS.filter(function (a) { return plansIn[a] || have[a]; });
      var pend = {}; areas.forEach(function (a) { pend[a] = plansIn[a] ? NEED[a].filter(function (i) { return !(have[a] && have[a][i]); }) : []; });
      return { pf: pf, plansIn: plansIn, have: have, areas: areas, pend: pend };
    }
    function fHtml() {
      var F = fData(false), pf = F.pf;
      S.fsel = (S.fsel || []).filter(function (c) { return c === 'base' || activeGoals(pf).some(function (g) { return g.c === c; }); });
      var G = fData(true), sel = S.fsel;
      if (S.fcat && S.fcat !== 'all' && F.areas.indexOf(S.fcat) < 0) S.fcat = 'all';
      var cat = S.fcat || 'all', inScope = cat === 'all' ? F.areas : [cat], totalPend = 0;
      F.areas.forEach(function (a) { totalPend += (G.pend[a] || []).length; });
      var tabs = F.areas.length > 1 ? '<div class="bp-pl__chips bp-pl__fcats" role="group" aria-label="' + esc(L.f_label) + '">' + ['all'].concat(F.areas).map(function (a) {
        var np = a === 'all' ? activeGoals(pf).length : (F.plansIn[a] || []).length, pd = a === 'all' ? totalPend : (G.pend[a] || []).length;
        return '<button type="button" data-plan-fcat="' + a + '" data-k="fc-' + a + '" aria-pressed="' + (cat === a) + '">' + esc(L['f_' + a]) + (np ? '<span class="bp-pl__fn">' + np + '</span>' : '') +
          (pd ? '<span class="bp-pl__fpend" aria-label="' + esc(T(pd === 1 ? 'ps_left_1' : 'ps_left_n', { n: pd })) + '">' + pd + '</span>' : '') + '</button>'; }).join('') + '</div>' : '';
      // one pill per routine in the area: picking pills narrows everything below to those routines, combined, each product once
      var inArea = function (r) { return cat === 'all' || areaStep(r)[0] === cat; };
      var gls = activeGoals(pf).filter(function (g) { return inScope.indexOf(areaOfGoal(g.c)) >= 0; }), essN = S.rows.filter(function (r) { return inArea(r) && !planIds(pf, r.x).length; }).length;
      var pill = function (c, label, col, n) { var on = sel.indexOf(c) >= 0;
        return '<button type="button" class="bp-pl__rpill" style="--rc:' + col + '" data-plan-fsel="' + esc(c) + '" data-k="fs-' + esc(c) + '" aria-pressed="' + on + '"><i aria-hidden="true"></i>' + esc(label) + '<span class="bp-pl__rn">' + n + '</span></button>'; };
      var legend = gls.length + (essN ? 1 : 0) > 1 ? '<div class="bp-pl__rpills" role="group" aria-label="' + esc(L.f_pick) + '"><span class="bp-pl__kick2">' + esc((function () { var nv = sel.filter(function (c) { return c === 'base' || gls.some(function (g) { return g.c === c; }); }).length; return nv ? T(nv === 1 ? 'f_sel_1' : 'f_sel_n', { n: nv }) : L.f_pick; })()) + '</span>' +
        gls.map(function (g) { return pill(g.c, goalLabel(g.c), planCol(g.c), S.rows.filter(function (r) { return inArea(r) && planIds(pf, r.x).indexOf(g.c) >= 0; }).length); }).join('') + (essN ? pill('base', L.base_plan, '#8E9BB0', essN) : '') +
        (sel.length ? '<button type="button" class="bp-pl__link" data-plan-fclear data-k="fs-clear">' + esc(L.f_clear) + '</button>' : '') + '</div>' : '';
      var open = '', om = /^([a-z]+)(\d+)$/.exec(S.fopen || '');
      if (om && inScope.indexOf(om[1]) >= 0 && (G.pend[om[1]] || []).indexOf(Number(om[2])) >= 0) {
        var oa = om[1], oi = Number(om[2]), pls = (G.plansIn[oa] || []).map(function (g) { return g.c; });
        open = pendingHtml(oa === 'body' ? 1 : oi, pls[0], pls, T('f_miss_t', { step: areaStepName(oa, oi) }));
      } else S.fopen = null;
      var cols = [['am', L.f_am], ['pm', L.f_pm]].map(function (t) {
        var items = '', n = 0, from = {};
        inScope.forEach(function (a) {
          var h = '', steps = [], have = G.have[a] || {}, pendA = G.pend[a] || [];
          Object.keys(have).forEach(function (k) { steps.push(Number(k)); }); pendA.forEach(function (i) { if (steps.indexOf(i) < 0) steps.push(i); });
          steps.sort(function (x, y) { return x - y; }).forEach(function (i) {
            if (pendA.indexOf(i) >= 0) {
              var amOnly = a === 'makeup' || (a === 'skin' && i === 4), lack = G.plansIn[a] || [];
              if (t[0] === 'pm' && amOnly) return;
              h += '<button type="button" class="bp-pl__fmiss" data-plan-fopen="' + a + i + '" data-k="fo-' + t[0] + a + i + '" aria-expanded="' + (S.fopen === a + i) + '"><span class="bp-pl__fnode is-miss" aria-hidden="true">+</span><span>' + esc(T('f_miss', { step: areaStepName(a, i), area: L['f_' + a].toLowerCase() })) + '</span><small>' + esc(lack.length > 1 ? T('f_need_n', { n: lack.length }) : T('f_need_1', { plan: lack[0] ? goalLabel(lack[0].c) : '' })) + '</small></button>';
              return;
            }
            (have[i] || []).forEach(function (r) {
              var tm = timeOf(r); if (tm !== 'both' && tm !== t[0]) return;
              var ids = planIds(pf, r.x).filter(function (c) { return !sel.length || sel.indexOf(c) >= 0; }), st = stateOf(r); n++; ids.forEach(function (c) { from[c] = 1; });
              h += '<div class="bp-pl__frow"><span class="bp-pl__fnode' + (unlocked(r) ? ' is-on' : '') + '" aria-hidden="true">' + n + '</span><button type="button" class="bp-pl__fimg" data-plan-sheet="' + esc(r.x.h) + '" data-k="fi-' + t[0] + esc(r.x.h) + '" aria-label="' + esc(r.p.title) + '">' + thumb(r, 'bp-pl__lock') + '</button>' +
                '<span class="bp-pl__ft"><span class="bp-pl__kick2">' + esc(areaStepName(a, i)) + (r.p.step === 6 ? ' · ' + esc(L.f_twice) : '') + '</span><b>' + esc(r.p.title) + '</b><span class="bp-pl__fdots">' + (ids.length ? ids : ['']).map(function (c) { return '<i style="background:' + (c ? planCol(c) : '#8E9BB0') + '" title="' + esc(c ? goalLabel(c) : L.base_plan) + '"></i>'; }).join('') +
                '<small>' + esc(ids.length > 1 ? T('f_plans_n', { n: ids.length }) : ids.length ? goalLabel(ids[0]) : L.base_plan) + '</small></span></span>' + actBtn(r, st, 'f' + t[0], true) + '</div>';
            });
          });
          if (h) items += (inScope.length > 1 ? '<p class="bp-pl__kick2 bp-pl__fhead">' + esc(L['f_' + a]) + '</p>' : '') + h;
        });
        var nf = Object.keys(from).length;
        return '<div class="bp-pl__fcol"><div class="bp-pl__cardh"><h3>' + esc(t[1]) + '</h3><span>' + esc(T(n === 1 ? 'f_count_1' : 'f_count_n', { n: n }) + (nf ? ' · ' + T(nf === 1 ? 'f_from_1' : 'f_from_n', { n: nf }) : '')) + '</span></div>' + (items || '<p class="bp-pl__p">' + esc(L.f_none_t) + '</p>') + '</div>';
      }).join('');
      var rowsN = S.rows.filter(fIn).length;
      return '<div class="bp-pl__prodh"><h3>' + esc(L.t_routine) + '</h3><span>' + (rowsN || '') + '</span></div><p class="bp-pl__intro">' + esc(L.f_intro) + '</p>' + tabs + legend + open + '<div class="bp-pl__fcols">' + cols + '</div>' +
        '<div class="bp-pl__prodh bp-pl__fmanage"><h3>' + esc(L.f_manage) + '</h3></div><p class="bp-pl__intro" data-plan-pintro>' + esc(L.f_manage_x) + '</p>';
    }
    function mrTopHtml() {             // above the product list: heading, the step pills, and the suggestions of a pending step
      if (S.goal === 'all') return fHtml();
      var rows = S.rows.filter(inGoal), steps = planSteps(), miss = steps.filter(function (s) { return s.miss != null; }), cur = steps.filter(function (s) { return s.k === S.pstep; })[0];
      if (S.pstep !== 'all' && !cur) {        // the step just got its first product: stay on it, now as a covered step
        var was = /^m(\d+)$/.exec(S.pstep), now = was && steps.filter(function (s) { return s.k === 't' + was[1]; })[0];
        S.pstep = now ? now.k : 'all'; cur = now || null;
      }
      var tr = planTrack();
      return '<div class="bp-pl__prodh"><h3>' + esc(L.t_routine) + '</h3><span>' + (rows.length || '') + '</span></div><p class="bp-pl__intro" data-plan-pintro>' + esc(L.routine_intro) + '</p>' +
        (tr ? '<p class="bp-pl__left bp-pl__pleft">' + esc(miss.length ? T(miss.length === 1 ? 'ps_left_1' : 'ps_left_n', { n: miss.length }) : L.ps_done) + '</p>' : '') +
        (steps.length > 1 || miss.length ? '<div class="bp-pl__chips bp-pl__psteps" role="group" aria-label="' + esc(L.ps_label) + '">' + [{ k: 'all', label: L.ps_all }].concat(steps).map(function (s) {
          return '<button type="button" class="' + (s.miss != null ? 'is-pending' : '') + '" data-plan-pstep="' + esc(s.k) + '" data-k="ps-' + esc(s.k) + '" aria-pressed="' + (S.pstep === s.k) + '">' + (s.miss != null ? '<i aria-hidden="true">+</i>' : '') + esc(s.label) + (s.miss != null ? '<span class="visually-hidden"> \u00b7 ' + esc(L.pend_k) + '</span>' : '') + '</button>'; }).join('') + '</div>' : '') +
        (cur && cur.miss != null ? pendingHtml(cur.miss, S.goal, [S.goal]) : '');
    }
    /* ---- a plan that is being built: which of the five steps it does not cover yet, with the best match for each ---- */
    var SB = {}, GAPROW = {};
    function track(c) {                // the steps a plan is built along: the five skincare steps, the six make-up steps, or hair & body. Make-up and hair & body steps follow the product type, as on the home page
      var D = window.BPProfile && window.BPProfile._D, k = goalKey(c); if (!D || !D.p || !k) return null;
      if (k.col === 5) return { id: 'skin', n: 5, k: k, idx: function (h) { var r = D.p[h]; return r && r[2] >= 0 && r[2] <= 4 ? r[2] : -1; }, title: function (i) { return L['step_' + (i + 1)]; }, noun: function (i) { return (L.gap_names || [])[i] || ''; } };
      var mk = k.sec === 'makeup', types = (mk ? ['Primer', 'Base makeup', 'Concealer & setting', 'Blush & cheek', 'Eye & brow makeup', 'Lip makeup'] : ['Hair care', 'Body care', 'Fragrance', 'Nails']).map(function (t) { return (D.tax.types || []).indexOf(t); });
      var names = L[mk ? 'mk_steps' : 'hb_steps'] || [], nouns = L[mk ? 'mk_names' : 'hb_names'] || [];
      return { id: mk ? 'makeup' : 'hb', n: types.length, k: k, idx: function (h) { var r = D.p[h]; return r && r[1] >= 0 ? types.indexOf(r[1]) : -1; }, title: function (i) { return T('step_n', { i: i + 1, name: names[i] || '' }); }, noun: function (i) { return nouns[i] || ''; } };
    }
    function stepTop(c) {              // per step of the plan's track, every product of the step, those that match the goal first
      var D = window.BPProfile && window.BPProfile._D, tr = track(c); if (!tr) return null;
      var k = tr.k, pf = profile() || {}, sig = c + JSON.stringify([pf.skin_type, pf.concerns, pf.avoid, pf.groups, pf.budget, pf.types]);
      if (SB[sig]) return SB[sig];
      var by = [], mix = function (t) { var x = 7; for (var j = 0; j < t.length; j++) x = (x * 31 + t.charCodeAt(j)) | 0; return x; };
      for (var n = 0; n < tr.n; n++) by.push([]);
      Object.keys(D.p).forEach(function (h) {
        var r = D.p[h], st = tr.idx(h); if (st < 0 || !r[3]) return;
        var e = window.BPProfile.evaluate(h); if (!e || e.alerts.length || e.level === 'allergen' || (tr.id === 'skin' && (!e.cosmetic || e.level === 'review'))) return;
        var t = (r[k.col] || []).indexOf(k.i) >= 0;
        by[st].push({ h: h, t: t, rs: (e.reasons || []).slice(0, 3), lv: e.level === 'great' || e.level === 'good' ? e.level : '', s: (t ? 3 : 0) + (e.level === 'great' ? 2 : e.level === 'good' ? 1 : 0) + (r[4] === 0 ? 0.5 : 0) + (pf.budget && r[3] <= pf.budget ? 0.5 : 0) });
      });
      return (SB[sig] = by.map(function (l) { return l.sort(function (a, b) { return b.s - a.s || mix(a.h) - mix(b.h); }); }));
    }
    function stepBest(c) { var t = stepTop(c); return t && t.map(function (l) { return l[0] ? l[0].h : null; }); }
    function gapsHtml(c) {
      var sb = stepBest(c), tr = sb && track(c); if (!tr) return '';
      var have = {}, all = []; S.rows.forEach(function (r) { if (Array.isArray(r.x.g) && r.x.g.indexOf(c) >= 0) have[tr.idx(r.x.h) + 1] = 1; });
      for (var n = 1; n <= tr.n; n++) all.push(n);
      var cards = all.filter(function (st) { return !have[st] && sb[st - 1]; }).map(function (st) {
        var h = sb[st - 1], pr = GAPROW[h];
        if (pr === undefined) { GAPROW[h] = null; load(h).then(function (x) { GAPROW[h] = x || false; if (S.wiz) render(); }); }
        if (!pr) return '';
        var v = pr.variants.filter(function (q) { return q.available; })[0]; if (!v) return '';
        return '<div class="bp-pl__gap"><p class="bp-pl__kick2">' + esc(tr.title(st - 1)) + '</p><b>' + esc(T('gap_no', { name: tr.noun(st - 1) })) + '</b><div class="bp-pl__steprow"><a class="bp-pl__step" href="' + esc(pr.url) + '">' +
          (pr.image ? '<img src="' + esc(pr.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') + '<span class="bp-pl__st"><b>' + esc(pr.title) + '</b><small>' + esc([money(v.price), v.pack].filter(Boolean).join(' \u00b7 ')) + '</small></span></a></div>' +
          '<button type="button" class="bp-pl__btn" data-mr-add="' + esc(h) + '" data-v="' + v.id + '" data-w="' + (Number(v.weeks) || 0) + '" data-k="gap-' + st + '">' + esc(L.add_this) + '</button></div>';
      }).filter(Boolean);
      if (!cards.length) return '';
      return '<div class="bp-pl__card" data-plan-gaps><div class="bp-pl__cardh"><h3>' + esc(tr.id === 'skin' ? L.gap_h : L.gap_h2) + '</h3></div><p class="bp-pl__p">' + esc(tr.id === 'skin' ? L.gap_x : L.gap_x2) + '</p>' +
        (cards.length > 1 ? '<button type="button" class="bp-pl__btn" data-plan-gapall data-k="gap-all">' + esc(T('gap_all', { n: cards.length })) + '</button>' : '') + '<div class="bp-pl__gaps">' + cards.join('') + '</div></div>';
    }
    function nextUnlockHtml() {        // on today's page: the locked product that would add the most to the day
      var r = S.rows.filter(function (x) { return inGoal(x) && stateOf(x) === 'locked' && x.v.available; })[0]; if (!r) return '';
      var n = timeOf(r) === 'both' ? 2 : 1;
      return '<div class="bp-pl__card bp-pl__nextun"><button type="button" class="bp-pl__node" data-plan-sheet="' + esc(r.x.h) + '" data-k="n-' + esc(r.x.h) + '" aria-label="' + esc(r.p.title) + '">' + thumb(r, 'bp-pl__lock') + '</button><div><p class="bp-pl__kick2">' + esc(L.nu_k) + '</p><b>' + esc(r.p.title) + '</b><p class="bp-pl__meta">' + esc(T(n > 1 ? 'nu_x2' : 'nu_x1', {})) + '</p></div>' + actBtn(r, 'locked', 'nu') + '</div>';
    }

    /* ---- Calendar tab: the schedule by day, week or month ---- */
    function planRow(r) { return '<div class="bp-pl__steprow"><div class="bp-pl__step">' + (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') + '<span class="bp-pl__st"><b>' + esc(r.p.title) + '</b><small>' + esc(stepName(r)) + '</small></span></div></div>'; }
    function stepShort(r) { return String(stepName(r)).split('\u00b7').pop().trim(); }
    function calendarHtml(pf, I) {
      if (!S.rows.length) return emptyHtml();
      var today = new Date(), t = iso(today), day = S.cday ? fromIso(S.cday) : today, sel = iso(day), log = pf.log || {}, H = history(pf), h = '';
      var title = S.cview === 'month' ? fmtDate(day, { month: 'long', year: 'numeric' }) : S.cview === 'week' ? T('cal_week', { date: fmtDate(addDays(day, -((day.getDay() + 6) % 7)), { day: 'numeric', month: 'long' }) }) : fmtDate(day, { weekday: 'long', day: 'numeric', month: 'long' }) + (sel === t ? ' \u00b7 ' + L.t_today.toLowerCase() : '');
      h += '<div class="bp-pl__calhead"><div class="bp-pl__calnav"><button type="button" class="bp-pl__arrow" data-plan-cmove="-1" data-k="c-prev" aria-label="' + esc(L.cal_prev) + '">\u2039</button><h2 class="bp-pl__calh">' + esc(title) + '</h2><button type="button" class="bp-pl__arrow" data-plan-cmove="1" data-k="c-next" aria-label="' + esc(L.cal_next) + '">\u203a</button></div>' +
        '<div class="bp-pl__chips">' + ['day', 'week', 'month'].map(function (v) { return '<button type="button" data-plan-cview="' + v + '" data-k="cv-' + v + '" aria-pressed="' + (S.cview === v) + '">' + esc(L['cv_' + v]) + '</button>'; }).join('') + '</div></div>';
      var mon = addDays(day, -((day.getDay() + 6) % 7)), week = [0, 1, 2, 3, 4, 5, 6].map(function (i) { return addDays(mon, i); });
      var rowsOn = function (d) { return S.rows.filter(function (r) { return inGoal(r) && onDay(r, d); }); };
      if (S.cview === 'day') {
        h += '<div class="bp-pl__days">' + week.map(function (d) { var k = iso(d); return '<button type="button" class="' + (k === t ? 'is-today' : '') + '" data-plan-cday="' + k + '" data-k="cd-' + k + '" aria-pressed="' + (k === sel) + '"><small>' + esc(fmtDate(d, { weekday: 'short' })) + '</small><b>' + d.getDate() + '</b></button>'; }).join('') + '</div>';
        var st = sel > t ? 'future' : !H.first || sel < H.first ? 'before' : logState(log[sel]), e = log[sel];
        h += '<p class="bp-pl__p">' + esc(sel === t ? L.cal_today : sel > t ? L.cal_future : L['d_' + st] + (e && (st === 'all' || st === 'some') ? ' ' + T('d_counts', { a: e[0], at: e[1], p: e[2], pt: e[3] }) : '')) + '</p>';
        if (sel === t) h += nextHtml(pf, I) + nextUnlockHtml();
        var cols = '';
        ['am', 'pm'].forEach(function (time) {
          var rows = listFor(time, day).filter(inGoal);
          cols += '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L[time]) + '</h3><span>' + rows.length + '</span></div>' +
            (rows.length ? rows.map(function (r) { return sel === t || !unlocked(r) ? stepRow(r, time, I.day, pf) : planRow(r); }).join('') : '<p class="bp-pl__none">' + esc(L.none_time) + '</p>') + '</div>';
        });
        return h + '<div class="bp-pl__cols">' + cols + '</div>';
      }
      if (S.cview === 'week') {
        return h + '<div class="bp-pl__card"><div class="bp-pl__week">' + week.map(function (d) { var k = iso(d);
          return '<div class="bp-pl__wday' + (k === t ? ' is-today' : '') + '"><button type="button" data-plan-cday="' + k + '" data-k="cw-' + k + '" aria-label="' + esc(fmtDate(d, { weekday: 'long', day: 'numeric', month: 'long' })) + '"><small>' + esc(fmtDate(d, { weekday: 'short' })) + '</small><b>' + d.getDate() + '</b></button>' +
            rowsOn(d).map(function (r) { return '<span class="' + (unlocked(r) ? 'is-own' : '') + '" title="' + esc(r.p.title) + '">' + esc(stepShort(r)) + '</span>'; }).join('') + '</div>'; }).join('') + '</div>' +
          '<p class="bp-pl__legend"><span class="is-all"></span>' + esc(L.st_own) + '<span class="is-miss"></span>' + esc(L.st_locked) + '</p><p class="bp-pl__p">' + esc(L.cal_weeknote) + '</p></div>';
      }
      var first = new Date(day.getFullYear(), day.getMonth(), 1), n = new Date(day.getFullYear(), day.getMonth() + 1, 0).getDate(), cells = '', heads = '';
      for (var i = 0; i < 7; i++) heads += '<span class="bp-pl__wd">' + esc(fmtDate(addDays(mon, i), { weekday: 'narrow' })) + '</span>';
      for (var b = 0; b < (first.getDay() + 6) % 7; b++) cells += '<span></span>';
      for (var dn = 1; dn <= n; dn++) {
        var d2 = new Date(day.getFullYear(), day.getMonth(), dn), key = iso(d2), cs = key > t ? 'future' : !H.first || key < H.first ? 'before' : logState(log[key]), cnt = rowsOn(d2).length;
        cells += '<button type="button" class="bp-pl__cell bp-pl__cell--m is-' + cs + (key === t ? ' is-today' : '') + '" data-plan-cday="' + key + '" data-k="cm-' + key + '" aria-label="' + esc(fmtDate(d2, { weekday: 'long', day: 'numeric', month: 'long' }) + ': ' + T('cal_n', { n: cnt })) + '"><b>' + dn + '</b><small>' + cnt + '</small></button>';
      }
      return h + '<div class="bp-pl__card"><div class="bp-pl__grid">' + heads + cells + '</div><p class="bp-pl__legend"><span class="is-all"></span>' + esc(L.lg_all) + '<span class="is-some"></span>' + esc(L.lg_some) + '<span class="is-miss"></span>' + esc(L.lg_miss) + '</p><p class="bp-pl__p">' + esc(L.cal_monthnote) + '</p></div>';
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

    /* ---- My routines dashboard (design J), shown for "All routines" (S.goal === 'all'). Routine pills (S.fsel, several
       at a time; none = all) scope everything: the tiles, Today, Your routines, Calendar, Progress, the product list and
       the buying bar. One routine picked: its header with "Manage routine", which opens that routine's own page (the
       tabs Steps / Progress / Calendar / About, S.goal = the routine). Per-routine days come from p.logr (see tick). ---- */
    function dbSel(pf) { var gl = activeGoals(pf); if (S.goal !== 'all') return gl.some(function (g) { return g.c === S.goal; }) ? [S.goal] : []; S.fsel = (S.fsel || []).filter(function (c) { return gl.some(function (g) { return g.c === c; }); }); return S.fsel; }
    function dbIds(pf) { var s = dbSel(pf); return s.length ? s : activeGoals(pf).map(function (g) { return g.c; }); }
    function dbIn(pf, r) { var s = dbSel(pf); if (!s.length) return true; var ids = planIds(pf, r.x); return ids.some(function (c) { return s.indexOf(c) >= 0; }); }
    function dbArea(c) { return areaOfGoal(c) || 'skin'; }
    function dbIcon(d, n) { return '<svg width="' + (n || 20) + '" height="' + (n || 20) + '" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + d + '</svg>'; }
    var DBI = { sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>', moon: '<path d="M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z"/>', arrow: '<path d="M9 6l6 6-6 6"/>', back: '<path d="M15 6l-6 6 6 6"/>', bag: '<path d="M6 8h12l-1 12H7zM9 8a3 3 0 016 0"/>', plus: '<path d="M12 5v14M5 12h14"/>', flame: '<path d="M12 22c4 0 7-3 7-7 0-5-5-7-5-12-3 2-4 5-4 7-1-1-2-2-2-4-2 2-3 5-3 8 0 4 3 8 7 8z"/>' };
    function dbGoalState(pf, c, k) { var e = pf.logr && pf.logr[k] && pf.logr[k][c]; if (!e) return 'none'; return e[1] && e[0] >= e[1] ? 'all' : e[0] ? 'some' : 'miss'; }
    function dbToday(pf, c) {       // today, live: [done, total] of one routine (c) or of the selection
      var d = dayOf(pf), n = [0, 0];
      ['am', 'pm'].forEach(function (t) { var arr = d[t === 'am' ? 'a' : 'p']; listFor(t).forEach(function (r) { if (!counted(r)) return; if (c ? planIds(pf, r.x).indexOf(c) < 0 : !dbIn(pf, r)) return; n[1]++; if (arr.indexOf(r.x.h) >= 0) n[0]++; }); });
      return n;
    }
    function dbDay(pf, k) {          // 'all' | 'some' | 'miss' | 'none' (not tracked for this selection) | 'todo' (today, nothing yet)
      var t = iso(new Date()), sel = dbSel(pf);
      if (k === t) { var n = dbToday(pf); return n[1] && n[0] >= n[1] ? 'all' : n[0] ? 'some' : n[1] ? 'todo' : 'none'; }
      if (!sel.length) { var log = pf.log || {}, first = Object.keys(log).sort()[0]; return !first || k < first ? 'none' : logState(log[k]); }
      var st = sel.map(function (c) { return dbGoalState(pf, c, k); }).filter(function (v) { return v !== 'none'; });
      if (!st.length) return 'none'; if (st.every(function (v) { return v === 'all'; })) return 'all'; if (st.some(function (v) { return v === 'all' || v === 'some'; })) return 'some'; return 'miss';
    }
    function dbStreak(pf) { var n = 0, d = new Date(), st = dbDay(pf, iso(d)); if (st === 'all' || st === 'some') n++; for (var i = 1; i < 400; i++) { st = dbDay(pf, iso(addDays(d, -i))); if (st === 'all' || st === 'some') n++; else break; } return n; }
    function dbCover(rows, cls) { return '<span class="' + cls + '">' + rows.filter(function (r) { return r.p.image; }).slice(0, 3).map(function (r) { return '<img src="' + esc(r.p.image) + '" alt="" loading="lazy">'; }).join('') + '</span>'; }
    function dbWeek(g) { var w = weekOf(g); return { txt: g.r ? L.g_reviewed : T(g.p ? 'g_paused' : 'g_week', { w: w.w, n: g.w }), pct: Math.max(3, Math.round(w.pct)), review: fmtDate(addDays(fromIso(g.d), g.w * 7)) }; }
    function dbSec(k, title, meta, inner, fixed) {
      if (fixed) return '<section class="bp-db__sec"><div class="bp-db__sech"><b>' + esc(title) + '</b><span>' + esc(meta) + '</span></div><div class="bp-db__secb">' + inner + '</div></section>';
      var op = !!DB_OPEN[k];
      return '<section class="bp-db__sec"><button type="button" class="bp-db__sech" data-db-fold="' + k + '" data-k="db-f-' + k + '" aria-expanded="' + op + '"><b>' + esc(title) + '</b><span>' + esc(meta) + '</span>' + dbIcon(DBI.arrow, 18) + '</button>' + (op ? '<div class="bp-db__secb">' + inner + '</div>' : '') + '</section>';
    }
    function dbRow(pf, r, t, d) {     // a step of today: tick when owned, the price (opens the product) when it is not
      var on = d[t === 'am' ? 'a' : 'p'].indexOf(r.x.h) >= 0, st = stateOf(r), id = t + '-' + r.x.h;
      var dots = planIds(pf, r.x).map(function (c) { return '<i style="background:' + planCol(c) + '" title="' + esc(goalLabel(c)) + '"></i>'; }).join('');
      var img = r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" width="48" height="48" loading="lazy">' : '<span class="bp-pl__noimg"></span>';
      var txt = '<span class="bp-db__rt"><small>' + esc(stepShort(r)) + '</small><b>' + esc(r.p.title) + '</b><span class="bp-db__dots">' + dots + '</span></span>';
      if (st !== 'own') return '<div class="bp-db__row is-locked"><span class="bp-db__lock" aria-hidden="true">' + LOCK + '</span><span class="bp-db__img">' + img + '</span>' + txt + actBtn(r, st, 'db' + t, true) + '</div>';
      return '<label class="bp-db__row' + (on ? ' is-on' : '') + '"><input type="checkbox" data-plan-tick="' + t + '" data-h="' + esc(r.x.h) + '" data-k="db-t-' + esc(id) + '"' + (on ? ' checked' : '') + '><span class="bp-db__check" aria-hidden="true"></span><span class="bp-db__img">' + img + '</span>' + txt + '</label>';
    }
    function dbTodayHtml(pf) {
      var d = dayOf(pf), t = S.dtime || (new Date().getHours() < 15 ? 'am' : 'pm'), G = fData(true), h = '';
      var cnt = function (tm) { return listFor(tm).filter(function (r) { return counted(r) && dbIn(pf, r); }).length; };
      h += '<div class="bp-db__seg" role="tablist">' + [['am', L.f_am, DBI.sun], ['pm', L.f_pm, DBI.moon]].map(function (o) { return '<button type="button" role="tab" aria-selected="' + (t === o[0]) + '" data-db-time="' + o[0] + '" data-k="db-time-' + o[0] + '">' + dbIcon(o[2], 16) + esc(o[1]) + ' <span>' + cnt(o[0]) + '</span></button>'; }).join('') + '</div>';
      var open = '', om = /^([a-z]+)(\d+)$/.exec(S.fopen || '');
      if (om && (G.pend[om[1]] || []).indexOf(Number(om[2])) >= 0) { var pls = (G.plansIn[om[1]] || []).map(function (g) { return g.c; }); open = pendingHtml(om[1] === 'body' ? 1 : Number(om[2]), pls[0], pls, T('f_miss_t', { step: areaStepName(om[1], Number(om[2])) })); } else S.fopen = null;
      var items = [];
      G.areas.forEach(function (a) {
        var have = G.have[a] || {}, pend = G.pend[a] || [], steps = [];
        Object.keys(have).forEach(function (k) { steps.push(Number(k)); }); pend.forEach(function (i) { if (steps.indexOf(i) < 0) steps.push(i); });
        steps.sort(function (x, y) { return x - y; }).forEach(function (i) {
          if (pend.indexOf(i) >= 0) { if (t === 'pm' && (a === 'makeup' || (a === 'skin' && i === 4))) return;
            items.push('<button type="button" class="bp-db__miss" data-plan-fopen="' + a + i + '" data-k="db-fo-' + a + i + '" aria-expanded="' + (S.fopen === a + i) + '"><span class="bp-db__plus" aria-hidden="true">' + dbIcon(DBI.plus, 18) + '</span><span class="bp-db__rt"><b>' + esc(T('db_add_step', { step: areaStepName(a, i) })) + '</b><small>' + esc((G.plansIn[a] || []).map(function (g) { return goalLabel(g.c); }).join(', ')) + '</small></span>' + dbIcon(DBI.arrow, 18) + '</button>'); return; }
          (have[i] || []).forEach(function (r) { var tm = timeOf(r); if ((tm === 'both' || tm === t) && onDay(r, new Date())) items.push(dbRow(pf, r, t, d)); });
        });
      });
      var left = listFor(t).filter(function (r) { return counted(r) && dbIn(pf, r) && d[t === 'am' ? 'a' : 'p'].indexOf(r.x.h) < 0; }).length;
      if (left) h += '<button type="button" class="bp-pl__go bp-db__start" data-plan-start="' + t + '" data-k="db-start">' + dbIcon(DBI.arrow, 18) + esc(T('db_start', { n: left, time: (t === 'am' ? L.f_am : L.f_pm).toLowerCase() })) + '</button>';
      return h + open + (items.length ? '<div class="bp-db__list">' + items.join('') + '</div>' : '<p class="bp-pl__p">' + esc(L.db_none_time) + '</p>');
    }
    function dbCards(pf) {
      return '<div class="bp-db__cards">' + dbIds(pf).map(function (c) {
        var g = activeGoals(pf).filter(function (x) { return x.c === c; })[0], rows = S.rows.filter(function (r) { return planIds(pf, r.x).indexOf(c) >= 0; }), own = rows.filter(unlocked).length, w = dbWeek(g), a = dbArea(c);
        return '<button type="button" class="bp-db__card bp-db--' + a + '" data-db-only="' + esc(c) + '" data-k="db-c-' + esc(c) + '">' + dbCover(rows, 'bp-db__cover') + '<span class="bp-db__chip"><i style="background:' + planCol(c) + '"></i>' + esc(L['f_' + a] || a) + '</span>' +
          '<span class="bp-db__ct"><b>' + esc(goalLabel(c)) + '</b><small>' + esc(w.txt + ' · ' + T('db_owned', { n: own, t: rows.length })) + '</small><span class="bp-db__bar"><i style="width:' + w.pct + '%;background:' + planCol(c) + '"></i></span></span></button>';
      }).join('') + (activeGoals(pf).length < 6 ? '<button type="button" class="bp-db__card bp-db__add" data-plan-goals-open data-k="db-add">' + dbIcon(DBI.plus, 24) + '<b>' + esc(L.add_goal) + '</b><small>' + esc(L.db_add_x) + '</small></button>' : '') + '</div>';
    }
    function dbCal(pf) {
      var now = new Date(), m = new Date(now.getFullYear(), now.getMonth() + (S.dmon || 0), 1), last = new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate(), off = (m.getDay() + 6) % 7, t = iso(now), ids = dbIds(pf), multi = ids.length > 1, nF = 0, nS = 0, nM = 0, cells = '';
      for (var i = 0; i < off; i++) cells += '<span></span>';
      for (var dd = 1; dd <= last; dd++) {
        var dt = new Date(m.getFullYear(), m.getMonth(), dd), k = iso(dt), st = k > t ? 'future' : dbDay(pf, k);
        if (k < t) { if (st === 'all') nF++; else if (st === 'some') nS++; else if (st === 'miss') nM++; }
        var dots = multi && k <= t ? ids.map(function (c) { var gs = k === t ? (function () { var n = dbToday(pf, c); return n[1] && n[0] >= n[1] ? 'all' : n[0] ? 'some' : 'none'; })() : dbGoalState(pf, c, k); return gs === 'all' || gs === 'some' ? '<i class="is-' + gs + '" style="--c:' + planCol(c) + '"></i>' : ''; }).join('') : '';
        cells += '<button type="button" class="bp-db__day is-' + st + (k === t ? ' is-today' : '') + (S.dday === k ? ' is-sel' : '') + '" data-db-day="' + k + '" data-k="db-d-' + k + '" aria-pressed="' + (S.dday === k) + '" aria-label="' + esc(fmtDate(dt, { weekday: 'long', day: 'numeric', month: 'long' }) + ': ' + (L['db_st_' + st] || '')) + '">' + dd + '<span>' + dots + '</span></button>';
      }
      var sd = S.dday && S.dday <= t ? S.dday : t, sdd = fromIso(sd);
      var lines = ids.map(function (c) { var gs = sd === t ? (function () { var n = dbToday(pf, c); return n[1] && n[0] >= n[1] ? 'all' : n[0] ? 'some' : n[1] ? 'todo' : 'none'; })() : dbGoalState(pf, c, sd); return '<span><i style="background:' + planCol(c) + '"></i>' + esc(goalLabel(c)) + '<em>' + esc(L['db_st_' + gs] || '') + '</em></span>'; }).join('');
      var wd = []; for (var j = 0; j < 7; j++) wd.push('<span>' + esc(fmtDate(addDays(new Date(2024, 0, 1), j), { weekday: 'narrow' })) + '</span>');
      return '<div class="bp-db__calh"><button type="button" class="bp-db__ib" data-db-mon="-1" data-k="db-mon-prev" aria-label="' + esc(L.db_prev) + '">' + dbIcon(DBI.back, 18) + '</button><b>' + esc(fmtDate(m, { month: 'long', year: 'numeric' })) + '</b><button type="button" class="bp-db__ib" data-db-mon="1" data-k="db-mon-next" aria-label="' + esc(L.db_next) + '"' + ((S.dmon || 0) >= 0 ? ' disabled' : '') + '>' + dbIcon(DBI.arrow, 18) + '</button><span>' + esc(T('db_cal_sum', { f: nF, s: nS, m: nM })) + '</span></div>' +
        '<div class="bp-db__grid">' + wd.join('') + cells + '</div>' +
        '<div class="bp-db__legend"><span><i class="is-all"></i>' + esc(L.db_st_all) + '</span><span><i class="is-some"></i>' + esc(L.db_st_some) + '</span><span><i class="is-miss"></i>' + esc(L.db_st_miss) + '</span>' + (multi ? '<span><i class="is-dot"></i>' + esc(L.db_dot) + '</span>' : '') + '</div>' +
        '<div class="bp-db__dayinfo" role="status"><b>' + esc((sd === t ? L.t_today + ', ' : '') + fmtDate(sdd, { weekday: 'long', day: 'numeric', month: 'long' })) + '</b>' + lines + '</div>' + (dbSel(pf).length ? '<p class="bp-pl__meta">' + esc(L.db_cal_note) + '</p>' : '');
    }
    function dbProgress(pf) {
      var strip = '', now = new Date();
      for (var i = 13; i >= 0; i--) { var k = iso(addDays(now, -i)), st = dbDay(pf, k); strip += '<i class="is-' + st + (i === 0 ? ' is-today' : '') + '" title="' + esc(fmtDate(fromIso(k)) + ': ' + (L['db_st_' + st] || '')) + '"></i>'; }
      return '<div class="bp-db__strip"><span>' + dbIcon(DBI.flame, 18) + esc(T('db_streak', { n: dbStreak(pf) })) + '</span><span class="bp-db__days">' + strip + '</span></div>' + dbIds(pf).map(function (c) {
        var g = activeGoals(pf).filter(function (x) { return x.c === c; })[0], w = dbWeek(g);
        return '<div class="bp-db__pline"><span><b><i style="background:' + planCol(c) + '"></i>' + esc(goalLabel(c)) + '</b><em>' + esc(w.txt) + '</em></span><span class="bp-db__bar"><i style="width:' + w.pct + '%;background:' + planCol(c) + '"></i></span></div>'; }).join('');
    }
    function dbTiles(pf) {          // Today, Streak, Routines (on a routine's page: its products) and To get, for the routines in scope
      var ids = dbIds(pf), rows = S.rows.filter(function (r) { return dbIn(pf, r); }), G = fData(true), miss = 0, one = S.goal !== 'all';
      G.areas.forEach(function (a) { if (!one || a === dbArea(S.goal)) miss += (G.pend[a] || []).length; });
      var tn = dbToday(pf), pct = tn[1] ? Math.round(tn[0] * 100 / tn[1]) : 0, u = unlockStats(rows), stk = dbStreak(pf);
      var areasTxt = AREAS.map(function (a) { var n = ids.filter(function (c) { return dbArea(c) === a; }).length; return n ? n + ' ' + (L['f_' + a] || a).toLowerCase() : ''; }).filter(Boolean).join(' · ');
      var third = one ? ['plan', L.db_prod_k, String(rows.filter(unlocked).length), T('db_of_n', { n: rows.length })] : ['routines', ids.length === 1 ? L.db_routine1 : L.db_routines, String(ids.length), areasTxt];
      return '<div class="bp-db__tiles">' + [['today', L.t_today, pct + '%', T('db_steps', { n: tn[0], t: tn[1] }), 1], ['progress', L.db_streak_k, String(stk), stk === 1 ? L.db_day1 : L.db_days], third, ['today', L.db_toget, String(u.buy.length + u.cart.length), miss ? T(miss === 1 ? 'db_miss1' : 'db_missn', { n: miss }) : L.db_nomiss]].map(function (x) {
        return '<button type="button" class="bp-db__tile' + (x[4] ? ' is-dark' : '') + '" data-db-tile="' + x[0] + '" data-k="db-tile-' + x[0] + x[1] + '"><small>' + esc(x[1]) + '</small><b>' + esc(x[2]) + '</b><span>' + esc(x[3]) + '</span></button>'; }).join('') + '</div>';
    }
    function dashHtml(pf) {
      var gl = activeGoals(pf), sel = dbSel(pf), ids = dbIds(pf), rows = S.rows.filter(function (r) { return dbIn(pf, r); });
      var G = fData(true), miss = 0; G.areas.forEach(function (a) { miss += (G.pend[a] || []).length; });
      var tn = dbToday(pf), pct = tn[1] ? Math.round(tn[0] * 100 / tn[1]) : 0, u = unlockStats(rows), stk = dbStreak(pf), skin = ids.filter(function (c) { return dbArea(c) === 'skin'; }).length;
      var areasTxt = AREAS.map(function (a) { var n = ids.filter(function (c) { return dbArea(c) === a; }).length; return n ? n + ' ' + (L['f_' + a] || a).toLowerCase() : ''; }).filter(Boolean).join(' · ');
      var pill = function (c, label, col) { var on = c === 'all' ? !sel.length : sel.indexOf(c) >= 0; return '<button type="button" class="bp-db__pill" ' + (c === 'all' ? 'data-db-all' : 'data-plan-fsel="' + esc(c) + '"') + ' data-k="db-p-' + esc(c) + '" aria-pressed="' + on + '"><i style="background:' + col + '"></i>' + esc(label) + '</button>'; };
      var h = '<div class="bp-db__bar0"><div class="bp-db__pills" role="group" aria-label="' + esc(L.f_pick) + '">' + pill('all', L.all_goals, 'var(--bp-ink-2)') + gl.map(function (g) { return pill(g.c, goalLabel(g.c), planCol(g.c)); }).join('') + (gl.length < 6 ? '<button type="button" class="bp-db__pill bp-db__pill--add" data-plan-goals-open data-k="db-new">' + dbIcon(DBI.plus, 16) + esc(L.add_goal) + '</button>' : '') + '</div>' +
        '<p class="bp-db__scope" role="status">' + esc(T(miss === 1 ? 'db_scope1' : 'db_scope', { what: sel.length ? sel.map(goalLabel).join(' + ') : T('db_all', { n: gl.length }), n: rows.length, m: miss })) + '</p></div>';
      if (sel.length === 1) {
        var g1 = gl.filter(function (x) { return x.c === sel[0]; })[0], w1 = dbWeek(g1), r1 = S.rows.filter(function (r) { return planIds(pf, r.x).indexOf(sel[0]) >= 0; });
        h += '<div class="bp-db__one bp-db--' + dbArea(sel[0]) + '">' + dbCover(r1, 'bp-db__onecover') + '<span class="bp-db__ct"><b>' + esc(goalLabel(sel[0])) + '</b><small>' + esc(w1.txt + ' · ' + T('db_review', { date: w1.review })) + '</small><span class="bp-db__bar"><i style="width:' + w1.pct + '%;background:' + planCol(sel[0]) + '"></i></span></span>' +
          '<button type="button" class="bp-pl__go" data-db-manage="' + esc(sel[0]) + '" data-k="db-manage">' + esc(L.db_manage) + dbIcon(DBI.arrow, 16) + '</button></div>';
      }
      h += dbTiles(pf);
      var td = dayOf(pf), tt = S.dtime || (new Date().getHours() < 15 ? 'am' : 'pm'), tl = listFor(tt).filter(function (r) { return counted(r) && dbIn(pf, r); });
      h += '<div class="bp-db__cols"><div>' + dbSec('today', L.t_today, T('db_done', { n: tl.filter(function (r) { return td[tt === 'am' ? 'a' : 'p'].indexOf(r.x.h) >= 0; }).length, t: tl.length }), dbTodayHtml(pf)) + dbSec('calendar', L.t_calendar, T('db_cal_short', { n: (function () { var n = 0, now = new Date(); for (var i = 1; i <= 30; i++) if (dbDay(pf, iso(addDays(now, -i))) === 'all') n++; return n; })() }), dbCal(pf)) + '</div>' +
        '<div>' + dbSec('routines', ids.length === 1 ? L.db_routine1 : L.db_your, T(ids.length === 1 ? 'db_rn1' : 'db_rnn', { n: ids.length }), dbCards(pf)) + dbSec('progress', L.t_progress, T('db_streak', { n: stk }), dbProgress(pf)) + '</div></div>';
      var sum = u.buy.reduce(function (a, r) { return a + r.v.price * (r.x.q || 1); }, 0);
      h += u.buy.length ? '<div class="bp-db__buy"><span><b>' + esc(T(u.buy.length === 1 ? 'db_get1' : 'db_getn', { n: u.buy.length, price: money(sum) })) + '</b><small>' + esc(L.db_get_x) + '</small></span><button type="button" class="bp-pl__go" data-plan-unlock-all data-k="db-buy">' + esc(L.db_get_go) + '</button><p class="bp-pl__status" role="status">' + esc(S.sheet ? '' : S.msg) + '</p></div>'
        : u.cart.length ? '<div class="bp-db__buy"><span><b>' + esc(T('u_checkout', { n: u.cart.length })) + '</b></span><a class="bp-pl__go" href="' + esc(root + 'cart') + '" data-k="db-cart">' + esc(L.db_checkout) + '</a></div>' : '';
      h += '<button type="button" class="bp-db__prodh" data-db-fold="products" data-k="db-f-products" aria-expanded="' + !!DB_OPEN.products + '"><b>' + esc(L.db_products) + '</b><span>' + esc(T('db_prod_n', { n: rows.length })) + '</span>' + dbIcon(DBI.arrow, 18) + '</button>';
      return h;
    }
    function routineHead(pf) {      // the routine page, like a routine opened from Discover: photos, tags, name, description, products · price · weeks, progress
      var g = activeGoals(pf).filter(function (x) { return x.c === S.goal; })[0]; if (!g) return '';
      var rows = S.rows.filter(function (r) { return planIds(pf, r.x).indexOf(g.c) >= 0; }), w = dbWeek(g), own = rows.filter(unlocked).length, a = dbArea(g.c), src = g.src, label = goalLabel(g.c);
      var total = rows.reduce(function (t, r) { return t + r.v.price * (Number(r.x.q) || 1); }, 0);
      var tag = src && src.k === 'official' ? L.tpl_by : src ? T('src_from', { name: src.by || L.src_comm }) : L.tpl_own_k;
      var cover = rows.filter(function (r) { return r.p.image; }).slice(0, 3).map(function (r) { return '<img src="' + esc(r.p.image) + '" alt="" loading="lazy">'; }).join('');
      return '<div class="bp-db__rhead bp-db--' + a + '">' + (cover ? '<span class="bp-db__rcover">' + cover + '</span>' : '') +
        '<span class="bp-db__rtags"><span class="bp-pl__tag">' + esc(tag) + '</span><span class="bp-pl__tag">' + esc(L['f_' + a] || a) + '</span>' + (g.pub ? '<span class="bp-pl__tag">' + esc(L.pub_tag) + '</span>' : '') + '</span>' +
        '<h2 class="bp-db__rtitle">' + esc(g.n || T('tpl_title', { goal: label })) + '</h2>' +
        (src && src.k === 'official' && !g.n ? '<p class="bp-db__rdesc">' + esc(T('tpl_desc', { goal: label.toLowerCase() })) + '</p>' : '') +
        '<p class="bp-db__rmeta">' + esc(T('tpl_meta', { n: rows.length, price: money(total), w: g.w })) + '</p>' +
        '<p class="bp-db__rdesc">' + esc(w.txt + ' · ' + T('db_review', { date: w.review }) + ' · ' + T('db_owned', { n: own, t: rows.length })) + '</p>' +
        '<span class="bp-db__bar"><i style="width:' + w.pct + '%;background:' + planCol(g.c) + '"></i></span></div>';
    }
    function render(focusKey) {
      var pf = profile() || {}, by = {};
      PF = pf;
      (pf.routine || []).forEach(function (x) { by[x.h] = x; });
      S.rows.forEach(function (r) { if (by[r.x.h]) r.x = by[r.x.h]; });
      var I = info(pf), act = document.activeElement, key = focusKey || (act && page.contains(act) && act.getAttribute('data-k')) || '', H = history(pf);
      var tabs = TABS.filter(function (t) { return t !== 'settings' || isPlan(pf); });       // Settings belongs to one plan
      if (tabs.indexOf(S.tab) < 0) S.tab = 'plan';
      var shown = S.tab;
      page.setAttribute('data-bp-tab', S.wiz ? 'new' : S.tab === 'plan' ? 'routine' : S.tab);
      page.setAttribute('data-bp-scope', S.goal === 'all' ? 'all' : isPlan(pf) ? 'plan' : 'base');
      if (headSub) headSub.textContent = H.streak > 1 ? T('streak_head', { n: H.streak }) : L.sub;
      var top = topHtml(pf), dash = !S.wiz && S.goal === 'all' && activeGoals(pf).length > 0;
      page.toggleAttribute('data-bp-dash', dash);
      if (dash) {                  // design J: the dashboard; the product list (bp-my-routine) shows only when its section is open
        S.fcat = 'all'; dbSel(pf); try { sessionStorage.setItem('bp-db-sel', JSON.stringify(S.fsel)); } catch (e) {}
        page.setAttribute('data-bp-tab', DB_OPEN.products ? 'routine' : 'dash');
        body.innerHTML = ''; tabsBox.innerHTML = '';
        var dh = '<div class="bp-pl__panel bp-db" id="bp-pl-panel">' + celeHtml() + dashHtml(pf) + '</div>';
        if (S.play) dh += playerHtml(pf, I);
        if (S.sheet) dh += sheetHtml(pf);
        panel.innerHTML = dh; after.innerHTML = '';
        var mt0 = DB_OPEN.products ? '<p class="bp-pl__intro" data-plan-pintro>' + esc(L.f_manage_x) + '</p>' : ''; if (mrTop.innerHTML !== mt0) mrTop.innerHTML = mt0;
        page.classList.remove('is-pending-step');
        document.documentElement.classList.toggle('bp-pl-lock', !!S.play || !!S.sheet);
        applyFilter();
        var f0 = key && page.querySelector('[data-k="' + key.replace(/"/g, '') + '"]');
        if (!f0 && S.play) f0 = page.querySelector('[data-plan-dialog]');
        if (S.sheet && !(f0 && f0.closest('[data-plan-sheetbox]'))) f0 = page.querySelector('[data-plan-sheetbox]');
        if (f0 && (key || S.play || S.sheet)) { try { f0.focus({ preventScroll: true }); } catch (e) { f0.focus(); } }
        return;
      }
      if (!S.wiz && !activeGoals(pf).length && !S.rows.length) {        // nothing yet: only the "Start with a routine" card (no pills, tabs or empty lists)
        page.removeAttribute('data-bp-dash'); page.setAttribute('data-bp-tab', 'empty');
        body.innerHTML = ''; tabsBox.innerHTML = ''; after.innerHTML = '';
        var eh = '<div class="bp-pl__panel" id="bp-pl-panel">' + celeHtml() + emptyHtml() + '</div>';
        if (S.play) eh += playerHtml(pf, I);
        if (S.sheet) eh += sheetHtml(pf);
        panel.innerHTML = eh; if (mrTop.innerHTML) mrTop.innerHTML = '';
        document.documentElement.classList.toggle('bp-pl-lock', !!S.play || !!S.sheet);
        return;
      }
      var back = S.wiz || S.goal === 'all' || !activeGoals(pf).length ? '' : '<button type="button" class="bp-db__back" data-plan-goal="all" data-k="db-back">' + dbIcon(DBI.back, 18) + esc(L.db_back) + '</button>';
      body.innerHTML = S.wiz ? '' : back ? back + (isPlan(pf) ? routineHead(pf) : '') : top;       // New routine: the form alone, no routine list above it
      tabsBox.innerHTML = S.wiz ? '' : (isPlan(pf) ? '' : headHtml(pf)) + '<div class="bp-pl__tabs" role="tablist" aria-label="' + esc(L.h) + '">' + tabs.map(function (t) {
        return '<button type="button" role="tab" id="bp-pl-tab-' + t + '" aria-selected="' + (shown === t) + '" aria-controls="bp-pl-panel" tabindex="' + (shown === t ? 0 : -1) + '" data-plan-tab="' + t + '" data-k="tab-' + t + '">' + esc(t === 'plan' ? (isPlan(pf) ? L.db_t_steps : L.t_routine) : t === 'settings' ? L.db_t_about : L['t_' + t]) + '</button>'; }).join('') + '</div>' +
        (S.tab === 'progress' ? '<p class="bp-pl__intro">' + esc(L.progress_intro) + '</p>' : '');
      var h = '<div class="bp-pl__panel" id="bp-pl-panel" role="tabpanel" aria-labelledby="bp-pl-tab-' + shown + '">' +
        (S.tab === 'calendar' && isPlan(pf) ? celeHtml() + '<div class="bp-db bp-db--page">' + dbSec('today', L.t_today, '', dbTodayHtml(pf), true) + dbSec('calendar', L.t_calendar, '', dbCal(pf), true) + '</div>' : S.tab === 'progress' && isPlan(pf) ? celeHtml() + '<div class="bp-db bp-db--page">' + dbTiles(pf) + dbSec('progress', L.t_progress, T('db_streak', { n: dbStreak(pf) }), dbProgress(pf), true) + trackHtml(pf, I) + unlockHtml(pf) + milestonesHtml(H) + '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.ask_h) + '</h3></div>' + chatHtml(pf, I) + '</div></div>' : S.tab === 'calendar' ? calendarHtml(pf, I) : S.tab === 'plan' ? celeHtml() + (!S.rows.length && !activeGoals(pf).length ? emptyHtml() : lowHtml()) : S.tab === 'settings' ? '' : !S.rows.length && !activeGoals(pf).length ? emptyHtml() : celeHtml() + unlockHtml(pf) + trackHtml(pf, I) + milestonesHtml(H) + calHtml(pf) + '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.ask_h) + '</h3></div>' + chatHtml(pf, I) + '</div>') + '</div>';
      if (S.wiz) h = wizHtml(pf);
      if (S.play) h += playerHtml(pf, I);
      if (S.sheet && !S.wiz) h += sheetHtml(pf);
      panel.innerHTML = h;
      var selB = body.querySelector('.bp-pl__goals [aria-pressed="true"]'), rowB = selB && selB.parentNode;
      if (rowB && rowB.scrollWidth > rowB.clientWidth) rowB.scrollLeft = Math.max(0, selB.offsetLeft - rowB.offsetLeft - 16);
      after.innerHTML = !S.wiz && (S.tab === 'plan' || S.tab === 'settings') && isPlan(pf) ? setupHtml(pf) : '';
      var selT = tabsBox.querySelector('[aria-selected="true"]'), rowT = selT && selT.parentNode;
      if (rowT && rowT.scrollWidth > rowT.clientWidth) rowT.scrollLeft = Math.max(0, selT.offsetLeft - rowT.offsetLeft - 16);
      var mt = !S.wiz && S.tab === 'plan' ? mrTopHtml() : ''; if (mrTop.innerHTML !== mt) mrTop.innerHTML = mt;
      page.classList.toggle('is-pending-step', !S.wiz && S.tab === 'plan' && /^m\d+$/.test(S.pstep));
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
    function setTab(t, focus) {
      if (t === 'routine') return goPlan(S.goal);       // "edit the products" links open the plan screen
      S.tab = t; S.msg = ''; S.open = null; S.sheet = null; S.del = null; S.pubMsg = ''; try { sessionStorage.setItem('bp-plan-tab', t); } catch (e) {} render(focus ? 'tab-' + t : '');
    }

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
      if ((b = q('[data-plan-unplan]'))) {         // take a shared product out of the selected plan only
        var uh2 = b.dataset.planUnplan, uc = S.goal;
        setProfile(function (p) { (p.routine || []).forEach(function (x) { if (x.h === uh2) x.g = planIds(p, x).filter(function (c) { return c !== uc; }); }); });
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if (mrBody && mrBody.contains(e.target) && !q('.bp-pl__rowinfo')) {
        var gb = q('[data-mr-add]'), gc = S.goal;
        if (gb && isPlan(profile() || {})) setTimeout(function () {            // bp-subscribe.js has added it; put it in the selected plan
          setProfile(function (p) { (p.routine || []).forEach(function (x) { if (x.h !== gb.dataset.mrAdd) return; x.g = Array.isArray(x.g) ? x.g : []; if (x.g.indexOf(gc) < 0) x.g.push(gc); }); });
          document.dispatchEvent(new CustomEvent('bp:routine'));
        }, 0);
        return;
      }            // the product list handles its own buttons (bp-subscribe.js)
      if (q('[data-plan-gapall]') && S.wiz) {
        var gw = S.wiz, btns = [].slice.call(page.querySelectorAll('[data-plan-gaps] [data-mr-add]'));
        setProfile(function (p) {
          p.routine = Array.isArray(p.routine) ? p.routine : [];
          btns.forEach(function (x) {
            var ex = p.routine.filter(function (y) { return y.h === x.dataset.mrAdd; })[0];
            if (!ex) { ex = { h: x.dataset.mrAdd, v: Number(x.dataset.v), w: Number(x.dataset.w) || 0, q: 1, s: true, g: [] }; p.routine.push(ex); } else ex.g = planIds(p, ex);
            if (ex.g.indexOf(gw.c) < 0) ex.g.push(gw.c);
            if (gw.added.indexOf(ex.h) < 0) gw.added.push(ex.h);
          });
        });
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if ((b = q('[data-mr-add], [data-plan-add]'))) {       // a product of a goal: add it to the routine
        var nh = b.dataset.mrAdd || b.dataset.planAdd, nv = Number(b.dataset.v), nw = Number(b.dataset.w) || 0;
        var pc = S.wiz ? S.wiz.c : (isPlan(profile() || {}) ? S.goal : ''), pcs = b.dataset.pc ? b.dataset.pc.split(',') : pc ? [pc] : [];       // data-pc: every plan that lacked the step
        setProfile(function (p) {
          p.routine = Array.isArray(p.routine) ? p.routine : [];
          var ex = p.routine.filter(function (x) { return x.h === nh; })[0];
          if (!ex) { ex = { h: nh, v: nv, w: nw, q: 1, s: true }; if (pcs.length) ex.g = []; p.routine.push(ex); }
          else if (pcs.length) ex.g = planIds(p, ex);
          pcs.forEach(function (c) { if (ex.g.indexOf(c) < 0) ex.g.push(c); });
        });
        if (b.dataset.pc) S.fopen = null;
        if (S.wiz) S.wiz.added.push(nh);
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if ((b = q('[data-goal-sort]'))) { if (window.BPGoals) window.BPGoals.sort(b.dataset.goalSort); return drawPicks(); }
      if (S.wiz) {
        var W = S.wiz;
        if ((b = q('[data-plan-wiz-c]'))) { W.c = b.dataset.planWizC; W.item = null; (W.groups || []).forEach(function (gr) { gr.items.forEach(function (k) { if (k.id === W.c) W.item = k; }); }); return render(); }
        if ((b = q('[data-plan-wiz-w]'))) { W.w = Number(b.dataset.planWizW); return render(); }
        if (q('[data-plan-wiz-back]')) { if (W.step === 1) return closeWiz(); W.step--; return render('wiz-back'); }
        if (q('[data-plan-wiz-next]')) { if (W.step === 1 && !W.c) return; if (W.step >= wizSeq(W).length) return startGoal(); W.step++; return render('wiz-next'); }
        if ((b = q('[data-plan-wiz-pg]'))) { var ws = Number(wizSeq(W)[W.step - 1].charAt(1)); W.pp = W.pp || {}; W.pp[ws] = (W.pp[ws] || 0) + Number(b.dataset.planWizPg); W.seen = 0; return render(); }
        if ((b = q('[data-plan-wiz-rm]'))) {          // take a product back out of the plan being built
          var wh = b.dataset.planWizRm;
          setProfile(function (p) { p.routine = (p.routine || []).filter(function (x) { if (x.h !== wh || !Array.isArray(x.g)) return true; x.g = x.g.filter(function (c) { return c !== W.c; }); return x.g.length > 0 || W.added.indexOf(wh) < 0; }); });
          document.dispatchEvent(new CustomEvent('bp:routine'));
          return;
        }
        if (q('[data-plan-goal]')) S.wiz = null;        // choosing a goal leaves the steps
        else return;
      }
      if ((b = q('[data-plan-goals-open]'))) return openWiz(b.getAttribute('data-k'));
      if ((b = q('[data-plan-len]'))) { var ln = Number(b.dataset.planLen); return setGoals(function (l) { l.forEach(function (g) { if (g.c === S.goal) { g.w = ln; delete g.r; delete g.rd; } }); }); }
      if ((b = q('[data-plan-up]'))) return setGoals(function (l) { for (var i = 1; i < l.length; i++) if (l[i].c === S.goal) { var x = l[i]; l[i] = l[i - 1]; l[i - 1] = x; break; } });
      if ((b = q('[data-plan-rename]'))) {
        var rc = b.dataset.planRename, inp = page.querySelector('[data-plan-name]'), nv2 = inp ? inp.value.replace(/\s+/g, ' ').trim().slice(0, 40) : '';
        return setGoals(function (l) { l.forEach(function (g) { if (g.c !== rc) return; delete g.n; if (nv2 && nv2 !== goalLabel(rc)) g.n = nv2; }); });
      }
      if ((b = q('[data-plan-del]'))) { S.del = b.dataset.planDel; return render('del-yes'); }
      if (q('[data-plan-del-no]')) { S.del = null; return render('su-del'); }
      if ((b = q('[data-plan-del-yes]'))) {        // delete a plan: its locked products go with it; unlocked ones stay, without a plan
        var dc = b.dataset.planDelYes;
        if (activeGoals(profile() || {}).some(function (x) { return x.c === dc && x.pub; })) market({ market: 'unpublish', c: dc }).catch(function () {});       // a deleted plan leaves Discover too
        setProfile(function (p) {
          var keep = [];
          (p.routine || []).forEach(function (x) {
            var ids = planIds(p, x);
            if (ids.indexOf(dc) < 0) return keep.push(x);
            var rest = ids.filter(function (c) { return c !== dc; }), r = rowOf(x.h);
            if (rest.length || x.o || x.u || (r && unlocked(r))) { x.g = rest; keep.push(x); }
          });
          p.routine = keep;
          p.goals = goalsOf(p).filter(function (g) { return g.c !== dc; }); delete p.goal;
        });
        S.del = null; S.goal = 'all';
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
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
      if ((b = q('[data-plan-pubname]'))) { S.pubName = !S.pubName; return render(); }
      if ((b = q('[data-plan-publish]')) || (b = q('[data-plan-unpublish]'))) {           // put this plan on Discover, or take it off. Only the goal, the products and the length are sent
        var pc2 = b.dataset.planPublish || b.dataset.planUnpublish, off = !b.dataset.planPublish;
        var hs2 = S.rows.filter(function (r) { return Array.isArray(r.x.g) ? r.x.g.indexOf(pc2) >= 0 : inPlan(profile() || {}, r.x, pc2); }).map(function (r) { return r.x.h; });
        var g2 = activeGoals(profile() || {}).filter(function (x) { return x.c === pc2; })[0]; if (!g2) return;
        if (!off && hs2.length < 2) { S.pubMsg = L.pub_few; return render(); }
        S.pubMsg = L.pub_wait; render();
        market(off ? { market: 'unpublish', c: pc2 } : { market: 'publish', c: pc2, hs: hs2, w: g2.w, name: S.pubName }).then(function (j) {
          if (j && (j.published || j.unpublished)) { setGoals(function (l) { l.forEach(function (x) { if (x.c !== pc2) return; if (off) delete x.pub; else x.pub = 1; }); }); S.pubMsg = off ? L.pub_undone : L.pub_done; }
          else S.pubMsg = j && j.signedIn === false ? L.pub_login : L.pub_fail;
          render();
        }).catch(function () { S.pubMsg = L.pub_fail; render(); });
        return;
      }
      if (q('[data-plan-sheet-close]')) { var back = S.sheet; S.sheet = null; S.msg = ''; return render('n-' + back); }
      if ((b = q('[data-plan-sheet]'))) { S.sheet = b.dataset.planSheet; S.msg = ''; return render(); }
      if ((b = q('[data-plan-buy]'))) { var br = rowOf(b.dataset.planBuy); if (br) buy([br], b); return; }
      if ((b = q('[data-plan-unlock-all]'))) return buy(unlockStats(S.rows.filter(function (r) { return inGoal(r) && (S.goal !== 'all' || dbIn(PF || profile() || {}, r)); })).buy, b);
      if ((b = q('[data-plan-arrived], [data-plan-have]'))) {         // unlock by hand: the order arrived, or the customer has the product already
        var uh = b.dataset.planArrived || b.dataset.planHave, own = !!b.dataset.planHave, ud = iso(new Date());
        S.sheet = null;
        setProfile(function (p) { (p.routine || []).forEach(function (x) { if (x.h !== uh) return; if (own) x.o = true; else x.u = ud; }); });
        document.dispatchEvent(new CustomEvent('bp:routine'));
        return;
      }
      if ((b = q('[data-plan-pstep]'))) { S.pstep = b.dataset.planPstep; S.ppage = 0; return render(); }
      if (q('[data-db-all]')) { S.fsel = []; S.fopen = null; S.dday = null; render('db-p-all'); document.dispatchEvent(new CustomEvent('bp:routine')); return; }
      if ((b = q('[data-db-only]'))) { S.fsel = [b.dataset.dbOnly]; S.fopen = null; render('db-p-' + b.dataset.dbOnly); document.dispatchEvent(new CustomEvent('bp:routine')); window.scrollTo({ top: Math.max(0, page.getBoundingClientRect().top + window.scrollY - 80), behavior: 'smooth' }); return; }
      if ((b = q('[data-db-manage]'))) { S.fsel = []; S.pstep = 'all'; goPlan(b.dataset.dbManage, 'db-back'); window.scrollTo(0, 0); return; }
      if ((b = q('[data-db-tile]')) && S.goal !== 'all') return setTab({ today: 'calendar', progress: 'progress', plan: 'plan' }[b.dataset.dbTile] || 'calendar', true);
      if ((b = q('[data-db-fold]')) || (b = q('[data-db-tile]'))) {
        var fk = b.dataset.dbFold || b.dataset.dbTile; DB_OPEN[fk] = b.dataset.dbTile ? true : !DB_OPEN[fk];
        try { sessionStorage.setItem('bp-db-open', JSON.stringify(DB_OPEN)); } catch (e) {}
        render(b.getAttribute('data-k')); if (fk === 'products' && DB_OPEN.products) document.dispatchEvent(new CustomEvent('bp:routine'));
        if (b.dataset.dbTile) { var sec = page.querySelector('[data-db-fold="' + fk + '"]'); if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
        return;
      }
      if ((b = q('[data-db-time]'))) { S.dtime = b.dataset.dbTime; S.fopen = null; return render(b.getAttribute('data-k')); }
      if ((b = q('[data-db-day]'))) { S.dday = S.dday === b.dataset.dbDay ? null : b.dataset.dbDay; return render(b.getAttribute('data-k')); }
      if ((b = q('[data-db-mon]'))) { S.dmon = Math.min(0, (S.dmon || 0) + Number(b.dataset.dbMon)); S.dday = null; return render(b.getAttribute('data-k')); }
      if ((b = q('[data-plan-fsel]'))) { var fc = b.dataset.planFsel, fl = (S.fsel || []).slice(), fi = fl.indexOf(fc); if (fi >= 0) fl.splice(fi, 1); else fl.push(fc); S.fsel = fl; S.fopen = null; render(b.getAttribute('data-k')); document.dispatchEvent(new CustomEvent('bp:routine')); return; }
      if (q('[data-plan-fclear]')) { S.fsel = []; S.fopen = null; render('fs-clear'); document.dispatchEvent(new CustomEvent('bp:routine')); return; }
      if ((b = q('[data-plan-fcat]'))) { S.fcat = b.dataset.planFcat; S.fopen = null; S.ppage = 0; render(); document.dispatchEvent(new CustomEvent('bp:routine')); return; }
      if ((b = q('[data-plan-fopen]'))) { S.fopen = S.fopen === b.dataset.planFopen ? null : b.dataset.planFopen; S.ppage = 0; return render(b.getAttribute('data-k')); }
      if ((b = q('[data-plan-ppage]'))) { S.ppage = (S.ppage || 0) + Number(b.dataset.planPpage); return render(); }
      if ((b = q('[data-plan-goal]'))) return goPlan(b.dataset.planGoal, '', !b.closest('[data-plan-panel]'));       // a plan in the list opens that plan; Progress and Calendar then show only that plan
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
        var pf0 = profile() || {}, list = listFor(time).filter(function (r) { return counted(r) && dbIn(pf0, r) && d.indexOf(r.x.h) < 0; }).map(function (r) { return r.x.h; });
        if (list.length) { S.play = { time: time, list: list, i: 0 }; render(); }
        return;
      }
      if ((b = q('[data-plan-open]'))) {
        var h = b.dataset.planOpen, t = iso(new Date());
        setProfile(function (p) { (p.routine || []).forEach(function (x) { if (x.h === h) { if (x.o) x.d = t; else x.b = t; } }); });
        return render();
      }
      if ((b = q('[data-plan-restock]'))) return restock(b);
      if ((b = q('[data-plan-cview]'))) { S.cview = b.dataset.planCview; return render(); }
      if ((b = q('[data-plan-cday]'))) { S.cday = b.dataset.planCday; var was = S.cview; S.cview = 'day'; return render(was === 'day' ? '' : 'cd-' + S.cday); }
      if ((b = q('[data-plan-cmove]'))) {
        var cd = S.cday ? fromIso(S.cday) : new Date(), mv = Number(b.dataset.planCmove);
        S.cday = iso(S.cview === 'month' ? new Date(cd.getFullYear(), cd.getMonth() + mv, 1) : addDays(cd, mv * (S.cview === 'week' ? 7 : 1)));
        return render();
      }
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
        var tl = TABS.filter(function (t) { return t !== 'settings' || isPlan(profile() || {}); }), i = tl.indexOf(S.tab) + (e.key === 'ArrowRight' ? 1 : tl.length - 1);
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
    if (S.goal !== 'all') document.dispatchEvent(new CustomEvent('bp:routine'));       // opened on one plan: the product list counts for it
    refresh();
    if (/[?&]new=1/.test(location.search)) openWiz('goals-add');
  }
  function boot() { [].forEach.call(document.querySelectorAll('[data-bp-my-plan]'), init); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
