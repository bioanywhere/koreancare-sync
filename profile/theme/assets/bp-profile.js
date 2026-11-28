/*
  My Beauty Profile: one profile, one taxonomy, used everywhere.
  Data (not personal): /pages/my-beauty-profile?view=bp-match-data (shop metafields bp_profile.*, built by
  profile/build_index.py): the same skin concerns / skin types / brands / product types the storefront filters use,
  sensitivity groups derived from INCI names, and a compact record per product.
  Profile (personal): saved ONLY in this browser (localStorage "bp-beauty-profile"). Never sent to a server or analytics.
  Surfaces: profile page (#bp-profile-app), product page panel, listing + search badges and the
  "All products / Match my profile" bar (drives the existing Shopify filters), routine planner, cart.
  Config: window.BPProfileCfg {v, data, page, login, signedIn}. Styles: assets/bp-profile.css.
*/
(function () {
  'use strict';
  var CFG = window.BPProfileCfg || {};
  var KEY = 'bp-beauty-profile', MODE = 'bp-match-mode';
  var D = null, dataP = null;
  var BUDGETS = [15, 25, 40, 60];
  var SKIN_HINT = { dry: 'Feels tight, can look flaky', oily: 'Shiny, visible pores', combination: 'Oily T-zone, drier cheeks', sensitive: 'Reacts easily, redness', normal: 'Balanced, few concerns' };
  var LEVEL = {
    allergen: { label: 'Potential allergen', cls: 'alert' }, review: { label: 'Review ingredients', cls: 'warn' },
    unverified: { label: 'Ingredients not verified', cls: 'muted' }, great: { label: 'Great match', cls: 'great' }, good: { label: 'Good match', cls: 'good' }
  };

  var RIB = { great: 'Great match', good: 'Good match', review: 'Review', allergen: '⚠ Allergen', unverified: 'Unverified' };

  /* ---------- storage ---------- */
  function blank() { return { v: 1, skin_type: '', sensitivity: '', concerns: [], groups: [], avoid: [], brands: [], types: [], budget: 0, time: '' }; }
  function load() {
    try { var p = JSON.parse(localStorage.getItem(KEY)); if (!p) return null; var b = blank(); for (var k in b) if (p[k] === undefined) p[k] = b[k]; return p; } catch (e) { return null; }
  }
  function save(p) {
    p.updated = new Date().toISOString().slice(0, 10);
    try { localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) {}
    document.dispatchEvent(new CustomEvent('bp:profile', { detail: p }));
  }
  function clear() { try { localStorage.removeItem(KEY); sessionStorage.removeItem(MODE); } catch (e) {} document.dispatchEvent(new CustomEvent('bp:profile', { detail: null })); }
  function filled(p) { return !!(p && (p.skin_type || p.sensitivity || p.concerns.length || p.groups.length || p.avoid.length || p.brands.length || p.types.length || p.budget)); }
  function mode() { try { return sessionStorage.getItem(MODE) === '1'; } catch (e) { return false; } }
  function setMode(on) { try { sessionStorage.setItem(MODE, on ? '1' : '0'); } catch (e) {} }

  /* ---------- data ---------- */
  function prep(j) {
    var t = j.tax, p = {};
    j.p.forEach(function (part) { for (var h in part) p[h] = part[h]; });
    t.ingIdx = {}; t.ing.forEach(function (n, i) { t.ingIdx[n.toLowerCase()] = i; });
    t.groupBy = {}; t.groups.forEach(function (g) { g.set = {}; g.ids.forEach(function (i) { g.set[i] = 1; }); t.groupBy[g.k] = g; });
    t.conBy = {}; t.concerns.forEach(function (c, i) { c.i = i; t.conBy[c.h] = c; });
    t.skinBy = {}; t.skin_types.forEach(function (s, i) { s.i = i; t.skinBy[s.h] = s; });
    D = { tax: t, p: p }; return D;
  }
  function getData() {
    if (dataP) return dataP;
    var url = CFG.data + (CFG.data.indexOf('?') > -1 ? '&' : '?') + 'v=' + CFG.v;
    function net() { return fetch(url, { credentials: 'omit' }); }
    function parse(r) { return r.text().then(function (s) { var a = s.split('/*BPDATA*/'); return JSON.parse(a.length > 2 ? a[1] : s); }); }
    var j = window.caches ? caches.open('bp-profile-1').then(function (c) {
      return c.match(url).then(function (hit) {
        if (hit) return parse(hit);
        return net().then(function (res) {
          if (res.ok) { c.put(url, res.clone()); c.keys().then(function (ks) { ks.forEach(function (k) { if (k.url.indexOf('v=' + CFG.v) < 0) c.delete(k); }); }); }
          return parse(res);
        });
      });
    }).catch(function () { return net().then(parse); }) : net().then(parse);
    dataP = j.then(prep);
    return dataP;
  }

  /* ---------- matching: transparent rules, no AI score ---------- */
  function evaluate(handle, pf) {
    var r = D.p[handle]; if (!r) return null;
    var t = D.tax, o = { alerts: [], reasons: [], notes: [], level: '', status: r[4], type: r[1], cosmetic: t.non_cosmetic.indexOf(r[1]) < 0 };
    if (!o.cosmetic || !pf) return o;
    var ing = r[8], care = pf.avoid.length || pf.groups.length;
    pf.avoid.forEach(function (name) {
      var i = t.ingIdx[name.toLowerCase()];
      if (i !== undefined && ing.indexOf(i) > -1) o.alerts.push({ kind: 'confirmed', ing: [t.ing[i]] });
    });
    pf.groups.forEach(function (k) {
      var g = t.groupBy[k]; if (!g) return;
      var hits = ing.filter(function (i) { return g.set[i]; }).map(function (i) { return t.ing[i]; });
      if (hits.length) o.alerts.push({ kind: g.kind === 'cross' ? 'cross' : 'sens', group: g.label, ing: hits });
      else if (r[4] === 0) o.reasons.push('No ' + g.label.replace(/ \(.*\)$/, '').toLowerCase() + ' in the listed ingredients');
    });
    if (care && r[4] === 2) o.unknown = 'This product has no ingredient list on file, so we could not check it against your allergies and sensitivities.';
    else if (care && r[4] === 1) o.unknown = 'Part of this ingredient list could not be read, so the check may be incomplete.';
    var skin = pf.skin_type, core = 0, extra = 0;
    var wantSkin = []; if (skin && t.skinBy[skin]) wantSkin.push(t.skinBy[skin]);
    if (pf.sensitivity === 'high' && skin !== 'sensitive' && t.skinBy.sensitive) wantSkin.push(t.skinBy.sensitive);
    var sm = wantSkin.filter(function (s) { return r[6].indexOf(s.i) > -1; });
    if (sm.length) { core++; o.reasons.unshift('Suited to ' + sm.map(function (s) { return s.label.toLowerCase(); }).join(' and ') + ' skin'); }
    var cm = pf.concerns.map(function (h) { return t.conBy[h]; }).filter(function (c) { return c && r[5].indexOf(c.i) > -1; });
    if (cm.length) { core++; o.reasons.unshift('Targets ' + cm.map(function (c) { return c.label.toLowerCase(); }).join(', ')); }
    if (r[0] > -1 && pf.brands.indexOf(t.brands[r[0]]) > -1) { extra++; o.reasons.push('From ' + t.brands[r[0]] + ', one of your favourite brands'); }
    if (r[1] > -1 && pf.types.indexOf(t.types[r[1]]) > -1) { extra++; o.reasons.push('A category you like: ' + t.types[r[1]].toLowerCase()); }
    if (pf.budget) { if (r[3] <= pf.budget) { extra++; o.reasons.push('Within your budget (up to $' + pf.budget + ')'); } else o.notes.push('Above your budget of $' + pf.budget); }
    var at = r[9] ? r[9] : [], am = 0, amiss = 0;
    (t.prefs ? t.prefs : []).forEach(function (sec) { sec.groups.forEach(function (g) {
      var want = g.options.filter(function (x) { return pf.types.indexOf(x.v) > -1; }); if (!want.length) return;
      var has = g.options.filter(function (x) { return at.indexOf(x.i) > -1; }); if (!has.length) return;
      var hit = want.filter(function (x) { return at.indexOf(x.i) > -1; });
      if (hit.length) { am++; o.reasons.push(g.label + ': ' + hit.map(function (x) { return x.label.toLowerCase(); }).join(', ')); }
      else if (g.strict) { amiss++; o.notes.push(g.label + ' stated: ' + has.map(function (x) { return x.label.toLowerCase(); }).join(', ')); }
    }); });
    var c = o.alerts.some(function (a) { return a.kind === 'confirmed'; });
    if (c) o.level = 'allergen';
    else if (o.alerts.length) o.level = 'review';
    else if (care && r[4] === 2) o.level = 'unverified';
    else if (cm.length && core + extra >= 2) o.level = 'great';
    else if (am >= 2) o.level = 'great';
    else if (core >= 1) o.level = 'good';
    else if (am >= 1) o.level = 'good';
    if (amiss) { if (o.level === 'great') o.level = ''; if (o.level === 'good') o.level = ''; }
    return o;
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function badge(o) { var l = LEVEL[o.level]; return l ? '<span class="bp-mb bp-mb--' + l.cls + '">' + l.label + '</span>' : ''; }
  function alertText(a) {
    var names = '<strong>' + a.ing.slice(0, 4).map(esc).join(', ') + (a.ing.length > 4 ? ' and ' + (a.ing.length - 4) + ' more' : '') + '</strong>';
    if (a.kind === 'confirmed') return 'Contains ' + names + ', an ingredient you listed to avoid.';
    if (a.kind === 'cross') return 'Contains ' + names + ' (' + esc(a.group) + '). You asked us to flag this group; a reaction is possible but not certain.';
    return 'Contains ' + names + ', part of “' + esc(a.group) + '”, which you marked as a sensitivity.';
  }
  function handleOf(href) { var m = /\/products\/([^\/?#]+)/.exec(href || ''); try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return m ? m[1] : ''; } }

  /* ---------- listings + search: badges and the match bar ---------- */
  function decorateCards(pf) {
    var cards = document.querySelectorAll('.product-grid__item, .resource-card, .bp-ss-prod');
    for (var i = 0; i < cards.length; i++) {
      var el = cards[i], a = el.querySelector('a[href*="/products/"]'); if (!a) continue;
      var h = handleOf(a.getAttribute('href')), old = el.querySelector('.bp-rib, :scope > .bp-mb-row');
      var o = pf ? evaluate(h, pf) : null, html = o ? badge(o) : '', key = h + (o ? o.level : '');
      if (old && old.getAttribute('data-k') === key) continue;
      if (old) old.remove();
      if (!html) continue;
      var why = o.alerts.length ? o.alerts.map(function (x) { return (x.group || 'Listed ingredient') + ': ' + x.ing.join(', '); }).join(' · ') : o.reasons.join(' · ');
      var media = el.querySelector('.card-gallery, .resource-card__media, .bp-ss-prod__img');
      if (media) {
        /* Status pill inside the image box (top-left): the box clips it, so it never spills onto other cards. */
        var L = LEVEL[o.level], rib = document.createElement('span');
        rib.className = 'bp-rib bp-rib--' + L.cls; rib.setAttribute('data-k', key); rib.innerHTML = '<i aria-hidden="true"></i><span>' + esc(L.label) + '</span>';
        rib.setAttribute('aria-label', L.label + (why ? '. ' + why : '')); rib.title = L.label + (why ? ': ' + why : '');
        if (getComputedStyle(media).position === 'static') media.style.position = 'relative';
        media.appendChild(rib);
      } else {
        var row = document.createElement('p'); row.className = 'bp-mb-row'; row.setAttribute('data-k', key);
        row.innerHTML = html; row.title = why; el.appendChild(row);
      }
    }
  }
  function urlFilters() {
    var q = new URLSearchParams(location.search), f = D.tax.filters;
    return { concerns: q.getAll(f.concerns), price: q.get(f.price_max) || '' };
  }
  function profileFilters(pf) {
    var f = D.tax.filters, ids = [];
    pf.concerns.forEach(function (h) { var c = D.tax.conBy[h]; if (c && document.querySelector('input[name="' + f.concerns + '"][value="' + c.id + '"]')) ids.push(c.id); });
    return { concerns: ids, price: pf.budget && document.querySelector('input[name="' + f.price_max + '"]') ? String(pf.budget) : '' };
  }
  function go(pf, on) {
    var q = new URLSearchParams(location.search), f = D.tax.filters;
    q.delete(f.concerns); q.delete(f.price_max); q.delete('page');
    if (on) { var w = profileFilters(pf); w.concerns.forEach(function (id) { q.append(f.concerns, id); }); if (w.price) q.set(f.price_max, w.price); }
    setMode(on); location.search = q.toString();
  }
  function matchBar(pf) {
    var facets = document.querySelector('.facets-block-wrapper'); if (!facets) return;
    var f = D.tax.filters, relevant = !!document.querySelector('input[name="' + f.concerns + '"]');
    var bar = document.querySelector('.bp-matchbar');
    if (!relevant) { if (bar) bar.remove(); return; }
    if (!bar) { bar = document.createElement('div'); bar.className = 'bp-matchbar'; var host = facets.closest('.collection-wrapper') || facets; host.parentNode.insertBefore(bar, host); }
    var html;
    if (!filled(pf)) {
      html = '<span class="bp-matchbar__txt">See products that fit your skin, and get ingredient alerts.</span><a class="bp-matchbar__link" href="' + CFG.page + '">Create my beauty profile</a>';
    } else {
      var on = mode(), cur = urlFilters(), want = profileFilters(pf);
      var same = cur.concerns.slice().sort().join() === want.concerns.slice().sort().join() && (cur.price || '') === (want.price || '');
      var names = want.concerns.map(function (id) { return D.tax.concerns.filter(function (c) { return c.id === id; })[0].label; });
      if (want.price) names.push('up to $' + want.price);
      html = '<div class="bp-matchbar__seg" role="group" aria-label="Personalisation">' +
        '<button type="button" data-bp-match="0" aria-pressed="' + (!on) + '">All products</button>' +
        '<button type="button" data-bp-match="1" aria-pressed="' + on + '">Match my profile</button></div>';
      if (on && same) html += '<span class="bp-matchbar__txt">' + (names.length ? 'Filtered for: ' + esc(names.join(', ')) + '. Change any filter below to customise; your saved profile stays the same.' : 'Your profile has no skin concern or budget that applies to this page, so nothing is filtered. Labels and ingredient alerts still follow your profile.') + '</span>';
      else if (on) html += '<span class="bp-matchbar__txt">Filters customised for this visit.</span><button type="button" class="bp-matchbar__link" data-bp-match="save">Save to my profile</button><button type="button" class="bp-matchbar__link" data-bp-match="1">Reset to my profile</button>';
      else html += '<span class="bp-matchbar__txt">Labels and ingredient alerts follow your profile.</span>';
      html += '<a class="bp-matchbar__link" href="' + CFG.page + '">Edit profile</a>';
    }
    if (bar.getAttribute('data-h') !== html) { bar.innerHTML = html; bar.setAttribute('data-h', html); }
    bar.onclick = function (e) {
      var b = e.target.closest('[data-bp-match]'); if (!b) return;
      var v = b.getAttribute('data-bp-match');
      if (v === 'save') {
        var cur = urlFilters();
        pf.concerns = D.tax.concerns.filter(function (c) { return cur.concerns.indexOf(c.id) > -1; }).map(function (c) { return c.h; });
        if (cur.price) pf.budget = parseFloat(cur.price) || pf.budget;
        save(pf); refresh();
      } else go(pf, v === '1');
    };
  }

  /* ---------- product page ---------- */
  function alternatives(handle, pf, o) {
    var r = D.p[handle], out = [];
    for (var h in D.p) {
      var x = D.p[h]; if (h === handle || x[1] !== r[1] || x[4] !== 0) continue;
      var e = evaluate(h, pf); if (e.alerts.length) continue;
      out.push([h, (e.level === 'great' ? 4 : e.level === 'good' ? 2 : 0) + (x[0] === r[0] ? 1 : 0) - Math.abs(x[3] - r[3]) / 100]);
    }
    return out.sort(function (a, b) { return b[1] - a[1]; }).slice(0, 3).map(function (a) { return a[0]; });
  }
  function productPanel(pf) {
    var h = handleOf(location.pathname); if (!h || !D.p[h]) return;
    var anchor = document.querySelector('.buy-buttons-block'); if (!anchor) return;
    var o = evaluate(h, pf); if (!o || !o.cosmetic) return;
    var box = document.querySelector('.bp-pp');
    if (!box) { box = document.createElement('section'); box.className = 'bp-pp'; box.setAttribute('aria-label', 'My beauty profile'); anchor.parentNode.insertBefore(box, anchor); }
    if (!filled(pf)) {
      box.innerHTML = '<p class="bp-pp__cta">Will this suit your skin? <a href="' + CFG.page + '">Create my beauty profile</a> to see matches and ingredient alerts.</p>'; return;
    }
    var html = '';
    if (o.alerts.length) {
      html += '<div class="bp-pp__alert" role="alert"><p class="bp-pp__alert-title"><span aria-hidden="true">⚠️</span> Ingredient alert ' + badge(o) + '</p><ul>' + o.alerts.map(function (a) { return '<li>' + alertText(a) + '</li>'; }).join('') + '</ul><p>Review the full ingredient list carefully before using this product.</p><div class="bp-pp__alts" hidden></div></div>';
    }
    if (o.unknown) html += '<p class="bp-pp__unknown">' + badge({ level: 'unverified' }) + ' ' + o.unknown + '</p>';
    if (!o.alerts.length && (o.level === 'great' || o.level === 'good')) html += '<p class="bp-pp__title">' + badge(o) + ' <span>for your beauty profile</span></p>';
    if (o.reasons.length || o.notes.length) html += '<ul class="bp-pp__why">' + o.reasons.map(function (x) { return '<li class="is-yes">' + esc(x) + '</li>'; }).join('') + o.notes.map(function (x) { return '<li class="is-no">' + esc(x) + '</li>'; }).join('') + '</ul>';
    if (!html) html = '<p class="bp-pp__unknown">No specific match with your profile. That does not mean it is unsuitable: we only compare what the product data covers.</p>';
    html += '<p class="bp-pp__foot">Based on your saved profile and this product’s listed ingredients. No alert does not mean a product is safe for you; this is information, not medical advice. <a href="' + CFG.page + '">Edit profile</a></p>';
    box.innerHTML = html;
    if (o.alerts.length) {
      var alts = alternatives(h, pf, o), slot = box.querySelector('.bp-pp__alts');
      if (alts.length) Promise.all(alts.map(function (a) { return fetch('/products/' + encodeURIComponent(a) + '.js').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); })).then(function (ps) {
        ps = ps.filter(Boolean); if (!ps.length) return;
        slot.innerHTML = '<p class="bp-pp__alts-title">Similar products with no flagged ingredients in their full list</p><ul>' + ps.map(function (p) {
          return '<li><a href="' + p.url + '">' + (p.featured_image ? '<img src="' + p.featured_image + (p.featured_image.indexOf('?') > -1 ? '&' : '?') + 'width=120" alt="" width="56" height="56" loading="lazy">' : '') + '<span>' + esc(p.title) + '</span></a></li>';
        }).join('') + '</ul>'; slot.hidden = false;
      });
    }
  }

  /* ---------- cart ---------- */
  function cartNotes(pf) {
    var rows = document.querySelectorAll('.cart-items__table-row');
    for (var i = 0; i < rows.length; i++) {
      var a = rows[i].querySelector('a[href*="/products/"]'), old = rows[i].querySelector('.bp-cart-alert'); if (!a) continue;
      var o = filled(pf) ? evaluate(handleOf(a.getAttribute('href')), pf) : null;
      var txt = o && o.alerts.length ? o.alerts.map(function (x) { return x.ing.slice(0, 3).join(', '); }).join(', ') : '';
      if (old && old.getAttribute('data-k') === txt) continue; if (old) old.remove(); if (!txt) continue;
      var cell = rows[i].querySelector('.cart-items__details') || a.parentNode;
      var p = document.createElement('p'); p.className = 'bp-cart-alert'; p.setAttribute('data-k', txt);
      p.innerHTML = '<span aria-hidden="true">⚠️</span> ' + badge(o) + ' Contains ' + esc(txt) + ' (from your beauty profile).'; cell.appendChild(p);
    }
  }

  /* ---------- routine planner: one "Match my profile" switch for the whole planner (Skin, Makeup, Hair & body) ----------
     Same component and remembered state as the product listings' switch (bp-matchbar, sessionStorage MODE). */
  var RP_LINKS = {
    'makeup-base': ['finish', 'shade'], 'makeup-all': ['finish', 'shade'], 'makeup-prep': ['finish'], 'makeup-conceal-set': ['finish'],
    'makeup-cheeks': ['finish'], 'makeup-eyes-brows': ['finish'], 'makeup-lips': ['finish'],
    'hair-body-hair': ['hair'], 'hair-body-body-hands': ['body'], 'hair-body': ['hair', 'body']
  };
  var RP_FILTER = { finish: 'makeup_finish', shade: 'base_shade', hair: 'care_focus', body: 'care_focus' };
  function rpPicks(pf, g) { return pf.types.filter(function (v) { return v.indexOf('attr:' + g + ':') === 0; }).map(function (v) { return v.slice(g.length + 6); }); }
  function rpSkin(pf) {
    var need = '', label = '', t = D.tax;
    pf.concerns.some(function (h) { for (var k in t.need) if (t.need[k] === h) { need = k; label = t.conBy[h].label; return true; } });
    if (!need && (pf.skin_type === 'sensitive' || pf.sensitivity === 'high')) { need = 'sens'; label = 'Sensitive skin'; }
    if (!need && pf.skin_type === 'dry') { need = 'dry'; label = 'Dry skin'; }
    if (!need && pf.skin_type === 'oily') { need = 'oily'; label = 'Oily skin'; }
    return { need: need, label: label, time: pf.time === 'am' || pf.time === 'pm' ? pf.time : '' };
  }
  function rpLinks(root, pf, on) {
    var links = root.querySelectorAll('[data-bp-rp-link]');
    for (var i = 0; i < links.length; i++) {
      var a = links[i], base = a.getAttribute('data-url') || '', h = a.getAttribute('data-h') || base.split('/').pop(), groups = RP_LINKS[h];
      if (!groups) continue;
      var href = base;
      if (on) {
        var q = [];
        groups.forEach(function (g) { rpPicks(pf, g).forEach(function (v) { q.push('filter.p.m.beauty.' + RP_FILTER[g] + '=' + encodeURIComponent(v)); }); });
        if (q.length) href = base + '?' + q.join('&');
      }
      if (a.getAttribute('href') !== href) a.setAttribute('href', href);
    }
    rpPicked(root, pf, on);
  }
  /* Format preferences (Cushion, Foundation, Tint, Gloss, SPF base ...) mark the matching pill as "Your pick" and
     put it first in its card; switching Match my profile off puts every pill back in its place. */
  var RP_PICK = { 'base:Cushion': 'bp-kind-cushion', 'base:Foundation': 'bp-kind-foundation', 'base:BB & CC cream': 'bp-kind-foundation',
    'base:Powder & pact': 'bp-kind-powder', 'lip:Tint': 'bp-kind-lip-tint', 'lip:Gloss': 'bp-kind-lip-gloss',
    'lip:Lipstick & stick': 'bp-kind-lipstick', 'spf:Base makeup with SPF': 'bp-type-spf-makeup' };
  function rpPickTags(pf) {
    var out = {};
    pf.types.forEach(function (v) { var t = RP_PICK[v.replace(/^attr:/, '')]; if (t) out[t] = 1; });
    return out;
  }
  function rpPicked(root, pf, on) {
    var picks = on ? rpPickTags(pf) : {}, lbl = root.getAttribute('data-pick-label') || 'Your pick';
    var boxes = root.querySelectorAll('.bp-rp__kinds');
    for (var i = 0; i < boxes.length; i++) {
      var box = boxes[i], pills = [].slice.call(box.querySelectorAll('[data-bp-rp-link]'));
      pills.forEach(function (a, n) { if (!a.hasAttribute('data-o')) a.setAttribute('data-o', n); });
      pills.forEach(function (a) {
        var is = !!picks[a.getAttribute('data-tag')], has = a.classList.contains('bp-rp__link--pick');
        if (is === has) return;
        a.classList.toggle('bp-rp__link--pick', is);
        var m = a.querySelector('.bp-rp__pick');
        if (is && !m) { m = document.createElement('span'); m.className = 'bp-rp__pick'; m.textContent = lbl; a.insertBefore(m, a.firstChild); }
        if (!is && m) m.remove();
      });
      pills.sort(function (x, y) {
        var px = x.classList.contains('bp-rp__link--pick') ? 0 : 1, py = y.classList.contains('bp-rp__link--pick') ? 0 : 1;
        return px - py || x.getAttribute('data-o') - y.getAttribute('data-o');
      });
      var same = pills.every(function (a, n) { return box.children[n] === a; });
      if (!same) pills.forEach(function (a) { box.appendChild(a); });
    }
  }
  function rpSummary(pf) {
    var sk = rpSkin(pf), parts = [], mk = rpPicks(pf, 'shade').concat(rpPicks(pf, 'finish'), rpPicks(pf, 'base'), rpPicks(pf, 'lip'), rpPicks(pf, 'spf').map(function () { return 'SPF base'; })), hb = rpPicks(pf, 'hair').concat(rpPicks(pf, 'body'));
    var skin = [sk.label, sk.time === 'am' ? 'morning' : sk.time === 'pm' ? 'evening' : ''].filter(Boolean);
    if (skin.length) parts.push('Skin: ' + skin.join(', '));
    if (mk.length) parts.push('Makeup: ' + mk.join(', '));
    if (hb.length) parts.push('Hair & body: ' + hb.join(', '));
    return parts;
  }
  function planner(pf) {
    var roots = document.querySelectorAll('[data-bp-rp]');
    for (var i = 0; i < roots.length; i++) (function (root) {
      var areas = root.querySelector('.bp-rp__areas'); if (!areas) return;
      var old = root.querySelector('.bp-rp__profile'); if (old) old.remove();
      var bar = root.querySelector('.bp-rp__match');
      if (!bar) { bar = document.createElement('div'); bar.className = 'bp-matchbar bp-rp__match'; areas.parentNode.insertBefore(bar, areas); }
      var html;
      if (!filled(pf)) {
        html = '<span class="bp-matchbar__txt">Personalise every routine (skin, makeup, hair and body) from your beauty profile.</span><a class="bp-matchbar__link" href="' + CFG.page + '">Create my beauty profile</a>';
      } else {
        var on = mode(), parts = rpSummary(pf);
        html = '<div class="bp-matchbar__seg" role="group" aria-label="Personalisation">' +
          '<button type="button" data-bp-rpm="0" aria-pressed="' + (!on) + '">All routines</button>' +
          '<button type="button" data-bp-rpm="1" aria-pressed="' + on + '">Match my profile</button></div>' +
          '<span class="bp-matchbar__txt">' + (on ? (parts.length ? 'Using ' + esc(parts.join(' · ')) + '. Tap any choice below to change it for this visit; your saved profile stays the same.' : 'Your profile has nothing the routines can use yet. Add skin goals, makeup or hair and body preferences.') : 'Turn on to set every routine (skin, makeup, hair and body) from your beauty profile.') + '</span>' +
          '<a class="bp-matchbar__link" href="' + CFG.page + '">Edit profile</a>';
      }
      if (bar.getAttribute('data-h') !== html) { bar.innerHTML = html; bar.setAttribute('data-h', html); }
      if (!filled(pf)) return;
      var on2 = mode(), applied = root.getAttribute('data-bp-applied') === '1';
      if (on2 && !applied) {
        var sk = rpSkin(pf);
        if (sk.need) { var nb = root.querySelector('[data-bp-rp-need="' + sk.need + '"]'); if (nb && nb.getAttribute('aria-pressed') !== 'true') nb.click(); }
        if (sk.time) { var tb = root.querySelector('[data-bp-rp-time="' + sk.time + '"]'); if (tb && tb.getAttribute('aria-pressed') !== 'true') tb.click(); }
        root.setAttribute('data-bp-applied', '1');
      } else if (!on2 && applied) {
        var all = root.querySelector('[data-bp-rp-need="all"]'); if (all && all.getAttribute('aria-pressed') !== 'true') all.click();
        root.removeAttribute('data-bp-applied');
      }
      rpLinks(root, pf, on2);
      if (!root._bpRpm) {
        root._bpRpm = true;
        bar.addEventListener('click', function (e) {
          var b = e.target.closest('[data-bp-rpm]'); if (!b) return;
          setMode(b.getAttribute('data-bp-rpm') === '1'); planner(load());
        });
        /* The planner rewrites link URLs when a chip changes; put the profile filters back afterwards. */
        root.addEventListener('click', function (e) { if (e.target.closest('[data-bp-rp-area],[data-bp-rp-time],[data-bp-rp-need]')) setTimeout(function () { rpLinks(root, load() || blank(), mode()); }, 0); });
      }
    })(roots[i]);
  }

  /* ---------- profile page ---------- */
  function chips(name, items, sel, multi) {
    return '<div class="bp-pf__chips" role="group">' + items.map(function (it) {
      var on = multi ? sel.indexOf(it.v) > -1 : sel === it.v;
      return '<button type="button" class="bp-rp__chip' + (it.card ? ' bp-pf__card' : '') + '" data-f="' + name + '" data-v="' + esc(it.v) + '" aria-pressed="' + on + '"' + (it.note ? ' title="' + esc(it.note) + '"' : '') + '>' + esc(it.label) + (it.sub ? '<small>' + esc(it.sub) + '</small>' : '') + '</button>';
    }).join('') + '</div>';
  }
  function picker(name, placeholder, sel) {
    return '<div class="bp-pf__picker" data-picker="' + name + '"><input type="search" placeholder="' + placeholder + '" aria-label="' + placeholder + '" autocomplete="off"><ul class="bp-pf__sug" hidden></ul><div class="bp-pf__picked">' +
      sel.map(function (v) { return '<button type="button" class="bp-pf__tag" data-rm="' + name + '" data-v="' + esc(v) + '" aria-label="Remove ' + esc(v) + '">' + esc(v) + ' <span aria-hidden="true">×</span></button>'; }).join('') + '</div></div>';
  }
  function profilePage() {
    var app = document.getElementById('bp-profile-app'); if (!app) return;
    var t = D.tax, pf = load() || blank(), focusKeep = null;
    function done() { return [pf.skin_type, pf.concerns.length, pf.groups.length || pf.avoid.length || pf.sensitivity, pf.brands.length || pf.types.length, pf.budget, pf.time].filter(Boolean).length; }
    function prefsHtml() { return (t.prefs ? t.prefs : []).map(function (sec) { return '<section class="bp-pf__sec"><h2>' + esc(sec.title) + '</h2><p class="bp-pf__hint">' + esc(sec.hint) + '</p>' + sec.groups.map(function (g) { return '<h3>' + esc(g.label) + '</h3>' + chips('types', g.options.map(function (x) { return { v: x.v, label: x.label }; }), pf.types, 1); }).join('') + '</section>'; }).join(''); }
    function timeList() { return pf.time === 'both' ? ['am', 'pm'] : (pf.time ? pf.time.split(',') : []); }
    function render() {
      var n = done();
      app.innerHTML =
        '<div class="bp-pf__progress"><div class="bp-pf__bar"><span style="width:' + Math.round(n / 6 * 100) + '%"></span></div><p>' + n + ' of 6 parts filled in. Everything is optional, and you can change it any time.</p><p class="bp-pf__saved" role="status" aria-live="polite"></p></div>' +
        '<section class="bp-pf__sec"><h2>Your skin</h2><h3>Skin type</h3>' + chips('skin_type', t.skin_types.map(function (s) { return { v: s.h, label: s.label, sub: SKIN_HINT[s.h] || '', card: 1 }; }), pf.skin_type) +
        '<h3>How easily does your skin react?</h3>' + chips('sensitivity', [{ v: 'low', label: 'Rarely' }, { v: 'medium', label: 'Sometimes' }, { v: 'high', label: 'Often' }], pf.sensitivity) + '</section>' +
        '<section class="bp-pf__sec"><h2>Skin goals</h2><p class="bp-pf__hint">The same skin concerns you can filter by across the shop. Pick as many as you like.</p>' + chips('concerns', t.concerns.map(function (c) { return { v: c.h, label: c.goal, note: 'Skin concern: ' + c.label }; }), pf.concerns, 1) + '</section>' +
        prefsHtml() + '<section class="bp-pf__sec"><h2>Allergies &amp; sensitivities</h2><p class="bp-pf__hint">Optional. We compare these with each product’s listed ingredients and warn you when something matches. We can only check products whose ingredient list we have, and no alert never means a product is safe for you.</p><h3>Ingredient groups to flag</h3>' +
        chips('groups', t.groups.map(function (g) { return { v: g.k, label: g.label, note: g.note }; }), pf.groups, 1) +
        '<h3>Specific ingredients to avoid</h3>' + picker('avoid', 'Search an ingredient, e.g. limonene', pf.avoid) + '</section>' +
        '<section class="bp-pf__sec"><h2>Shopping preferences</h2><h3>Favourite brands</h3>' + picker('brands', 'Search a brand', pf.brands) +
        '<h3>Favourite categories</h3>' + chips('types', t.types.filter(function (x, i) { return t.non_cosmetic.indexOf(i) < 0; }).map(function (x) { return { v: x, label: x }; }), pf.types, 1) +
        '<h3>Budget per product</h3>' + chips('budget', [{ v: '0', label: 'Any' }].concat(BUDGETS.map(function (b) { return { v: String(b), label: 'Up to $' + b }; })), String(pf.budget || 0)) +
        '<h3>When do you do your routine?</h3>' + chips('time', [{ v: 'am', label: 'Morning' }, { v: 'pm', label: 'Evening' }], timeList(), 1) + '</section>' +
        '<section class="bp-pf__sec bp-pf__sec--privacy"><h2>Your data, your control</h2><p>' + (CFG.signedIn ? 'Your beauty profile is saved to your Korean Care account, including any allergies and sensitivities you entered, so it is there on every device where you sign in. This browser keeps a copy so pages load fast; it is removed when you sign out. ' : 'Your beauty profile is saved in this browser on this device. Sign in and it is saved to your account instead, so it is there on every device. You do not need an account to use it. ') + 'It is never shared with analytics or advertisers. Matches and alerts are worked out on your device from product data. They are information only and do not replace advice from a doctor or dermatologist.</p>' +
        '<div class="bp-pf__actions">' + (CFG.signedIn ? '' : '<button type="button" class="bp-pf__btn" data-act="export">Copy profile code</button><button type="button" class="bp-pf__btn" data-act="import">Paste profile code</button>') + '<button type="button" class="bp-pf__btn bp-pf__btn--danger" data-act="delete">Delete my profile</button></div>' + (CFG.signedIn ? '' : '<p class="bp-pf__hint">Sign in to save your profile to your account. Without an account, copy the code here and paste it on your other device.</p>') + '</section>' +
        '<div class="bp-pf__next"><a class="bp-pf__cta" href="/pages/routine">Build my routine</a><a class="bp-pf__cta bp-pf__cta--ghost" href="/collections/all">Shop with my profile</a></div>';
      if (focusKeep) { var el = app.querySelector(focusKeep); if (el) el.focus(); focusKeep = null; }
    }
    function commit(msg) { save(pf); render(); var s = app.querySelector('.bp-pf__saved'); if (s) s.textContent = msg || (CFG.signedIn ? 'Saving to your account…' : 'Saved on this device'); }
    app.addEventListener('click', function (e) {
      var b = e.target.closest('[data-f]'), rm = e.target.closest('[data-rm]'), sg = e.target.closest('[data-add]'), act = e.target.closest('[data-act]');
      if (b) {
        var f = b.getAttribute('data-f'), v = b.getAttribute('data-v');
        if (Array.isArray(pf[f])) { var i = pf[f].indexOf(v); i > -1 ? pf[f].splice(i, 1) : pf[f].push(v); }
        else if (f === 'budget') pf.budget = parseFloat(v) || 0;
        else if (f === 'time') { var tl = timeList(), ti = tl.indexOf(v); if (ti > -1) tl.splice(ti, 1); else tl.push(v); pf.time = tl.sort().join(','); }
        else pf[f] = pf[f] === v ? '' : v;
        focusKeep = '[data-f="' + f + '"][data-v="' + v.replace(/"/g, '\\"') + '"]'; commit();
      } else if (rm) { var a = pf[rm.getAttribute('data-rm')], j = a.indexOf(rm.getAttribute('data-v')); if (j > -1) a.splice(j, 1); commit(); }
      else if (sg) { var arr = pf[sg.getAttribute('data-add')], val = sg.getAttribute('data-v'); if (arr.indexOf(val) < 0) arr.push(val); focusKeep = '[data-picker="' + sg.getAttribute('data-add') + '"] input'; commit(); }
      else if (act) {
        var k = act.getAttribute('data-act');
        if (k === 'delete') { if (confirm(CFG.signedIn ? 'Delete your beauty profile from your account and this device?' : 'Delete your beauty profile from this device?')) { clear(); pf = blank(); render(); app.querySelector('.bp-pf__saved').textContent = 'Profile deleted'; } }
        else if (k === 'export') { var code = btoa(unescape(encodeURIComponent(JSON.stringify(pf)))); (navigator.clipboard ? navigator.clipboard.writeText(code) : Promise.reject()).then(function () { app.querySelector('.bp-pf__saved').textContent = 'Profile code copied'; }, function () { prompt('Copy this code:', code); }); }
        else if (k === 'import') { var inp = prompt('Paste your profile code:'); if (inp) try { var np = JSON.parse(decodeURIComponent(escape(atob(inp.trim())))), bl = blank(); for (var key in bl) pf[key] = Array.isArray(bl[key]) ? (Array.isArray(np[key]) ? np[key].map(String).slice(0, 200) : []) : (typeof np[key] === typeof bl[key] ? np[key] : bl[key]); commit('Profile imported'); } catch (err) { alert('That code could not be read.'); } }
      }
    });
    app.addEventListener('input', function (e) {
      var box = e.target.closest('[data-picker]'); if (!box) return;
      var name = box.getAttribute('data-picker'), q = e.target.value.trim().toLowerCase(), list = box.querySelector('.bp-pf__sug');
      if (q.length < 2) { list.hidden = true; return; }
      var src = name === 'brands' ? t.brands : t.ing, starts = [], inc = [];
      for (var i = 0; i < src.length && starts.length < 8; i++) { var p = src[i].toLowerCase().indexOf(q); if (p === 0) starts.push(src[i]); else if (p > 0 && inc.length < 8) inc.push(src[i]); }
      var res = starts.concat(inc).slice(0, 8).filter(function (x) { return pf[name].indexOf(x) < 0; });
      list.innerHTML = res.length ? res.map(function (x) { return '<li><button type="button" data-add="' + name + '" data-v="' + esc(x) + '">' + esc(x) + '</button></li>'; }).join('') : '<li class="bp-pf__none">' + (name === 'brands' ? 'No brand found' : 'Not found in our ingredient lists') + '</li>';
      list.hidden = false;
    });
    render();
  }

  /* ---------- visitors without a profile: invitations only, no data download ---------- */
  function light() {
    var cta = '<a class="bp-matchbar__link" href="' + CFG.page + '">Create my beauty profile</a>';
    var facets = document.querySelector('.facets-block-wrapper');
    if (facets && document.querySelector('input[name="filter.p.m.beauty.concerns"]') && !document.querySelector('.bp-matchbar')) {
      var bar = document.createElement('div'); bar.className = 'bp-matchbar';
      bar.innerHTML = '<span class="bp-matchbar__txt">See products that fit your skin, and get ingredient alerts.</span>' + cta;
      var host = facets.closest('.collection-wrapper') || facets; host.parentNode.insertBefore(bar, host);
    }
    var buy = document.querySelector('.buy-buttons-block');
    if (CFG.cosmetic && buy && !document.querySelector('.bp-pp')) {
      var box = document.createElement('section'); box.className = 'bp-pp';
      box.innerHTML = '<p class="bp-pp__cta">Will this suit your skin? ' + cta + ' to see matches and ingredient alerts.</p>'; buy.parentNode.insertBefore(box, buy);
    }
    var areas = document.querySelectorAll('[data-bp-rp] .bp-rp__areas');
    for (var i = 0; i < areas.length; i++) if (!areas[i].parentNode.querySelector('.bp-rp__match')) {
      var bar = document.createElement('div'); bar.className = 'bp-matchbar bp-rp__match';
      bar.innerHTML = '<span class="bp-matchbar__txt">Personalise every routine (skin, makeup, hair and body) from your beauty profile.</span>' + cta; areas[i].parentNode.insertBefore(bar, areas[i]);
    }
  }

  /* ---------- wire up ---------- */
  var timer = null;
  function refresh() {
    var pf = load();
    decorateCards(filled(pf) ? pf : null); matchBar(pf); productPanel(pf); cartNotes(pf); planner(pf);
  }
  function start() {
    var pf = load(), need = filled(pf) || document.getElementById('bp-profile-app');
    if (!need) { light(); new MutationObserver(function () { clearTimeout(timer); timer = setTimeout(light, 300); }).observe(document.querySelector('main') || document.body, { childList: true, subtree: true }); return; }
    getData().then(function () {
      profilePage(); refresh();
      document.addEventListener('bp:profile', refresh);
      var main = document.querySelector('main') || document.body;
      new MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) { var tg = ms[i].target; if (tg.closest && tg.closest('.bp-pp, .bp-matchbar, .bp-mb-row, .bp-rib, #bp-profile-app, .bp-rp__profile, .bp-cart-alert')) continue; clearTimeout(timer); timer = setTimeout(refresh, 250); return; }
      }).observe(main, { childList: true, subtree: true });
    }).catch(function () {});
  }
  window.BPProfile = { load: load, evaluate: function (h) { return D ? evaluate(h, load()) : null; }, ready: getData };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
