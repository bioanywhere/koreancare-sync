/*
  beauty plan: "My plan" on the routine page (snippets/bp-my-plan.liquid), built on the My routine list.
  Four tabs:
    Today      progress rings, the morning and evening checklists and a guided step-by-step player
    Shelf      how much of each product is left (refill estimate x days in use) and a restock button
    Calendar   the last 5 weeks of check-offs, streaks and the weekday missed most often
    Companion  ready-made questions answered from the customer's own routine, goal and check-offs (no AI model)
  Storage: part of My Beauty Profile (localStorage bp-beauty-profile, saved to the account by bp-profile-sync.js):
    day  { d: 'YYYY-MM-DD', a: [handles ticked this morning], p: [handles ticked this evening] }
    log  { 'YYYY-MM-DD': [morning done, morning steps, evening done, evening steps] }   last 120 days
    routine[].b   the day the customer started the pack they are using (for the shelf)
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
    var lang = document.documentElement.lang || 'en', cache = {}, run = 0;
    var S = { tab: 'today', rows: [], filter: 'all', sel: null, asked: [], play: null, msg: '' };
    try { S.tab = sessionStorage.getItem('bp-plan-tab') || 'today'; } catch (e) {}
    var T = function (k, o) { var s = L[k] || ''; for (var n in (o || {})) s = s.split('[' + n + ']').join(o[n]); return s; };
    var fmtDate = function (d, opt) { try { return d.toLocaleDateString(lang, opt || { day: 'numeric', month: 'short' }); } catch (e) { return iso(d); } };
    function load(h) {
      if (!cache[h]) cache[h] = fetch(root + 'products/' + encodeURIComponent(h) + '?view=bp-item', { credentials: 'same-origin' }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).catch(function () { return null; });
      return cache[h];
    }
    function refresh() {
      var p = profile() || {}, list = Array.isArray(p.routine) ? p.routine : [], mine = ++run;
      if (!list.length) { S.rows = []; S.play = null; el.hidden = true; return; }
      Promise.all(list.map(function (x) { return load(x.h); })).then(function (prods) {
        if (mine !== run) return;
        var rows = [];
        list.forEach(function (x, i) {
          var pr = prods[i]; if (!pr) return;
          var v = pr.variants.filter(function (q) { return q.id === x.v; })[0] || pr.variants[0];
          if (v) rows.push({ x: x, p: pr, v: v, i: i });
        });
        rows.sort(function (a, b) { return orderOf(a.p) - orderOf(b.p) || a.i - b.i; });
        S.rows = rows; el.hidden = !rows.length; render();
      });
    }

    /* ---- today ---- */
    function dayOf(p) {
      var t = iso(new Date()), d = p.day;
      return d && d.d === t ? { d: t, a: (d.a || []).slice(), p: (d.p || []).slice() } : { d: t, a: [], p: [] };
    }
    function listFor(time) { return S.rows.filter(function (r) { var t = timeOf(r); return t === 'both' || t === time; }); }
    function counted(r) { return r.p.step !== 6; }           // weekly care is optional on any given day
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
    function stepRow(r, time, d) {
      var on = d[time === 'am' ? 'a' : 'p'].indexOf(r.x.h) >= 0;
      return '<label class="bp-pl__step' + (on ? ' is-on' : '') + '"><input type="checkbox" data-plan-tick="' + time + '" data-h="' + esc(r.x.h) + '" data-k="t-' + time + '-' + esc(r.x.h) + '"' + (on ? ' checked' : '') + '>' +
        (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" width="44" height="44" loading="lazy">' : '<span class="bp-pl__noimg"></span>') +
        '<span class="bp-pl__st"><b>' + esc(r.p.title) + '</b><small>' + esc(counted(r) ? (L['step_' + r.p.step] || L.step_9) : L.optional) + '</small></span></label>';
    }
    function nextTime(I) {
      var a = I.amT - I.amD, p = I.pmT - I.pmD;
      if (a && (new Date().getHours() < 15 || !p)) return 'am';
      return p ? 'pm' : '';
    }
    function todayHtml(pf, I) {
      var h = '<div class="bp-pl__rings">' + ring(I.amT ? I.amD * 100 / I.amT : 0, L.am, I.amD + '/' + I.amT) + ring(I.pmT ? I.pmD * 100 / I.pmT : 0, L.pm, I.pmD + '/' + I.pmT) + ring(weekPct(pf), L.r_week, weekPct(pf) + '%');
      goalsOf(pf).filter(function (g) { return g.d && g.w && !g.p && !g.r; }).slice(0, 3).forEach(function (g) {      // one ring per goal in progress
        var ds = Math.max(0, daysSince(g.d)), w = Math.min(g.w, Math.floor(ds / 7) + 1); h += ring(ds * 100 / (g.w * 7), goalLabel(g.c), T('r_goal', { w: w, n: g.w }));
      });
      h += '</div>';
      var nt = nextTime(I);
      h += nt ? '<button type="button" class="bp-pl__go" data-plan-start="' + nt + '" data-k="start">' + esc(T('start_' + nt, { n: nt === 'am' ? I.amT - I.amD : I.pmT - I.pmD })) + '</button>'
        : '<p class="bp-pl__alldone">' + esc(I.amT + I.pmT ? L.all_done : L.none_time) + '</p>';
      h += '<div class="bp-pl__cols">';
      [['am', I.am, I.amD, I.amT], ['pm', I.pm, I.pmD, I.pmT]].forEach(function (c) {
        h += '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L[c[0]]) + '</h3><span>' + c[2] + '/' + c[3] + '</span></div>' +
          (c[1].length ? c[1].map(function (r) { return stepRow(r, c[0], I.day); }).join('') : '<p class="bp-pl__none">' + esc(L.none_time) + '</p>') + '</div>';
      });
      return h + '</div>';
    }

    /* ---- shelf ---- */
    function shelf() {
      return S.rows.map(function (r) {
        var x = r.x, start = x.o && x.d ? x.d : x.b, total = r.v.days ? r.v.days * (x.q || 1) : 0, o = { r: r, start: start, state: 'new', pct: 100, rem: null };
        if (start && total) { o.rem = total - daysSince(start); o.pct = Math.max(0, Math.min(100, Math.round(o.rem * 100 / total))); o.state = o.rem <= 14 ? 'low' : 'ok'; }
        else if (start) o.state = 'ok';
        return o;
      });
    }
    function leftText(o) {
      if (o.rem === null) return o.start ? '' : L.unknown;
      return o.rem <= 0 ? L.out : o.rem <= 20 ? T('left_d', { n: o.rem }) : T('left_w', { n: Math.round(o.rem / 7) });
    }
    function shelfHtml() {
      var items = shelf(), tests = { all: function () { return true; }, low: function (o) { return o.state === 'low'; }, 'new': function (o) { return o.state === 'new'; } };
      var h = '<div class="bp-pl__chips" role="group" aria-label="' + esc(L.t_shelf) + '">' + ['all', 'low', 'new'].map(function (k) {
        return '<button type="button" data-plan-filter="' + k + '" data-k="f-' + k + '" aria-pressed="' + (S.filter === k) + '">' + esc(L['f_' + k]) + ' ' + items.filter(tests[k]).length + '</button>'; }).join('') + '</div>';
      var shown = items.filter(tests[S.filter] || tests.all);
      h += '<div class="bp-pl__shelf">' + (shown.length ? '' : '<p class="bp-pl__none">' + esc(L.empty) + '</p>');
      shown.forEach(function (o) {
        var r = o.r, x = r.x, plan = x.o ? L.plan_own : x.s && x.w && r.v.plans.length ? T('plan_sub', { n: x.w }) : L.plan_once;
        h += '<div class="bp-pl__item' + (o.state === 'low' ? ' is-low' : '') + '">' +
          '<div class="bp-pl__level" role="img" aria-label="' + esc(o.rem === null ? L.unknown : o.pct + '%') + '"><i style="height:' + (o.rem === null ? 0 : o.pct) + '%"></i></div>' +
          '<div class="bp-pl__imain"><a class="bp-pl__ititle" href="' + esc(r.p.url) + '">' + esc(r.p.title) + '</a>' +
          '<p class="bp-pl__left">' + esc(leftText(o)) + '</p>' +
          '<p class="bp-pl__meta">' + esc([r.v.pack, plan, o.start ? T('since', { date: fmtDate(fromIso(o.start)) }) : ''].filter(Boolean).join(' · ')) + '</p>' +
          '<button type="button" class="bp-pl__btn" data-plan-open="' + esc(x.h) + '" data-k="o-' + esc(x.h) + '">' + esc(o.start ? L.reset : L.opened) + '</button></div></div>';
      });
      var low = items.filter(function (o) { return o.state === 'low' && o.r.v.available; }).length;
      h += '</div>' + (low ? '<button type="button" class="bp-pl__go" data-plan-restock data-k="restock">' + esc(T('restock', { n: low })) + '</button>' : '<p class="bp-pl__alldone">' + esc(L.covered) + '</p>') +
        '<p class="bp-pl__status" role="status">' + esc(S.msg) + '</p>';
      return h;
    }
    function restock(btn) {
      var items = shelf().filter(function (o) { return o.state === 'low' && o.r.v.available; }).map(function (o) {
        var x = o.r.x, it = { id: o.r.v.id, quantity: 1, properties: { _routine: '1' } };
        var pl = x.s && !x.o ? o.r.v.plans.filter(function (q) { return weeksOf(q.name) === x.w; })[0] : null;
        if (pl) it.selling_plan = pl.id;
        return it;
      });
      if (!items.length) return;
      btn.disabled = true; S.msg = L.adding; var st = body.querySelector('.bp-pl__status'); if (st) st.textContent = S.msg;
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
      var h = '<div class="bp-pl__card"><div class="bp-pl__cardh"><h3>' + esc(L.cal_h) + '</h3><span>' + esc(n ? T('rate', { n: Math.round(full * 100 / n) }) : '') + '</span></div>' +
        '<div class="bp-pl__grid">' + heads + cells + '</div>' +
        '<p class="bp-pl__legend"><span class="is-all"></span>' + esc(L.lg_all) + '<span class="is-some"></span>' + esc(L.lg_some) + '<span class="is-miss"></span>' + esc(L.lg_miss) + '</p></div>' +
        '<div class="bp-pl__card"><strong>' + esc(fmtDate(fromIso(sel), { weekday: 'long', day: 'numeric', month: 'long' })) + '</strong><p class="bp-pl__p">' + esc(L['d_' + sst]) +
        (e && (sst === 'all' || sst === 'some') ? ' ' + esc(T('d_counts', { a: e[0], at: e[1], p: e[2], pt: e[3] })) : '') + '</p></div>' +
        '<div class="bp-pl__stats">' + [[H.streak, L.s_streak], [H.best, L.s_best], [H.full, L.s_full]].map(function (s) { return '<div><strong>' + s[0] + '</strong><span>' + esc(s[1]) + '</span></div>'; }).join('') + '</div>';
      var tip = L.insight_wait;
      if (H.days >= 14) {
        var worst = 0; H.miss.forEach(function (m, w) { if (m > H.miss[worst]) worst = w; });
        var top = H.miss[worst], ties = H.miss.filter(function (m) { return m === top; }).length;
        tip = top >= 2 && ties === 1 ? T('insight_day', { day: fmtDate(addDays(new Date(2024, 0, 7), worst), { weekday: 'long' }) }) : L.insight_good;   // 7 Jan 2024 is a Sunday
      }
      return h + '<div class="bp-pl__tip"><strong>' + esc(L.insight_h) + '</strong><p class="bp-pl__p">' + esc(tip) + '</p></div>';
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
          (low ? '<div class="bp-pl__pcard"><strong>' + esc(L.low_h) + '</strong><span>' + esc(low.r.p.title + ': ' + leftText(low)) + '</span><button type="button" class="bp-pl__pghost" data-plan-toshelf data-k="p-shelf">' + esc(L.open_shelf) + '</button></div>' : '') +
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
      var I = info(pf), act = document.activeElement, key = focusKey || (act && body.contains(act) && act.getAttribute('data-k')) || '';
      var tabs = ['today', 'shelf', 'cal', 'chat'];
      var h = '<div class="bp-pl__tabs" role="tablist" aria-label="' + esc(L.h) + '">' + tabs.map(function (t) {
        return '<button type="button" role="tab" id="bp-pl-tab-' + t + '" aria-selected="' + (S.tab === t) + '" aria-controls="bp-pl-panel" tabindex="' + (S.tab === t ? 0 : -1) + '" data-plan-tab="' + t + '" data-k="tab-' + t + '">' + esc(L['t_' + t]) + '</button>'; }).join('') + '</div>' +
        '<div class="bp-pl__panel" id="bp-pl-panel" role="tabpanel" aria-labelledby="bp-pl-tab-' + S.tab + '">' +
        (S.tab === 'shelf' ? shelfHtml() : S.tab === 'cal' ? calHtml(pf) : S.tab === 'chat' ? chatHtml(pf, I) : todayHtml(pf, I)) + '</div>';
      if (S.play) h += playerHtml(pf, I);
      body.innerHTML = h;
      document.documentElement.classList.toggle('bp-pl-lock', !!S.play);
      var f = key && body.querySelector('[data-k="' + key.replace(/"/g, '') + '"]');
      if (!f && S.play) f = body.querySelector('[data-plan-dialog]');
      if (f && (key || S.play)) { try { f.focus({ preventScroll: true }); } catch (e) { f.focus(); } }
    }
    function setTab(t, focus) { S.tab = t; S.msg = ''; try { sessionStorage.setItem('bp-plan-tab', t); } catch (e) {} render(focus ? 'tab-' + t : ''); }

    body.addEventListener('change', function (e) {
      var c = e.target.closest('[data-plan-tick]');
      if (c) { tick(c.dataset.planTick, c.dataset.h, c.checked); render(); }
    });
    body.addEventListener('click', function (e) {
      var q = function (s) { return e.target.closest(s); }, b;
      if ((b = q('[data-plan-tab]'))) return setTab(b.dataset.planTab);
      if ((b = q('[data-plan-start]'))) {
        var time = b.dataset.planStart, d = dayOf(profile() || {})[time === 'am' ? 'a' : 'p'];
        var list = listFor(time).filter(function (r) { return counted(r) && d.indexOf(r.x.h) < 0; }).map(function (r) { return r.x.h; });
        if (list.length) { S.play = { time: time, list: list, i: 0 }; render(); }
        return;
      }
      if (S.play) {
        var P = S.play;
        if (q('[data-plan-next]')) { tick(P.time, P.list[P.i], true); P.i++; return render('p-next'); }
        if (q('[data-plan-skip]')) { P.i++; return render('p-next'); }
        if (q('[data-plan-back]')) { if (P.i) { P.i--; return render('p-back'); } S.play = null; return render('start'); }
        if (q('[data-plan-toshelf]')) { S.play = null; S.filter = 'low'; return setTab('shelf', true); }
        if (q('[data-plan-close]')) { S.play = null; return render('start'); }
        return;
      }
      if ((b = q('[data-plan-filter]'))) { S.filter = b.dataset.planFilter; return render(); }
      if ((b = q('[data-plan-open]'))) {
        var h = b.dataset.planOpen, t = iso(new Date());
        setProfile(function (p) { (p.routine || []).forEach(function (x) { if (x.h === h) { if (x.o) x.d = t; else x.b = t; } }); });
        return render();
      }
      if ((b = q('[data-plan-restock]'))) return restock(b);
      if ((b = q('[data-plan-day]'))) { S.sel = b.dataset.planDay; return render(); }
      if ((b = q('[data-plan-ask]'))) { S.asked = b.dataset.planAsk === 'reset' ? [] : S.asked.concat(b.dataset.planAsk); return render(S.asked.length < 5 ? '' : 'q-reset'); }
    });
    body.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && S.play) { S.play = null; render('start'); return; }
      var tab = e.target.closest('[data-plan-tab]');
      if (tab && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) {
        var order = ['today', 'shelf', 'cal', 'chat'], i = order.indexOf(S.tab) + (e.key === 'ArrowRight' ? 1 : 3);
        e.preventDefault(); setTab(order[i % 4], true);
      }
      if (e.key === 'Tab' && S.play) {            // keep the keyboard inside the player
        var f = body.querySelectorAll('[data-plan-dialog] button, [data-plan-dialog] video'), first = f[0], last = f[f.length - 1];
        if (!f.length) return;
        if (e.shiftKey && (document.activeElement === first || document.activeElement.hasAttribute('data-plan-dialog'))) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    document.addEventListener('bp:routine', refresh);
    if (window.BPProfile && window.BPProfile.ready) window.BPProfile.ready().then(function (D) { window.BPProfile._D = D; if (S.rows.length) render(); }).catch(function () {});
    refresh();
  }
  function boot() { [].forEach.call(document.querySelectorAll('[data-bp-my-plan]'), init); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
