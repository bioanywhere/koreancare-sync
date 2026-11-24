/*
  beauty plan: purchase options and "My routine".
  1. Product page (snippets/bp-subscribe.liquid): One-time / Subscribe switch, delivery frequency with the
     recommended refill interval pre-selected, and the "Add to my routine" button.
  2. Routine page (snippets/bp-my-routine.liquid): the customer's own routine, one product per line, each with its
     own refill interval; "Subscribe to my routine" puts every line in the cart with its own plan. Missing main
     steps are pointed out with a product matched to the customer's beauty profile ("routine gaps").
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
    var add = box.querySelector('[data-bp-routine-add]'), view = box.querySelector('[data-bp-routine-view]');
    if (add) {
      var paint = function () {
        var on = routine().some(function (x) { return x.h === box.dataset.handle; });
        add.setAttribute('aria-pressed', on ? 'true' : 'false');
        add.textContent = on ? add.dataset.added : add.dataset.add;
        if (view) view.hidden = !on;
      };
      add.addEventListener('click', function () {
        var list = routine(), i = -1;
        list.forEach(function (x, k) { if (x.h === box.dataset.handle) i = k; });
        if (i > -1) list.splice(i, 1);
        else list.push({ h: box.dataset.handle, v: Number(box.dataset.variant), w: (input && input.value && select && weeksOf(select.options[select.selectedIndex].textContent)) || weeks || 0, q: 1, s: true });
        saveRoutine(list); paint();
      });
      paint();
    }
  }

  /* ---------- My routine (routine page) ---------- */
  function esc(s) { var d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
  function initRoutine(el) {
    if (el.dataset.ready) return;
    el.dataset.ready = '1';
    var L = JSON.parse(el.querySelector('[data-mr-labels]').textContent), body = el.querySelector('[data-mr-body]');
    var cache = {}, money = function (c) { try { return new Intl.NumberFormat(document.documentElement.lang || 'en', { style: 'currency', currency: L.currency }).format(c / 100); } catch (e) { return (c / 100).toFixed(2); } };
    function load(h) {
      if (!cache[h]) cache[h] = fetch(root + 'products/' + encodeURIComponent(h) + '?view=bp-item', { credentials: 'same-origin' }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).catch(function () { return null; });
      return cache[h];
    }
    function render() {
      var list = routine();
      if (!list.length) { body.innerHTML = '<p class="bp-mr__empty">' + esc(L.empty) + '</p>'; return; }
      Promise.all(list.map(function (x) { return load(x.h); })).then(function (prods) {
        var rows = [], gone = false;
        list.forEach(function (x, i) {
          var p = prods[i];
          if (!p) { gone = true; return; }
          var v = p.variants.filter(function (q) { return q.id === x.v; })[0] || p.variants[0];
          v.plans.forEach(function (pl) { pl.weeks = weeksOf(pl.name); });
          var plan = x.s && v.plans.length ? (v.plans.filter(function (pl) { return pl.weeks === x.w; })[0] || bestPlan(v.plans, x.w || v.weeks)) : null;
          rows.push({ x: x, i: i, p: p, v: v, plan: plan });
        });
        rows.sort(function (a, b) { return a.p.step - b.p.step || a.i - b.i; });
        var anyPlans = rows.some(function (r) { return r.v.plans.length; }), now = 0, subs = 0, html = '<ul class="bp-mr__list" role="list">';
        rows.forEach(function (r) {
          var v = r.v, q = r.x.q || 1, unit = r.plan ? r.plan.price : v.price;
          if (v.available) now += unit * q;
          if (r.plan) subs++;
          var lasts = v.days ? (v.days < 21 ? L.lasts_days.replace('[n]', v.days) : L.lasts_weeks.replace('[n]', Math.round(v.days / 7))) : '';
          html += '<li class="bp-mr__row' + (v.available ? '' : ' is-out') + '" data-i="' + r.i + '">' +
            '<a class="bp-mr__img" href="' + esc(r.p.url) + '">' + (r.p.image ? '<img src="' + esc(r.p.image) + '" alt="" loading="lazy" width="72" height="72">' : '') + '</a>' +
            '<div class="bp-mr__main"><p class="bp-mr__step">' + esc(L['step_' + r.p.step] || L.step_9) + '</p>' +
            '<a class="bp-mr__title" href="' + esc(r.p.url) + '">' + esc(r.p.title) + '</a>' +
            '<p class="bp-mr__meta">' + esc([v.title !== 'Default Title' && r.p.variants.length > 1 ? v.title : '', v.pack, lasts].filter(Boolean).join(' · ')) + '</p>' +
            (v.available ? '' : '<p class="bp-mr__out">' + esc(L.sold_out) + '</p>') +
            '<div class="bp-mr__controls">' +
            (v.plans.length
              ? '<label class="bp-mr__field"><span>' + esc(L.delivery) + '</span><select data-mr-plan>' +
                '<option value="0"' + (r.plan ? '' : ' selected') + '>' + esc(L.once) + '</option>' +
                v.plans.map(function (pl) { return '<option value="' + pl.weeks + '"' + (r.plan && r.plan.id === pl.id ? ' selected' : '') + '>' + esc(pl.name) + (v.weeks && bestPlan(v.plans, v.weeks).id === pl.id ? ' (' + esc(L.recommended) + ')' : '') + '</option>'; }).join('') +
                '</select></label>'
              : '') +
            '<label class="bp-mr__field bp-mr__field--qty"><span>' + esc(L.qty) + '</span><select data-mr-qty>' + [1, 2, 3, 4, 5].map(function (n) { return '<option' + (n === q ? ' selected' : '') + '>' + n + '</option>'; }).join('') + '</select></label>' +
            '<button type="button" class="bp-mr__rm" data-mr-rm aria-label="' + esc(L.remove + ': ' + r.p.title) + '">' + esc(L.remove) + '</button>' +
            '</div></div>' +
            '<p class="bp-mr__price">' + esc(money(unit * q)) + (r.plan && r.plan.price < v.price ? '<s>' + esc(money(v.price * q)) + '</s>' : '') + '</p></li>';
        });
        html += '</ul><div class="bp-mr__gaps" data-mr-gaps></div><div class="bp-mr__foot"><p class="bp-mr__total"><span>' + esc(L.today) + '</span><strong>' + esc(money(now)) + '</strong></p>' +
          '<p class="bp-mr__note">' + esc(subs ? L.note_sub : anyPlans ? L.note_mixed : L.note_once) + '</p>' +
          '<button type="button" class="bp-btn bp-mr__go" data-mr-go>' + esc(subs ? L.go_sub : L.go_once) + '</button>' +
          '<p class="bp-mr__status" role="status" data-mr-status></p>' +
          '<p class="bp-mr__manage">' + esc(L.manage_text) + ' <a href="' + esc(L.account_url) + '">' + esc(L.manage_link) + '</a></p></div>';
        body.innerHTML = html;
        body._rows = rows;
        gaps(rows, list);
        if (gone) saveRoutine(list.filter(function (x, i) { return prods[i]; }));
      });
    }
    /* Routine gaps: a main step (1 Cleanse ... 5 Protect) with no product in the list. For each one, suggest the
       product of that step that best fits the customer's beauty profile, using the same matching rules as the
       rest of the site (BPProfile.evaluate: never a product with an ingredient alert). No profile yet -> the gap
       is named and links to the profile and to the step's products, without a product suggestion. */
    var STEP_COL = { 1: 'routine-cleanse', 2: 'routine-tone', 3: 'routine-treat', 4: 'routine-moisturise', 5: 'routine-protect' }, gapRun = 0;
    function gaps(rows, list) {
      var box = body.querySelector('[data-mr-gaps]'), have = {}, inList = {};
      if (!box) return;
      rows.forEach(function (r) { have[r.p.step] = 1; });
      list.forEach(function (x) { inList[x.h] = 1; });
      var missing = [1, 2, 3, 4, 5].filter(function (st) { return !have[st]; }), run = ++gapRun;
      if (!missing.length || !window.BPProfile) return;
      window.BPProfile.ready().then(function (D) {
        var pf = window.BPProfile.load();
        var filled = !!(pf && (pf.skin_type || pf.sensitivity || (pf.concerns || []).length || (pf.groups || []).length || (pf.avoid || []).length));
        return Promise.all(missing.map(function (st) {
          if (!filled) return { st: st, pick: null };
          var cand = [];
          for (var h in D.p) {
            var r = D.p[h];
            if (r[2] !== st - 1 || inList[h]) continue;
            var e = window.BPProfile.evaluate(h);
            if (!e || e.alerts.length || !e.level) continue;
            cand.push([h, (e.level === 'great' ? 4 : 2) + (r[4] === 0 ? 0.5 : 0) + (pf.budget && r[3] <= pf.budget ? 1 : 0) + e.reasons.length * 0.1, e]);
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
        var html = '<h3 class="bp-mr__gaps-h">' + esc(L.gap_h) + '</h3><ul class="bp-mr__gaplist" role="list">';
        o.res.forEach(function (g) {
          var all = root + 'collections/' + STEP_COL[g.st];
          html += '<li class="bp-mr__gap"><p class="bp-mr__step">' + esc(L['step_' + g.st]) + '</p><p class="bp-mr__gap-t">' + esc(L['gap_' + g.st]) + '</p><p class="bp-mr__gap-why">' + esc(L['gap_why_' + g.st]) + '</p>';
          if (g.pick) {
            var p = g.pick.p, v = g.pick.v, why = g.pick.e.reasons.slice(0, 2).join(' · ');
            html += '<div class="bp-mr__sugg"><a class="bp-mr__img" href="' + esc(p.url) + '">' + (p.image ? '<img src="' + esc(p.image) + '" alt="" loading="lazy" width="56" height="56">' : '') + '</a>' +
              '<div class="bp-mr__main"><p class="bp-mr__match">' + esc(g.pick.e.level === 'great' ? L.gap_great : L.gap_good) + '</p><a class="bp-mr__title" href="' + esc(p.url) + '">' + esc(p.title) + '</a>' +
              '<p class="bp-mr__meta">' + esc([v.price_text, v.pack, why].filter(Boolean).join(' · ')) + '</p>' +
              '<div class="bp-mr__gap-actions"><button type="button" class="bp-sub__add" data-mr-add="' + esc(p.handle) + '" data-v="' + v.id + '" data-w="' + (v.weeks || 0) + '">' + esc(L.gap_add) + '</button>' +
              '<a class="bp-sub__view" href="' + esc(all) + '">' + esc(L.gap_all) + '</a></div></div></div>';
          } else {
            html += '<div class="bp-mr__gap-actions">' + (o.filled ? '' : '<a class="bp-sub__add" href="' + esc(L.profile_url) + '">' + esc(L.gap_profile) + '</a>') +
              '<a class="bp-sub__view" href="' + esc(all) + '">' + esc(L.gap_all) + '</a></div>';
          }
          html += '</li>';
        });
        box.innerHTML = html + '</ul>';
      }).catch(function () {});
    }
    body.addEventListener('change', function (e) {
      var row = e.target.closest('[data-i]'); if (!row) return;
      var list = routine(), x = list[Number(row.dataset.i)]; if (!x) return;
      if (e.target.matches('[data-mr-plan]')) { var w = Number(e.target.value); x.s = w > 0; if (w) x.w = w; }
      if (e.target.matches('[data-mr-qty]')) x.q = Number(e.target.value);
      saveRoutine(list);
    });
    body.addEventListener('click', function (e) {
      var rm = e.target.closest('[data-mr-rm]'), go = e.target.closest('[data-mr-go]');
      if (rm) { var list = routine(); list.splice(Number(rm.closest('[data-i]').dataset.i), 1); saveRoutine(list); }
      var ad = e.target.closest('[data-mr-add]');
      if (ad) { var l2 = routine(); if (!l2.some(function (x) { return x.h === ad.dataset.mrAdd; })) { l2.push({ h: ad.dataset.mrAdd, v: Number(ad.dataset.v), w: Number(ad.dataset.w) || 0, q: 1, s: true }); saveRoutine(l2); } }
      if (go) {
        var items = (body._rows || []).filter(function (r) { return r.v.available; }).map(function (r) {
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

  function boot() {
    [].forEach.call(document.querySelectorAll('[data-bp-sub]'), initProduct);
    [].forEach.call(document.querySelectorAll('[data-bp-my-routine]'), initRoutine);
  }
  window.BPSubscribe = { boot: boot, weeksOf: weeksOf, bestPlan: bestPlan };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  // the product section is re-rendered when the shopper picks another variant
  new MutationObserver(function () { if (document.querySelector('[data-bp-sub]:not([data-ready])')) boot(); }).observe(document.documentElement, { childList: true, subtree: true });
})();
