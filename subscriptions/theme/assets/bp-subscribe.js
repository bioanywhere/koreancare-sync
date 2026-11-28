/*
  Korean Care: purchase options and "My routine".
  1. Product page (snippets/bp-subscribe.liquid): One-time / Subscribe switch, delivery frequency with the
     recommended refill interval pre-selected, and the "Add to my routine" button.
  2. Routine page (snippets/bp-my-routine.liquid): the customer's own routine, one product per line, each with its
     own refill interval; "Subscribe to my routine" puts every line in the cart with its own plan. Missing main
     steps are pointed out with a product matched to the customer's beauty profile ("routine gaps"). Also: savings
     in money, Morning / Evening views in order of use, "I already have this" (not bought again; shows how long it
     should still last), "I already have one" for a step covered by a product from elsewhere, and a skin goal with
     a review date.
  3. Cart (snippets/bp-cart-subscribe.liquid): switch a one-time line to a subscription.
  Shopify is the only record of subscriptions: this script only chooses selling plans and adds lines to the cart.
  The routine list is part of My Beauty Profile (key `routine` of localStorage bp-beauty-profile), so it follows the
  profile to the customer's account (assets/bp-profile-sync.js). Changing it never changes an existing subscription.
*/
(function () {
  if (window.BPSubscribe) return;
  var KEY = 'bp-beauty-profile', MODE = 'bp-sub-mode';
  var root = (window.Shopify && Shopify.routes && Shopify.routes.root) || '/';

  /* ---------- routine list (inside the beauty profile) ---------- */
  function profile() { try { return JSON.parse(localStorage.getItem(KEY)) || null; } catch (e) { return null; } }
  function routine() { var p = profile(); return p && Array.isArray(p.routine) ? p.routine : []; }
  function saveRoutine(list) {
    var p = profile() || { v: 1 };
    p.routine = list.slice(0, 30);
    p.updated = new Date().toISOString().slice(0, 10);
    try { localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) {}
    document.dispatchEvent(new CustomEvent('bp:profile', { detail: p }));
    document.dispatchEvent(new CustomEvent('bp:routine'));
  }
  function weeksOf(text) {   // "Every 6 weeks", "Deliver every month", "45 days" -> weeks
    var m = /(\d+)?\s*(week|month|day|year)/i.exec(text || '');
    if (!m) return 0;
    var n = parseInt(m[1] || '1', 10), u = m[2].toLowerCase();
    return u === 'week' ? n : u === 'month' ? Math.round(n * 4.345) : u === 'day' ? Math.round(n / 7) : n * 52;
  }
  function bestPlan(plans, weeks) {   // the longest plan that still arrives before the pack runs out
    var best = null;
    plans.forEach(function (p) { p.weeks = p.weeks || weeksOf(p.name); });
    plans.forEach(function (p) { if (weeks && p.weeks && p.weeks <= weeks && (!best || p.weeks > best.weeks)) best = p; });
    if (!best) plans.forEach(function (p) { if (!best || (p.weeks && p.weeks < best.weeks)) best = p; });
    return best;
  }

  /* ---------- product page ---------- */
  function initProduct(box) {
    if (box.dataset.ready) return;
    box.dataset.ready = '1';
    var input = box.querySelector('[data-bp-sub-input]'), select = box.querySelector('[data-bp-sub-plan]');
    var more = box.querySelector('[data-bp-sub-more]'), price = box.querySelector('[data-bp-sub-price]'), terms = box.querySelector('[data-bp-sub-terms]');
    var modes = box.querySelectorAll('[data-bp-sub-mode]'), weeks = parseInt(box.dataset.weeks, 10) || 0;
    if (select) {
      var plans = [].map.call(select.options, function (o) { return { id: o.value, name: o.textContent, weeks: weeksOf(o.textContent) || weeksOf(o.dataset.name), el: o }; });
      var best = bestPlan(plans, weeks);
      if (best && weeks) { best.el.textContent = best.el.textContent.trim() + ' (' + select.dataset.reco + ')'; }
      var saved = null;
      try { saved = JSON.parse(sessionStorage.getItem(MODE)); } catch (e) {}
      if (saved && saved.h === box.dataset.handle && saved.plan && select.querySelector('option[value="' + saved.plan + '"]')) select.value = saved.plan;
      else if (best) select.value = best.id;
      var sync = function (remember) {
        var sub = !modes.length || box.querySelector('[data-bp-sub-mode][value="sub"]').checked;
        var opt = select.options[select.selectedIndex];
        if (more) more.hidden = !sub;
        if (input) input.value = sub ? select.value : '';
        if (price && opt) price.textContent = opt.dataset.price;
        if (terms && opt) terms.textContent = terms.dataset.text.replace('[price]', opt.dataset.price);
        if (remember) { try { sessionStorage.setItem(MODE, JSON.stringify({ h: box.dataset.handle, sub: sub, plan: select.value })); } catch (e) {} }
      };
      if (saved && saved.h === box.dataset.handle && saved.sub) { var r = box.querySelector('[data-bp-sub-mode][value="sub"]'); if (r) r.checked = true; }
      [].forEach.call(modes, function (m) { m.addEventListener('change', function () { sync(true); }); });
      select.addEventListener('change', function () { sync(true); });
      sync(false);
    }
    var add = box.querySelector('[data-bp-routine-add]'), view = box.querySelector('[data-bp-routine-view]'), pick = box.querySelector('[data-bp-plan-pick]'), plist = box.querySelector('[data-bp-plan-list]');
    if (add) {           // "Add to a plan": a product joins one or more of the customer's plans (routine[].g); with no plan yet it joins the list on its own
      var plans = function () { var p = profile() || {}; return (Array.isArray(p.goals) ? p.goals : p.goal ? [p.goal] : []).filter(function (g) { return g && g.c && g.d; }); };
      var label = function (c) {
        var out = String(c).replace(/^x-/, '').replace(/-/g, ' '); out = out.charAt(0).toUpperCase() + out.slice(1);
        try { var D = window.BPProfile && window.BPProfile._D; (D.tax.concerns || []).forEach(function (k) { if (k.h === c) out = k.label; }); } catch (e) {}
        return out;
      };
      var item = function () { return routine().filter(function (x) { return x.h === box.dataset.handle; })[0]; };
      var fresh = function () { return { h: box.dataset.handle, v: Number(box.dataset.variant), w: (input && input.value && select && weeksOf(select.options[select.selectedIndex].textContent)) || weeks || 0, q: 1, s: true }; };
      var paint = function () {
        var it = item(), on = !!it, pl = plans();
        add.setAttribute('aria-pressed', on ? 'true' : 'false');
        add.textContent = on ? add.dataset.added : add.dataset.add;
        if (view) view.hidden = !on;
        if (!pick || !plist) return;
        add.setAttribute('aria-expanded', pick.hidden ? 'false' : 'true');
        plist.innerHTML = pl.map(function (g) { var inIt = !!it && Array.isArray(it.g) && it.g.indexOf(g.c) > -1; return '<button type="button" data-bp-plan-c="' + esc(g.c) + '" aria-pressed="' + inIt + '">' + esc(g.n || label(g.c)) + '</button>'; }).join('') +
          '<button type="button" data-bp-plan-c="" aria-pressed="' + (!!it && !(Array.isArray(it.g) && it.g.length)) + '">' + esc(add.dataset.none) + '</button>';
      };
      add.addEventListener('click', function () {
        if (pick && plans().length) { pick.hidden = !pick.hidden; return paint(); }      // choose among the plans
        var list = routine(), i = -1;
        list.forEach(function (x, k) { if (x.h === box.dataset.handle) i = k; });
        if (i > -1) list.splice(i, 1); else list.push(fresh());
        saveRoutine(list); paint();
      });
      if (pick) pick.addEventListener('click', function (e) {
        var b = e.target.closest('[data-bp-plan-c]'); if (!b) return;
        var c = b.getAttribute('data-bp-plan-c'), list = routine(), i = -1, on = b.getAttribute('aria-pressed') === 'true';
        list.forEach(function (x, k) { if (x.h === box.dataset.handle) i = k; });
        var it = i > -1 ? list[i] : fresh();
        if (i < 0) list.push(it);
        var g = Array.isArray(it.g) ? it.g.slice() : [];
        if (!c) { if (on) list.splice(list.indexOf(it), 1); else delete it.g; }                 // "No plan": in the list without a plan, or out of it
        else { g = on ? g.filter(function (x) { return x !== c; }) : g.concat(c); if (g.length) it.g = g; else list.splice(list.indexOf(it), 1); }
        saveRoutine(list); paint();
      });
      paint();
      if (window.BPProfile && window.BPProfile.ready) window.BPProfile.ready().then(function (D) { window.BPProfile._D = window.BPProfile._D || D; paint(); }).catch(function () {});
    }
  }

  /* ---------- My routine (routine page) ---------- */
  function esc(s) { var d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
  function today() { return new Date().toISOString().slice(0, 10); }
  function daysSince(d) { var t = Date.parse(d); return isNaN(t) ? 0 : Math.floor((Date.now() - t) / 86400000); }
  function setProfile(fn) {            // change other keys of the profile (have, goal) and keep everything in step
    var p = profile() || { v: 1 };
    fn(p);
    p.updated = today();
    try { localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) {}
    document.dispatchEvent(new CustomEvent('bp:profile', { detail: p }));
    document.dispatchEvent(new CustomEvent('bp:routine'));
  }
  /* Order of use inside a routine, and when a product is normally used (the customer can change the time). */
  var ORDER = { 'Cleansing oil & balm': 10, 'Cleanser': 12, 'Toner': 20, 'Toner pad': 21, 'Mist': 22, 'Essence': 25, 'Serum & ampoule': 30, 'Spot care': 32,
    'Eye care': 34, 'Lotion & emulsion': 40, 'Cream': 42, 'Face oil': 44, 'Lip care': 46, 'Sleeping mask': 48, 'Sunscreen': 50, 'Sun stick': 51, 'Sun cushion': 52 };
  function orderOf(p) { return p.step === 6 ? 60 : (ORDER[p.type] || p.step * 10 + 5); }
  function timeOf(r) {
    if (r.x.t === 'am' || r.x.t === 'pm' || r.x.t === 'both') return r.x.t;
    if (r.p.step === 5) return 'am';
    if (r.p.type === 'Sleeping mask' || r.p.type === 'Cleansing oil & balm' || r.p.step === 6) return 'pm';
    return 'both';
  }
  function initRoutine(el) {
    if (el.dataset.ready) return;
    el.dataset.ready = '1';
    var L = JSON.parse(el.querySelector('[data-mr-labels]').textContent), body = el.querySelector('[data-mr-body]');
    var more = el.querySelector('[data-mr-labels2]');
    if (more) { var L2 = JSON.parse(more.textContent); for (var lk in L2) L[lk] = L2[lk]; }
    var VIEW = 'bp-mr-view', view = 'all';
    var addOpen = false, pickSort = 'match';
    try { view = sessionStorage.getItem(VIEW) || 'all'; } catch (e) {}
    var cache = window.BPItemCache = window.BPItemCache || {}, money = function (c) { try { return new Intl.NumberFormat(document.documentElement.lang || 'en', { style: 'currency', currency: L.currency }).format(c / 100); } catch (e) { return (c / 100).toFixed(2); } };
    var money0 = function (c) { try { return new Intl.NumberFormat(document.documentElement.lang || 'en', { style: 'currency', currency: L.currency, maximumFractionDigits: 0 }).format(Math.round(c / 100)); } catch (e) { return String(Math.round(c / 100)); } };
    var fmtDate = function (d) { try { return new Date(d).toLocaleDateString(document.documentElement.lang || 'en', { day: 'numeric', month: 'short', year: 'numeric' }); } catch (e) { return d; } };
    function load(h) {
      if (!cache[h]) cache[h] = (function get(n) {       // shared with the other bp- script on the page; a throttled request is retried, only a 404 means the product is gone
        return fetch(root + 'products/' + encodeURIComponent(h) + '?view=bp-item', { credentials: 'same-origin' }).then(function (r) { if (r.status === 404) return null; if (!r.ok) throw 0; return r.json(); })
          .catch(function () { if (n) return new Promise(function (ok) { setTimeout(ok, 1500); }).then(function () { return get(n - 1); }); delete cache[h]; return undefined; });
      })(2);
      return cache[h];
    }
    function render() {
      var list = routine();
      Promise.all(list.map(function (x) { return load(x.h); })).then(function (prods) {
        var rows = [], gone = false;
        list.forEach(function (x, i) {
          var p = prods[i];
          if (!p) { if (p === null) gone = true; return; }
          var v = p.variants.filter(function (q) { return q.id === x.v; })[0] || p.variants[0];
          v.plans.forEach(function (pl) { pl.weeks = weeksOf(pl.name); });
          var plan = x.s && !x.o && v.plans.length ? (v.plans.filter(function (pl) { return pl.weeks === x.w; })[0] || bestPlan(v.plans, x.w || v.weeks)) : null;
          rows.push({ x: x, i: i, p: p, v: v, plan: plan });
        });
        rows.sort(function (a, b) { return orderOf(a.p) - orderOf(b.p) || a.i - b.i; });
        var shown = rows.filter(function (r) { var t = timeOf(r); return view === 'all' || t === 'both' || t === view; });
        // on the My plans page the total and the order follow the plan chosen there (assets/bp-plan.js sets BPPlanScope); a product shared by several plans is one list entry, so it is counted once
        var scope = typeof window.BPPlanScope === 'function' ? window.BPPlanScope : function () { return true; };
        var anyPlans = rows.some(function (r) { return r.v.plans.length && !r.x.o && scope(r.x); }), now = 0, subs = 0, saveNow = 0, saveYear = 0, buy = 0;
        rows.forEach(function (r) {
          if (r.x.o || !r.v.available || !scope(r.x)) return;
          var q = r.x.q || 1; buy++;
          now += (r.plan ? r.plan.price : r.v.price) * q;
          if (r.plan) { subs++; var s = (r.v.price - r.plan.price) * q; if (s > 0 && r.plan.weeks) { saveNow += s; saveYear += s * 52 / r.plan.weeks; } }
        });
        var html = '<div class="bp-mr__goal" data-mr-goal></div>';
        if (rows.length) {
          html += '<div class="bp-mr__views" role="group" aria-label="' + esc(L.view_label) + '">' + ['all', 'am', 'pm'].map(function (k) {
            return '<button type="button" data-mr-view="' + k + '" aria-pressed="' + (view === k) + '">' + esc(L['view_' + k]) + '</button>'; }).join('') + '</div>';
          if (view !== 'all') html += '<p class="bp-mr__order">' + esc(L['order_' + view]) + '</p>';
          html += '<ol class="bp-mr__list' + (view === 'all' ? '' : ' is-ordered') + '" role="list">';
          if (!shown.length) html += '<li class="bp-mr__none">' + esc(L.none_view) + '</li>';
          shown.forEach(function (r, n) {
            var v = r.v, x = r.x, q = x.q || 1, unit = r.plan ? r.plan.price : v.price, t = timeOf(r);
            var lasts = v.days ? (v.days < 21 ? L.lasts_days.replace('[n]', v.days) : L.lasts_weeks.replace('[n]', Math.round(v.days / 7))) : '', left = '';
            if (x.o && x.d && v.days) {
              var rem = v.days * q - daysSince(x.d);
              left = rem <= 0 ? L.own_out : rem <= 14 ? L.own_low.replace('[n]', rem) : L.own_left.replace('[n]', Math.round(rem / 7));
              left = '<p class="bp-mr__left' + (rem <= 14 ? ' is-low' : '') + '">' + esc(left) + '</p>';
            }
            html += '<li class="bp-mr__row' + (v.available ? '' : ' is-out') + (x.o ? ' is-own' : '') + '" data-i="' + r.i + '">' +
              '<a class="bp-mr__img" href="' + esc(r.p.url) + '">' + (view !== 'all' ? '<span class="bp-mr__num" aria-hidden="true">' + (n + 1) + '</span>' : '') + (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" loading="lazy" width="72" height="72">' : '') + '</a>' +
              '<div class="bp-mr__main"><p class="bp-mr__step">' + esc(L['step_' + r.p.step] || L.step_9) + (view === 'all' && t !== 'both' ? ' · ' + esc(L['time_' + t]) : '') + '</p>' +
              '<a class="bp-mr__title" href="' + esc(r.p.url) + '">' + esc(r.p.title) + '</a>' +
              '<p class="bp-mr__meta">' + esc([v.title !== 'Default Title' && r.p.variants.length > 1 ? v.title : '', v.pack, lasts].filter(Boolean).join(' · ')) + '</p>' + left +
              (v.available || x.o ? '' : '<p class="bp-mr__out">' + esc(L.sold_out) + '</p>') +
              '<div class="bp-mr__controls">' +
              (v.plans.length && !x.o
                ? '<label class="bp-mr__field"><span>' + esc(L.delivery) + '</span><select data-mr-plan>' +
                  '<option value="0"' + (r.plan ? '' : ' selected') + '>' + esc(L.once) + '</option>' +
                  v.plans.map(function (pl) { return '<option value="' + pl.weeks + '"' + (r.plan && r.plan.id === pl.id ? ' selected' : '') + '>' + esc(pl.name) + (v.weeks && bestPlan(v.plans, v.weeks).id === pl.id ? ' (' + esc(L.recommended) + ')' : '') + '</option>'; }).join('') +
                  '</select></label>'
                : '') +
              (x.o ? '' : '<label class="bp-mr__field bp-mr__field--qty"><span>' + esc(L.qty) + '</span><select data-mr-qty>' + [1, 2, 3, 4, 5].map(function (k) { return '<option' + (k === q ? ' selected' : '') + '>' + k + '</option>'; }).join('') + '</select></label>') +
              '<label class="bp-mr__field bp-mr__field--time"><span>' + esc(L.when) + '</span><select data-mr-time>' + ['both', 'am', 'pm'].map(function (k) { return '<option value="' + k + '"' + (t === k ? ' selected' : '') + '>' + esc(L['time_' + k]) + '</option>'; }).join('') + '</select></label>' +
              '<label class="bp-mr__own"><input type="checkbox" data-mr-own' + (x.o ? ' checked' : '') + '> <span>' + esc(L.own) + '</span></label>' +
              '<button type="button" class="bp-mr__rm" data-mr-rm aria-label="' + esc(L.remove + ': ' + r.p.title) + '">' + esc(L.remove) + '</button>' +
              '</div></div>' +
              '<p class="bp-mr__price">' + (x.o ? '<span class="bp-mr__have">' + esc(L.own_tag) + '</span>' : esc(money(unit * q)) + (r.plan && r.plan.price < v.price ? '<s>' + esc(money(v.price * q)) + '</s>' : '')) + '</p></li>';
          });
          html += '</ol>';
        } else html += '<p class="bp-mr__empty">' + esc(L.empty) + '</p>';
        html += '<div class="bp-mr__gaps" data-mr-gaps></div>';
        if (rows.length) {
          html += '<div class="bp-mr__foot"><p class="bp-mr__total"><span>' + esc(L.today) + '</span><strong>' + esc(money(now)) + '</strong></p>' +
            (saveNow > 0 ? '<p class="bp-mr__save">' + esc(L.save.replace('[now]', money(saveNow)).replace('[year]', money0(saveYear))) + '</p>' : '') +
            '<p class="bp-mr__note">' + esc(!buy ? L.note_own : subs ? L.note_sub : anyPlans ? L.note_mixed : L.note_once) + '</p>' +
            (buy ? '<button type="button" class="bp-btn bp-mr__go" data-mr-go>' + esc(subs ? L.go_sub : L.go_once) + '</button>' : '') +
            '<p class="bp-mr__status" role="status" data-mr-status></p>' +
            '<p class="bp-mr__manage">' + esc(L.manage_text) + ' <a href="' + esc(L.account_url) + '">' + esc(L.manage_link) + '</a></p></div>';
        }
        body.innerHTML = html;
        body._rows = rows;
        goalCard();
        if (view === 'all') gaps(rows, list);
        if (gone) saveRoutine(list.filter(function (x, i) { return prods[i] !== null; }));
      });
    }

    /* My goals: up to 6 things to work on, each for a set number of weeks, in priority order (profile key `goals`:
       c what, w weeks, d start date, r review answer, rd review date, p paused since; `past`: archived goals;
       the older single `goal` is read as a one-item list). Goals come from the profile's own lists: skin concerns, and the hair, body
       and make-up finish preferences (their `c` is "x-" + a slug of the preference, so every goal id is a plain
       slug). The goal also joins the profile (concerns, or preferences), so matches across the site use it.
       Skin goal -> the routine-gap suggestions favour products that target it. Hair, body or make-up goal ->
       products for it are listed under the card. The review is asked here when the time is up; the customer can
       also put the review date in their own calendar. No promise of a result is made. */
    function goalList(t) {
      var slug = function (v) { return 'x-' + v.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); };
      var out = [{ g: 'skin', items: t.concerns.map(function (k) { return { id: k.h, label: k.label }; }) }];
      (t.prefs || []).forEach(function (sec) { sec.groups.forEach(function (gr) {
        var key = gr.k === 'hair' ? 'hair' : gr.k === 'body' ? 'body' : gr.k === 'finish' ? 'makeup' : '';
        if (key) out.push({ g: key, items: gr.options.map(function (o) { return { id: slug(o.v.replace(/^attr:/, '')), label: o.label, pref: o.v, i: o.i }; }) });
      }); });
      return out;
    }
    function goalFind(t, id) {
      var hit = null;
      goalList(t).forEach(function (gr) { gr.items.forEach(function (it) { if (it.id === id) { hit = it; hit.g = gr.g; } }); });
      return hit;
    }
    function goalPicks(D, c, box) {          // products for a hair / body / make-up goal: one best match, then a ranked list; flagged products stay visible, last
      var inList = {}, cand = [], pf = window.BPProfile.load() || {}, total = 0, con = D.tax.conBy[c.id];
      var col = c.pref ? 9 : 5, idx = c.pref ? c.i : con ? con.i : -1;        // a preference goal reads the product attributes, a skin goal the concerns it targets
      routine().forEach(function (x) { inList[x.h] = 1; });
      for (var h in D.p) {
        var r = D.p[h];
        if (!r[col] || r[col].indexOf(idx) < 0) continue;
        total++;
        if (inList[h]) continue;
        var e = window.BPProfile.evaluate(h);
        if (!e) continue;
        cand.push({ h: h, e: e, flag: e.level === 'allergen' ? 3 : e.level === 'review' ? 2 : e.level === 'unverified' ? 1 : 0, price: r[3] || 0,
          score: (e.level === 'great' ? 4 : e.level === 'good' ? 2 : 0) + (r[4] === 0 ? 0.5 : 0) + (pf.budget && r[3] <= pf.budget ? 1 : 0) });
      }
      var mix = function (t) { var x = 7; for (var k = 0; k < t.length; k++) x = (x * 31 + t.charCodeAt(k)) | 0; return x; };
      cand.sort(function (a, b) {
        var d = pickSort === 'price' ? (a.price - b.price) || (a.flag - b.flag) : (a.flag - b.flag) || (b.score - a.score);
        return d || mix(a.h) - mix(b.h);
      });
      var shown = cand.slice(0, 8);
      var paint = function (ps, last) {        // called twice: when the first three products have loaded, then with all of them
        if (!document.documentElement.contains(box)) return;
        var rows = [];
        ps.forEach(function (p, i) {
          if (!p || rows.length >= 6) return;
          var v = p.variants.filter(function (q) { return q.available; })[0];
          if (v) rows.push({ p: p, v: v, k: shown[i] });
        });
        if (!rows.length) { if (last) box.innerHTML = '<p class="bp-mr__picknote">' + esc(L.pick_fail) + '</p>'; return; }
        var key = String(c.pref || '').replace(/^attr:/, '').split(':'), FKEY = { body: 'care_focus', hair: 'care_focus', finish: 'makeup_finish', shade: 'base_shade' };       // the shop filter behind each kind of goal
        var all = key.length > 1 && FKEY[key[0]] ? root + 'collections/all?filter.p.m.beauty.' + FKEY[key[0]] + '=' + encodeURIComponent(key.slice(1).join(':')) : '';
        if (!c.pref && con && D.tax.filters && D.tax.filters.concerns) all = root + 'collections/all?' + D.tax.filters.concerns + '=' + encodeURIComponent(con.id);
        var st = function (k) { return k.e.level ? '<span class="bp-mr__st bp-mr__st--' + k.e.level + '"><i aria-hidden="true"></i>' + esc(L['lv_' + k.e.level]) + '</span>' : ''; };   // same statuses as the Shop page
        var note = function (k) {
          var a = k.e.alerts[0];
          if (a) return (a.kind === 'confirmed' ? L.al_confirmed : L.al_group).replace('[ing]', a.ing.slice(0, 3).join(', ')).replace('[group]', a.group || '');
          return k.e.level === 'unverified' ? (k.e.unknown || '') : '';
        };
        var add = function (r) { return 'data-mr-add="' + esc(r.p.handle) + '" data-v="' + r.v.id + '" data-w="' + (r.v.weeks || 0) + '"'; };
        var meta = function (r) { return esc([r.v.price_text, r.v.pack].filter(Boolean).join(' · ')); };
        var html = '<div class="bp-mr__pickhead"><p class="bp-mr__goal-sub">' + esc(L.goal_picks) + '</p>' + (all ? '<a class="bp-mr__seeall" href="' + esc(all) + '">' + esc(L.pick_all.replace('[n]', total)) + '</a>' : '') + '</div>' +
          '<div class="bp-mr__views bp-mr__sorts" role="group" aria-label="' + esc(L.pick_sort) + '">' + ['match', 'price'].map(function (k) {
            return '<button type="button" data-goal-sort="' + k + '" aria-pressed="' + (pickSort === k) + '">' + esc(L['pick_sort_' + k]) + '</button>'; }).join('') + '</div>';
        var hero = pickSort === 'match' && !rows[0].k.flag && rows[0].k.e.level ? rows.shift() : null;
        if (hero) html += '<div class="bp-mr__hero"><a class="bp-mr__hero-img" href="' + esc(hero.p.url) + '">' + (hero.p.image ? '<img src="' + esc(hero.p.image) + '" alt="" loading="lazy" width="240" height="240">' : '') + st(hero.k) + '</a>' +
          '<div class="bp-mr__hero-main"><p class="bp-mr__hero-k">' + esc(L.pick_best) + '</p><a class="bp-mr__title" href="' + esc(hero.p.url) + '">' + esc(hero.p.title) + '</a><p class="bp-mr__meta">' + meta(hero) + '</p>' +
          '<ul class="bp-mr__why" role="list">' + hero.k.e.reasons.slice(0, 3).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
          '<button type="button" class="bp-btn bp-mr__hero-add" ' + add(hero) + '>' + esc(box.getAttribute('data-add-label') || L.gap_add) + '</button></div></div>';
        if (rows.length) html += '<ul class="bp-mr__ranked" role="list">' + rows.map(function (r) {
          var n = note(r.k);
          return '<li><a class="bp-mr__img" href="' + esc(r.p.url) + '">' + (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" loading="lazy" width="56" height="56">' : '') + '</a>' +
            '<div class="bp-mr__main">' + st(r.k) + '<a class="bp-mr__title" href="' + esc(r.p.url) + '">' + esc(r.p.title) + '</a><p class="bp-mr__meta">' + meta(r) + '</p>' +
            '<p class="bp-mr__picknote' + (n ? ' is-flag' : '') + '">' + esc(n || r.k.e.reasons[0] || '') + '</p></div>' +
            '<button type="button" class="bp-mr__plus" ' + add(r) + ' aria-label="' + esc((box.getAttribute('data-add-label') || L.gap_add) + ': ' + r.p.title) + '">+</button></li>'; }).join('') + '</ul>';
        box.innerHTML = html;
      };
      if (!cand.length) { box.innerHTML = '<p class="bp-mr__picknote">' + esc(L.pick_none) + '</p>'; return; }
      if (!box.querySelector('.bp-mr__hero, .bp-mr__ranked')) box.innerHTML = '<p class="bp-mr__picknote">' + esc(L.pick_loading) + '</p>';
      var got = [], get = function (k) { return load(k.h); };
      Promise.all(shown.slice(0, 3).map(get)).then(function (a) { got = a; paint(got, shown.length <= 3); return Promise.all(shown.slice(3).map(get)); })
        .then(function (b) { if (shown.length > 3) paint(got.concat(b), true); })
        .catch(function () { paint(got, true); });
    }
    function goalsOf(p) { return Array.isArray(p.goals) ? p.goals : (p.goal ? [p.goal] : []); }
    function setGoals(fn) { setProfile(function (p) { var l = goalsOf(p).slice(); fn(l, p); p.goals = l; delete p.goal; }); }
    /* For the My Korean Care page (assets/bp-plan.js): the goal lists and the ranked products of a goal. */
    window.BPGoals = {
      list: function () { return window.BPProfile.ready().then(function (D) { return goalList(D.tax); }); },
      find: function (id) { return window.BPProfile.ready().then(function (D) { return goalFind(D.tax, id); }); },
      picks: function (id, box) { return window.BPProfile.ready().then(function (D) { var c = goalFind(D.tax, id); if (c) goalPicks(D, c, box); }); },
      sort: function (k) { pickSort = k === 'price' ? 'price' : 'match'; }
    };
    function goalCard() {
      var box = body.querySelector('[data-mr-goal]');
      if (!box || !window.BPProfile || el.closest('[data-bp-plan-page]')) return;       // on the plan page goals are set up by bp-plan.js
      window.BPProfile.ready().then(function (D) {
        if (!body.contains(box)) return;
        var pf = profile() || {}, t = D.tax, list = goalsOf(pf), used = {}, picks = [], html = '<h3 class="bp-mr__goal-h">' + esc(L.goal_h) + '</h3>';
        var link = function (attr, label) { return '<button type="button" class="bp-sub__view bp-mr__linkbtn" ' + attr + '>' + esc(label) + '</button>'; };
        list.forEach(function (g, i) {
          var c = goalFind(t, g.c);
          if (!c) return;
          used[g.c] = 1;
          var days = Math.max(0, daysSince(g.d) - (g.p ? daysSince(g.p) : 0)), total = g.w * 7, end = new Date(Date.parse(g.d) + total * 86400000), endIso = end.toISOString().slice(0, 10), week = Math.min(g.w, Math.floor(days / 7) + 1);
          html += '<div class="bp-mr__goal-item' + (g.p ? ' is-paused' : '') + '" data-gi="' + i + '"><p class="bp-mr__goal-t"><span class="bp-mr__goal-n" role="img" aria-label="' + esc(L.goal_priority.replace('[n]', i + 1)) + '">' + (i + 1) + '</span>' + esc(c.label) + '</p>';
          if (g.r) {
            html += '<p class="bp-mr__goal-p">' + esc(L['goal_after_' + g.r]) + '</p>' +
              (g.r === 'same' ? '<div class="bp-mr__gap-actions"><button type="button" class="bp-sub__add" data-goal-extend>' + esc(L.goal_extend) + '</button></div>' : '');
          } else if (g.p) {
            html += '<p class="bp-mr__goal-p">' + esc(L.goal_paused.replace('[date]', fmtDate(g.p))) + '</p>';
          } else if (days >= total) {
            html += '<p class="bp-mr__goal-p"><strong>' + esc(L.goal_due.replace('[n]', g.w)) + '</strong> ' + esc(L.goal_ask) + '</p><div class="bp-mr__gap-actions">' +
              ['better', 'same', 'worse'].map(function (k) { return '<button type="button" class="bp-sub__add" data-goal-review="' + k + '">' + esc(L['goal_' + k]) + '</button>'; }).join('') + '</div>';
          } else {
            var cal = 'https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + encodeURIComponent(L.goal_cal_title.replace('[goal]', c.label)) +
              '&dates=' + endIso.replace(/-/g, '') + '/' + new Date(end.getTime() + 86400000).toISOString().slice(0, 10).replace(/-/g, '') + '&details=' + encodeURIComponent(location.origin + location.pathname + '?tab=progress');
            var wk = L.goal_week.replace('[w]', week).replace('[n]', g.w).replace('[date]', fmtDate(endIso));
            html += '<p class="bp-mr__goal-p">' + esc(wk) + '</p>' +
              '<div class="bp-mr__bar" role="img" aria-label="' + esc(wk) + '"><span style="width:' + Math.max(4, Math.min(100, Math.round(days * 100 / total))) + '%"></span></div>' +
              '<p class="bp-mr__goal-note">' + esc((c.pref ? L.goal_note_other : L.goal_note).replace('[goal]', c.label.toLowerCase())) + '</p>' +
              '<div class="bp-mr__gap-actions"><a class="bp-sub__add" href="' + esc(cal) + '" target="_blank" rel="noopener">' + esc(L.goal_cal) + '</a></div>' +
              (c.pref ? '<div data-goal-picks="' + picks.length + '"></div>' : '');
            if (c.pref) picks.push(c);
          }
          html += '<div class="bp-mr__goal-manage">' + (i ? link('data-goal-up', L.goal_up) : '') + (g.r ? '' : link('data-goal-pause', g.p ? L.goal_resume : L.goal_pause)) + link('data-goal-archive', L.goal_archive) + '</div></div>';
        });
        var count = Object.keys(used).length;
        if (count >= 6) html += '<p class="bp-mr__goal-note">' + esc(L.goal_max) + '</p>';
        else if (count && !addOpen) html += '<div class="bp-mr__goal-more"><button type="button" class="bp-sub__add" data-goal-open>' + esc(L.goal_add) + '</button></div>';
        else {
          html += (count ? '' : '<p class="bp-mr__goal-p">' + esc(L.goal_intro) + '</p>') + '<div class="bp-mr__goal-form">' +
            '<label class="bp-mr__field"><span>' + esc(L.goal_what) + '</span><select data-goal-c>' + goalList(t).map(function (gr) {
              var items = gr.items.filter(function (k) { return !used[k.id]; });
              return items.length ? '<optgroup label="' + esc(L['goal_g_' + gr.g]) + '">' + items.map(function (k) { return '<option value="' + esc(k.id) + '"' + (k.pref ? ' data-pref="' + esc(k.pref) + '"' : '') + (!count && (pf.concerns || [])[0] === k.id ? ' selected' : '') + '>' + esc(k.label) + '</option>'; }).join('') + '</optgroup>' : ''; }).join('') + '</select></label>' +
            '<label class="bp-mr__field bp-mr__field--weeks"><span>' + esc(L.goal_for) + '</span><select data-goal-w>' + [4, 8, 12, 16].map(function (w) { return '<option value="' + w + '"' + (w === 12 ? ' selected' : '') + '>' + esc(L.goal_weeks.replace('[n]', w)) + '</option>'; }).join('') + '</select></label>' +
            '<button type="button" class="bp-sub__add" data-goal-set>' + esc(count ? L.goal_add : L.goal_set) + '</button>' + (count ? link('data-goal-cancel', L.goal_cancel) : '') + '</div>';
        }
        var past = (Array.isArray(pf.past) ? pf.past : []).map(function (g, i) { var c = goalFind(t, g.c); return c && !used[g.c] ? '<li>' + esc(c.label) + ' ' + link('data-goal-restore="' + i + '"', L.goal_restore) + '</li>' : ''; }).join('');
        if (past) html += '<p class="bp-mr__goal-sub">' + esc(L.goal_past) + '</p><ul class="bp-mr__goal-past" role="list">' + past + '</ul>';
        box.innerHTML = html;
        picks.forEach(function (c, n) { var pk = box.querySelector('[data-goal-picks="' + n + '"]'); if (pk) goalPicks(D, c, pk); });
      }).catch(function () {});
    }

    /* Routine gaps: a main step (1 Cleanse ... 5 Protect) with no product in the list and not hidden by the customer ("Hide":
       they have one from elsewhere, skip the step, or not now; profile key `have`). For each one, suggest the product of that step that best fits the customer's beauty profile, using
       the same matching rules as the rest of the site (BPProfile.evaluate: never a product with an ingredient
       alert); products that target the skin goal come first. No profile yet -> the gap is named and links to the
       profile and to the step's products, without a product suggestion. */
    var STEP_COL = { 1: 'routine-cleanse', 2: 'routine-tone', 3: 'routine-treat', 4: 'routine-moisturise', 5: 'routine-protect' }, gapRun = 0;
    function gaps(rows, list) {
      var box = body.querySelector('[data-mr-gaps]'), have = {}, inList = {}, pf0 = profile() || {}, own = (pf0.have || []).filter(function (s) { return s >= 1 && s <= 5; });
      if (!box) return;
      rows.forEach(function (r) { have[r.p.step] = 1; });
      list.forEach(function (x) { inList[x.h] = 1; });
      var missing = [1, 2, 3, 4, 5].filter(function (st) { return !have[st] && own.indexOf(st) < 0; }), run = ++gapRun;
      var ownHtml = own.length ? '<p class="bp-mr__havelist"><button type="button" class="bp-mr__linkbtn" data-mr-unhide>' + esc(L.have_list.replace('[n]', own.length)) + '</button></p>' : '';   // hidden steps: one link brings them all back
      if (!missing.length || !window.BPProfile) { box.innerHTML = ownHtml; return; }
      window.BPProfile.ready().then(function (D) {
        var pf = window.BPProfile.load();
        var filled = !!(pf && (pf.skin_type || pf.sensitivity || (pf.concerns || []).length || (pf.groups || []).length || (pf.avoid || []).length));
        var goalW = {}, gn = 0;      // skin goals in progress: the first in priority weighs most
        goalsOf(pf || {}).forEach(function (g) { var k = !g.p && !g.r && D.tax.conBy[g.c]; if (k && goalW[k.i] === undefined) goalW[k.i] = gn++ ? 2 : 3; });
        var goalScore = function (r) { var m = 0; (r[5] || []).forEach(function (ci) { if (goalW[ci] > m) m = goalW[ci]; }); return m; };
        return Promise.all(missing.map(function (st) {
          if (!filled) return { st: st, pick: null };
          var cand = [];
          for (var h in D.p) {
            var r = D.p[h];
            if (r[2] !== st - 1 || inList[h]) continue;
            var e = window.BPProfile.evaluate(h);
            if (!e || e.alerts.length || !e.level) continue;
            cand.push([h, (e.level === 'great' ? 4 : 2) + goalScore(r) + (r[4] === 0 ? 0.5 : 0) + (pf.budget && r[3] <= pf.budget ? 1 : 0) + e.reasons.length * 0.1, e]);
          }
          var mix = function (t) { var x = 7; for (var k = 0; k < t.length; k++) x = (x * 31 + t.charCodeAt(k)) | 0; return x; };   // equal matches: a stable order that does not favour brands starting with A
          cand.sort(function (a, b) { return b[1] - a[1] || mix(a[0]) - mix(b[0]); });
          cand = cand.slice(0, 5);
          return Promise.all(cand.map(function (c) { return load(c[0]); })).then(function (ps) {
            var pick = null;
            ps.forEach(function (p, i) {
              if (!p) return;
              var v = p.variants.filter(function (q) { return q.available && q.eligible !== false; })[0];
              if (!v) return;
              var sc = v.plans.length ? 1 : 0;                 // among the best matches, prefer one that can be subscribed to
              if (!pick || sc > pick.sc) pick = { p: p, v: v, e: cand[i][2], sc: sc };
            });
            return { st: st, pick: pick };
          });
        })).then(function (res) { return { res: res, filled: filled }; });
      }).then(function (o) {
        if (run !== gapRun || !body.contains(box)) return;
        var picks = o.res.filter(function (g) { return g.pick; });
        var html = '<h3 class="bp-mr__gaps-h">' + esc(L.gap_h) + '</h3>' +
          (picks.length > 1 ? '<p class="bp-mr__gap-all"><button type="button" class="bp-sub__add" data-mr-addall>' + esc(L.gap_addall.replace('[n]', picks.length)) + '</button></p>' : '') + '<ul class="bp-mr__gaplist" role="list">';
        o.res.forEach(function (g) {
          var all = root + 'collections/' + STEP_COL[g.st], haveBtn = '<button type="button" class="bp-sub__view bp-mr__linkbtn" data-mr-have="' + g.st + '">' + esc(L.have_one) + '</button>';
          html += '<li class="bp-mr__gap"><p class="bp-mr__step">' + esc(L['step_' + g.st]) + '</p><p class="bp-mr__gap-t">' + esc(L['gap_' + g.st]) + '</p><p class="bp-mr__gap-why">' + esc(L['gap_why_' + g.st]) + '</p>';
          if (g.pick) {
            var p = g.pick.p, v = g.pick.v, why = g.pick.e.reasons.slice(0, 2).join(' · ');
            html += '<div class="bp-mr__sugg"><a class="bp-mr__img" href="' + esc(p.url) + '">' + (p.image ? '<img src="' + esc(p.image) + '" alt="" loading="lazy" width="56" height="56">' : '') + '</a>' +
              '<div class="bp-mr__main"><p class="bp-mr__match">' + esc(g.pick.e.level === 'great' ? L.gap_great : L.gap_good) + '</p><a class="bp-mr__title" href="' + esc(p.url) + '">' + esc(p.title) + '</a>' +
              '<p class="bp-mr__meta">' + esc([v.price_text, v.pack, why].filter(Boolean).join(' · ')) + '</p>' +
              '<div class="bp-mr__gap-actions"><button type="button" class="bp-sub__add" data-mr-add="' + esc(p.handle) + '" data-v="' + v.id + '" data-w="' + (v.weeks || 0) + '">' + esc(L.gap_add) + '</button>' +
              '<a class="bp-sub__view" href="' + esc(all) + '">' + esc(L.gap_all) + '</a>' + haveBtn + '</div></div></div>';
          } else {
            html += '<div class="bp-mr__gap-actions">' + (o.filled ? '' : '<a class="bp-sub__add" href="' + esc(L.profile_url) + '">' + esc(L.gap_profile) + '</a>') +
              '<a class="bp-sub__view" href="' + esc(all) + '">' + esc(L.gap_all) + '</a>' + haveBtn + '</div>';
          }
          html += '</li>';
        });
        box.innerHTML = html + '</ul>' + ownHtml;
      }).catch(function () {});
    }
    body.addEventListener('change', function (e) {
      var row = e.target.closest('[data-i]'); if (!row) return;
      var list = routine(), x = list[Number(row.dataset.i)]; if (!x) return;
      if (e.target.matches('[data-mr-plan]')) { var w = Number(e.target.value); x.s = w > 0; if (w) x.w = w; }
      else if (e.target.matches('[data-mr-qty]')) x.q = Number(e.target.value);
      else if (e.target.matches('[data-mr-time]')) x.t = e.target.value;
      else if (e.target.matches('[data-mr-own]')) { x.o = e.target.checked; if (x.o) x.d = today(); else delete x.d; }
      else return;
      saveRoutine(list);
    });
    body.addEventListener('click', function (e) {
      var q = function (sel) { return e.target.closest(sel); };
      var rm = q('[data-mr-rm]'), go = q('[data-mr-go]'), ad = q('[data-mr-add]'), vw = q('[data-mr-view]'), hv = q('[data-mr-have]'), uh = q('[data-mr-unhave]');
      var newItem = function (b) { return { h: b.dataset.mrAdd, v: Number(b.dataset.v), w: Number(b.dataset.w) || 0, q: 1, s: true }; };
      if (rm) { var list = routine(); list.splice(Number(rm.closest('[data-i]').dataset.i), 1); saveRoutine(list); }
      if (ad) { var l2 = routine(); if (!l2.some(function (x) { return x.h === ad.dataset.mrAdd; })) { l2.push(newItem(ad)); saveRoutine(l2); } }
      if (q('[data-mr-addall]')) { var l3 = routine(); [].forEach.call(body.querySelectorAll('[data-mr-add]'), function (b) { if (!l3.some(function (x) { return x.h === b.dataset.mrAdd; })) l3.push(newItem(b)); }); saveRoutine(l3); }
      if (vw) { view = vw.dataset.mrView; try { sessionStorage.setItem(VIEW, view); } catch (err) {} render(); }
      if (hv) setProfile(function (p) { p.have = (p.have || []).filter(function (s) { return s !== Number(hv.dataset.mrHave); }).concat(Number(hv.dataset.mrHave)); });
      if (uh || q('[data-mr-unhide]')) setProfile(function (p) { p.have = []; });
      var gi = q('[data-gi]'), gix = gi ? Number(gi.dataset.gi) : -1;
      var shift = function (d, n) { return new Date(Date.parse(d) + n * 86400000).toISOString().slice(0, 10); };
      if (q('[data-goal-open]')) { addOpen = true; goalCard(); }
      if (q('[data-goal-cancel]')) { addOpen = false; goalCard(); }
      if (q('[data-goal-sort]')) { pickSort = q('[data-goal-sort]').dataset.goalSort; goalCard(); }
      if (q('[data-goal-set]')) {
        var gs = body.querySelector('[data-goal-c]'), gc = gs.value, gp = gs.options[gs.selectedIndex].getAttribute('data-pref'), gw = Number(body.querySelector('[data-goal-w]').value);
        addOpen = false;
        if (gc) setGoals(function (l, p) {
          if (l.some(function (g) { return g.c === gc; }) || l.length >= 6) return;
          var g = { c: gc, w: gw, d: today() };
          if (gp) { p.types = p.types || []; if (p.types.indexOf(gp) < 0) { p.types.push(gp); g.a = 1; } }       // a hair, body or make-up goal joins the preferences
          else if ((p.concerns || []).indexOf(gc) < 0) { p.concerns = (p.concerns || []).concat(gc); }
          l.push(g);
          p.past = (p.past || []).filter(function (o) { return o.c !== gc; });
        });
      }
      if (q('[data-goal-archive]') && gix > -1) window.BPProfile.ready().then(function (D) {
        setGoals(function (l, p) {       // a preference that only the goal added leaves with it
          var g = l[gix]; if (!g) return;
          var it = g.a && goalFind(D.tax, g.c);
          if (it && it.pref) p.types = (p.types || []).filter(function (v) { return v !== it.pref; });
          l.splice(gix, 1);
          p.past = [{ c: g.c, w: g.w }].concat((p.past || []).filter(function (o) { return o.c !== g.c; })).slice(0, 12);
        });
      });
      if (q('[data-goal-up]') && gix > 0) setGoals(function (l) { var g = l[gix]; l[gix] = l[gix - 1]; l[gix - 1] = g; });
      if (q('[data-goal-pause]') && gix > -1) setGoals(function (l) {
        var g = l[gix]; if (!g) return;
        if (g.p) { g.d = shift(g.d, Math.max(0, daysSince(g.p))); delete g.p; } else g.p = today();       // paused weeks do not count
      });
      if (q('[data-goal-extend]') && gix > -1) setGoals(function (l) { var g = l[gix]; if (g) { g.w = Math.min(26, g.w + 4); delete g.r; delete g.rd; } });
      var rs = q('[data-goal-restore]');
      if (rs) window.BPProfile.ready().then(function (D) {
        setGoals(function (l, p) {
          var o = (p.past || [])[Number(rs.dataset.goalRestore)]; if (!o || l.length >= 6 || l.some(function (g) { return g.c === o.c; })) return;
          var g = { c: o.c, w: o.w || 12, d: today() }, it = goalFind(D.tax, o.c);
          if (it && it.pref) { p.types = p.types || []; if (p.types.indexOf(it.pref) < 0) { p.types.push(it.pref); g.a = 1; } }
          l.push(g);
          p.past = p.past.filter(function (x) { return x.c !== o.c; });
        });
      });
      var rv = q('[data-goal-review]');
      if (rv && gix > -1) setGoals(function (l) { var g = l[gix]; if (g) { g.r = rv.dataset.goalReview; g.rd = today(); } });
      if (go) {
        var inScope = typeof window.BPPlanScope === 'function' ? window.BPPlanScope : function () { return true; };
        var items = (body._rows || []).filter(function (r) { return r.v.available && !r.x.o && inScope(r.x); }).map(function (r) {
          var it = { id: r.v.id, quantity: r.x.q || 1, properties: { _routine: '1' } };
          if (r.plan) it.selling_plan = r.plan.id;
          return it;
        });
        var st = body.querySelector('[data-mr-status]');
        if (!items.length) { st.textContent = L.nothing; return; }
        go.disabled = true; st.textContent = L.adding;
        fetch(root + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, credentials: 'same-origin', body: JSON.stringify({ items: items }) })
          .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.description || j.message || ''); return j; }); })
          .then(function () { location.href = root + 'cart'; })
          .catch(function (err) { go.disabled = false; st.textContent = L.error + (err && err.message ? ' ' + err.message : ''); });
      }
    });
    document.addEventListener('bp:routine', render);
    render();
  }

  /* ---------- cart: switch a one-time line to a subscription (snippets/bp-cart-subscribe.liquid) ---------- */
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-bp-cart-sub-go]');
    if (!b) return;
    var box = b.closest('[data-bp-cart-sub]'), sel = box.querySelector('select'), st = box.querySelector('[data-bp-cart-sub-status]');
    b.disabled = true;
    fetch(root + 'cart/change.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, credentials: 'same-origin',
      body: JSON.stringify({ id: box.dataset.key, quantity: Number(box.dataset.qty) || 1, selling_plan: Number(sel.value) }) })
      .then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function () { location.reload(); })
      .catch(function () { b.disabled = false; if (st) st.textContent = box.dataset.error; });
  });

  function boot() {
    [].forEach.call(document.querySelectorAll('[data-bp-sub]'), initProduct);
    [].forEach.call(document.querySelectorAll('[data-bp-my-routine]'), initRoutine);
  }
  window.BPSubscribe = { boot: boot, weeksOf: weeksOf, bestPlan: bestPlan };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  // the product section is re-rendered when the shopper picks another variant
  new MutationObserver(function () { if (document.querySelector('[data-bp-sub]:not([data-ready])')) boot(); }).observe(document.documentElement, { childList: true, subtree: true });
})();
