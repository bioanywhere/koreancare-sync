/* Homepage routine wizards (snippets/bp-wizard.liquid, styles assets/bp-wizard.css).
   Three separate wizards: Skin, Makeup, Hair & body. The section opens on three tiles; a tile turns the section
   into that wizard: step counter with arrows, a row of step cards (a slider when they don't fit; dotted while a
   step is empty), and the open step's products below (type chips, pick one or more, Top pick, Next step).
   Products come from the step collections' products.json (kind = collection, or parent collection + tag).
   Picks, the skin need and morning/evening are kept in this browser only (localStorage "bp-wizard-1"). */
(function () {
  var root = document.querySelector('[data-bp-wz]'); if (!root) return;
  var app = root.querySelector('[data-bp-wz-app]');
  var C = {}; try { C = JSON.parse(root.querySelector('[data-bp-wz-cfg]').textContent); } catch (e) {}
  var es = C.lang === 'es', base = (C.root || '/').replace(/\/?$/, '/');
  function t(en, sp) { return es ? sp : en; }
  var L = {
    tiles_h: t('What would you like to build?', '¿Qué quieres crear?'),
    steps: t('steps', 'pasos'), start: t('Start', 'Empezar'), cont: t('Continue', 'Continuar'), ready: t('Ready', 'Lista'),
    all_r: t('All routines', 'Todas las rutinas'), step: t('Step', 'Paso'), of: t('of', 'de'),
    prev: t('Previous step', 'Paso anterior'), next_s: t('Next step', 'Siguiente paso'), more: t('More steps', 'Más pasos'), back_s: t('Earlier steps', 'Pasos anteriores'),
    choose: t('Choose products', 'Elegir productos'), choosing: t('Choosing…', 'Eligiendo…'),
    product: t('product', 'producto'), products: t('products', 'productos'), all: t('All', 'Todo'),
    top: t('Top pick', 'Recomendado'), loading: t('Loading products…', 'Cargando productos…'),
    none: t('No products for this skin need here yet.', 'Aún no hay productos para esta necesidad aquí.'), show_all: t('Show all', 'Ver todo'), show_more: t('Show more products', 'Ver más productos'),
    pick1: t('Pick one or more products', 'Elige uno o más productos'), sel_more: t('selected · tap more to add, tap again to remove', 'seleccionados · toca más para añadir, toca de nuevo para quitar'),
    done_b: t('Done', 'Listo'), add: t('Add {n} to cart', 'Añadir {n} al carrito'), adding: t('Adding…', 'Añadiendo…'), added: t('Added to cart', 'Añadido al carrito'),
    view_cart: t('View cart', 'Ver carrito'), err: t('Could not add to cart. Please try again.', 'No se pudo añadir al carrito. Inténtalo de nuevo.'),
    complete: t('Your {a} routine is complete', 'Tu rutina de {a} está completa'), every: t('every step covered', 'todos los pasos cubiertos'),
    add_all: t('Add all to cart', 'Añadir todo al carrito'), edit: t('Start over', 'Empezar de nuevo'),
    showing: t('Showing products for {n} in every step; the Top pick follows your choice.', 'Mostramos productos para {n} en cada paso; el Recomendado sigue tu elección.')
  };
  var ICON = {
    skin: '<path d="M12 3c3 4 6 7.2 6 11a6 6 0 01-12 0c0-3.8 3-7 6-11z"/>',
    makeup: '<path d="M9 21h6V11H9zM10 11V7l4-3v7"/>',
    hair: '<path d="M6 21c0-6 3-8 3-12S8 4 8 3M12 21c0-6 3-8 3-12s-1-5-1-6M18 21c0-5 2-7 2-10"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>', arr: '<path d="M5 12h14M13 6l6 6-6 6"/>', back: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    l: '<path d="M15 6l-6 6 6 6"/>', r: '<path d="M9 6l6 6-6 6"/>', star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z" fill="currentColor" stroke="none"/>'
  };
  function ic(k, w) { return '<svg viewBox="0 0 24 24" width="' + (w || 16) + '" height="' + (w || 16) + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + ICON[k] + '</svg>'; }
  function K(en, sp, h, when) { return { n: t(en, sp), h: h, when: when }; }
  function ST(k, en, sp, den, dsp, kinds, when) { return { k: k, n: t(en, sp), d: t(den, dsp), kinds: kinds, when: when }; }
  var AREAS = [
    { k: 'skin', n: t('Skin', 'Piel'), title: t('Build your skin routine', 'Crea tu rutina de piel'), sub: t('Cleanse to SPF, matched to your skin.', 'De la limpieza al SPF, según tu piel.'), word: t('skin', 'piel'), steps: [
      ST('cleanse', 'Cleanse', 'Limpieza', 'Start clean: oil or balm first in the evening, then a gentle foam or gel.', 'Empieza limpia: aceite o bálsamo por la noche y luego una espuma o gel suave.', [K('Oil & balm', 'Aceite y bálsamo', 'routine-first-cleanse', 'pm'), K('Foams & gels', 'Espumas y geles', 'routine-second-cleanse')]),
      ST('tone', 'Tone', 'Tónico', 'Toners, pads and mists that prep and balance.', 'Tónicos, discos y brumas que preparan y equilibran.', [K('Toners', 'Tónicos', 'routine-toners'), K('Toner pads', 'Discos', 'routine-toner-pads'), K('Mists', 'Brumas', 'mists')]),
      ST('treat', 'Treat', 'Tratamiento', 'Serums, ampoules, eye and spot care.', 'Sérums, ampollas, contorno de ojos y granitos.', [K('Serums & ampoules', 'Sérums y ampollas', 'routine-serums'), K('Eye care', 'Contorno de ojos', 'routine-eye-care'), K('Spot care', 'Granitos', 'routine-spot-care')]),
      ST('moisturise', 'Moisturise', 'Hidratación', 'Creams, lotions and face oils.', 'Cremas, lociones y aceites faciales.', [K('Creams', 'Cremas', 'routine-creams'), K('Lotions', 'Lociones', 'routine-lotions'), K('Face oils', 'Aceites faciales', 'routine-face-oils')]),
      ST('protect', 'Protect', 'Protección', 'Daily SPF: creams, sticks and cushions.', 'SPF diario: cremas, barras y cushions.', [K('Sun cream', 'Crema solar', 'routine-sun-cream'), K('Sun sticks', 'Barras solares', 'routine-sun-sticks'), K('Sun cushions', 'Cushions solares', 'sun-cushion')], 'am')
    ] },
    { k: 'makeup', n: t('Makeup', 'Maquillaje'), title: t('Build your makeup look', 'Crea tu look de maquillaje'), sub: t('From prep to lips, one step at a time.', 'De la preparación a los labios, paso a paso.'), word: t('makeup', 'maquillaje'), steps: [
      ST('prep', 'Prep', 'Preparación', 'Primers and tone-up bases.', 'Prebases y bases iluminadoras.', [K('Primers', 'Prebases', 'makeup-prep')]),
      ST('base', 'Base', 'Base', 'Cushions, foundations and skin tints.', 'Cushions, bases y tintes de piel.', [K('Cushions', 'Cushions', 'makeup-base/bp-kind-cushion'), K('Foundations & tints', 'Bases y tintes', 'makeup-base/bp-kind-foundation')]),
      ST('conceal', 'Conceal & set', 'Corrector y fijación', 'Concealers, powders and setting sprays.', 'Correctores, polvos y fijadores.', [K('Concealers', 'Correctores', 'makeup-conceal-set/bp-kind-concealer'), K('Powders', 'Polvos', 'makeup-conceal-set/bp-kind-powder'), K('Setting sprays', 'Fijadores', 'makeup-conceal-set/bp-kind-setting-spray')]),
      ST('cheeks', 'Cheeks', 'Mejillas', 'Blush, highlighter and contour.', 'Colorete, iluminador y contorno.', [K('Blush', 'Colorete', 'makeup-cheeks/bp-kind-blush'), K('Highlighters', 'Iluminadores', 'makeup-cheeks/bp-kind-highlighter'), K('Contour', 'Contorno', 'makeup-cheeks/bp-kind-contour')]),
      ST('eyes', 'Eyes & brows', 'Ojos y cejas', 'Shadows, liners, mascaras and brows.', 'Sombras, delineadores, máscaras y cejas.', [K('Eyeshadows', 'Sombras', 'makeup-eyes-brows/bp-kind-eyeshadow'), K('Eyeliners', 'Delineadores', 'makeup-eyes-brows/bp-kind-eyeliner'), K('Mascaras', 'Máscaras', 'makeup-eyes-brows/bp-kind-mascara'), K('Brows', 'Cejas', 'makeup-eyes-brows/bp-kind-brow')]),
      ST('lips', 'Lips', 'Labios', 'Tints, glosses and lipsticks.', 'Tintes, brillos y barras de labios.', [K('Lip tints', 'Tintes de labios', 'makeup-lips/bp-kind-lip-tint'), K('Glosses', 'Brillos', 'makeup-lips/bp-kind-lip-gloss'), K('Lipsticks', 'Barras de labios', 'makeup-lips/bp-kind-lipstick')])
    ] },
    { k: 'hair', n: t('Hair & body', 'Cabello y cuerpo'), title: t('Hair & body care', 'Cuidado de cabello y cuerpo'), sub: t('Hair, body, fragrance and nails.', 'Cabello, cuerpo, fragancia y uñas.'), word: t('hair & body', 'cabello y cuerpo'), steps: [
      ST('hair', 'Hair care & styling', 'Cabello', 'Shampoo, essences and oils, masks and styling.', 'Champú, esencias y aceites, mascarillas y peinado.', [K('Shampoos', 'Champús', 'hair-body-hair/shampoo'), K('Essences & oils', 'Esencias y aceites', 'hair-body-hair/hairessence'), K('Masks', 'Mascarillas', 'hair-body-hair/hairtreatment'), K('Styling', 'Peinado', 'hair-body-hair/hairstyling')]),
      ST('body', 'Body & hands', 'Cuerpo y manos', 'Wash, then moisturise while skin is damp.', 'Lava y luego hidrata con la piel aún húmeda.', [K('Body washes', 'Geles de baño', 'hair-body-body-hands/bodywash'), K('Lotions & creams', 'Lociones y cremas', 'hair-body-body-hands/bp-kind-body-moisturiser'), K('Hand & foot', 'Manos y pies', 'hair-body-body-hands/handfoot')]),
      ST('fragrance', 'Fragrance', 'Fragancia', 'A last touch on the pulse points.', 'Un último toque en los puntos de pulso.', [K('Fragrance', 'Fragancia', 'fragrance')]),
      ST('nails', 'Nails', 'Uñas', 'Nail colours and nail care.', 'Esmaltes y cuidado de uñas.', [K('Nails', 'Uñas', 'nails')])
    ] }
  ];
  var NEEDS = ['all', 'dry', 'sens', 'dull', 'lines', 'oily', 'blem'];
  var FIL = { dry: ['concern-dryness', 'skin-dry'], sens: ['skin-sensitive', 'concern-redness-and-sensitivity', 'concern-weakened-skin-barrier'], dull: ['concern-dullness-and-uneven-tone', 'concern-dark-spots'], lines: ['concern-fine-lines-and-loss-of-firmness'], oily: ['skin-oily', 'concern-excess-oil-and-visible-pores'], blem: ['concern-blemish-prone-skin', 'skin-acne-prone', 'skin-combination'] };
  var KEY = 'bp-wizard-1';
  var S = { need: '', time: 'am', A: {} };
  try { var sv = JSON.parse(localStorage.getItem(KEY)); if (sv && sv.A) S = sv; } catch (e) {}
  if (!S.need) { S.need = 'all'; try { var pf = JSON.parse(localStorage.getItem('bp-beauty-profile')); if (pf) { var have = [].concat(pf.skin_type || [], pf.concerns || []).join(' '); for (var nk in FIL) { if (FIL[nk].some(function (tg) { return have.indexOf(tg) > -1 || have.indexOf(tg.replace(/^(skin|concern)-/, '')) > -1; })) { S.need = nk; break; } } } } catch (e) {} }
  var view = null, msg = {}, lastCur = {};
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }
  function W(a) { return S.A[a] || (S.A[a] = { sel: {}, cur: null, kind: {} }); }
  function area(a) { return AREAS.filter(function (x) { return x.k === a; })[0]; }
  function timeOK(x) { return !x.when || S.time === x.when; }
  function steps(a) { return area(a).steps.filter(function (s) { return a !== 'skin' || timeOK(s); }); }
  function kinds(a, s) { return s.kinds.filter(function (k) { return a !== 'skin' || timeOK(k); }); }
  function sel(a, k) { return W(a).sel[k] || []; }
  function has(a, k) { return sel(a, k).length > 0; }
  function done(a) { return steps(a).filter(function (s) { return has(a, s.k); }).length; }
  function picks(a) { var o = []; steps(a).forEach(function (s) { o = o.concat(sel(a, s.k)); }); return o; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function rate() { var c = window.Shopify && Shopify.currency; return c && c.rate ? Number(c.rate) : 1; }
  function money(v) { try { return new Intl.NumberFormat(document.documentElement.lang || (es ? 'es' : 'en'), { style: 'currency', currency: (window.Shopify && Shopify.currency && Shopify.currency.active) || 'USD' }).format(v * rate()); } catch (e) { return '$' + (v * rate()).toFixed(2); } }
  function plural(n) { return n + ' ' + (n === 1 ? L.product : L.products); }
  function total(list) { return list.reduce(function (s, p) { return s + p.pr; }, 0); }
  function needName(k) { return (C.needs && C.needs[k]) || k; }
  function img(u, w) { return u ? u + (u.indexOf('?') > -1 ? '&' : '?') + 'width=' + w : ''; }

  /* ---------- products ---------- */
  var cache = {}, prodCache = {};
  function col(h, n) {
    var key = h + '|' + n;
    if (!cache[key]) cache[key] = fetch(base + 'collections/' + h + '/products.json?limit=' + n, { credentials: 'same-origin' }).then(function (r) { return r.ok ? r.json() : { products: [] }; }).then(function (j) { return j.products || []; }).catch(function () { return []; });
    return cache[key];
  }
  function kindProducts(h) {
    if (h.indexOf('/') > -1) { var a = h.split('/'); return col(a[0], 250).then(function (ps) { return ps.filter(function (p) { return tags(p).indexOf(a[1]) > -1; }); }); }
    return col(h, 120);
  }
  function tags(p) { return Array.isArray(p.tags) ? p.tags : String(p.tags || '').split(/,\s*/); }
  function norm(p, kn) {
    var v = (p.variants || []).filter(function (x) { return x.available !== false; })[0];
    if (!v || !p.images || !p.images.length) return null;
    var title = p.title, brand = p.vendor || '', m = /^\[([^\]]+)\]\s*(.*)$/.exec(title);
    if (m) { brand = m[1]; title = m[2]; }
    var tg = tags(p), f = [];
    for (var k in FIL) if (FIL[k].some(function (x) { return tg.indexOf(x) > -1; })) f.push(k);
    return { h: p.handle, id: v.id, t: title, b: brand, img: p.images[0].src, pr: Number(v.price), kind: kn, f: f };
  }
  function stepProducts(a, s) {
    var key = a + ':' + s.k + ':' + (a === 'skin' ? S.time : '');
    if (prodCache[key]) return prodCache[key];
    var ks = kinds(a, s);
    prodCache[key] = { loading: true, list: [] };
    Promise.all(ks.map(function (k) { return kindProducts(k.h); })).then(function (res) {
      var seen = {}, list = [];
      res.forEach(function (ps, i) { var c = 0; ps.forEach(function (p) { if (c >= 24 || seen[p.handle]) return; var n = norm(p, ks[i].n); if (!n) return; var g = (n.b + '|' + n.t.replace(/\s*(#|\(|\s-|\d+\s*(ml|g|ea|mL)\b).*$/i, '')).toLowerCase(); if (seen[g]) return; seen[p.handle] = 1; seen[g] = 1; c++; list.push(n); }); });
      prodCache[key] = { loading: false, list: list };
      if (view === a) render();
    });
    return prodCache[key];
  }
  function fOK(a, p) { return a !== 'skin' || S.need === 'all' || p.f.indexOf(S.need) > -1; }

  /* ---------- views ---------- */
  function tile(a) {
    var A = area(a), T = steps(a).length, n = done(a), ps = picks(a);
    return '<button type="button" class="bp-wz__tile bp-wz--' + a + '" data-wz="open" data-a="' + a + '"><span class="bp-wz__ti">' + ic(a, 22) + '</span><span class="bp-wz__tx"><b>' + esc(A.title) + '</b><small>' + T + ' ' + L.steps + ' · ' + esc(A.sub) + '</small></span><span class="bp-wz__tb">' +
      (ps.length ? '<span class="bp-wz__thumbs">' + ps.slice(0, 4).map(function (p) { return '<span class="bp-wz__th"><img src="' + esc(img(p.img, 96)) + '" alt="" width="34" height="34" loading="lazy"></span>'; }).join('') + '</span>' : '') +
      '<span class="bp-wz__mini" aria-hidden="true"><i style="width:' + (n / T * 100) + '%"></i></span><span class="bp-wz__go">' + (n === T ? L.ready + ' ✓' : n ? L.cont : L.start) + ' ' + ic('arr', 14) + '</span></span></button>';
  }
  function home() { return '<p class="bp-wz__ask">' + L.tiles_h + '</p><div class="bp-wz__tiles">' + AREAS.map(function (A) { return tile(A.k); }).join('') + '</div>'; }
  function card(a, s, i, cur) {
    var ps = sel(a, s.k), ok = ps.length > 0, on = s.k === cur;
    var lab = ps.length === 1 ? esc(ps[0].t) : plural(ps.length) + ' · ' + money(total(ps));
    return '<button type="button" class="bp-wz__card' + (ok ? ' is-ok' : '') + (on ? ' is-on' : '') + '" data-wz="go" data-s="' + s.k + '"' + (on ? ' aria-current="step"' : '') + '><span class="bp-wz__ch"><span class="bp-wz__num">' + (ok ? ic('check', 16) : i + 1) + '</span><b>' + esc(s.n) + '</b>' + (ps.length > 1 ? '<span class="bp-wz__cnt">' + ps.length + '</span>' : '') + '</span>' +
      (ok ? '<span class="bp-wz__pick"><span class="bp-wz__stack">' + ps.slice(0, 3).map(function (p) { return '<span class="bp-wz__th"><img src="' + esc(img(p.img, 96)) + '" alt="" width="40" height="40" loading="lazy"></span>'; }).join('') + '</span><span>' + lab + '</span></span>'
        : '<small>' + esc(s.d) + '</small><span class="bp-wz__cta">' + (on ? L.choosing : L.choose) + '</span>') + '</button>';
  }
  function pcard(a, s, p, top) {
    var on = sel(a, s.k).some(function (x) { return x.h === p.h; });
    return '<button type="button" class="bp-wz__pc' + (on ? ' is-on' : '') + (top ? ' is-top' : '') + '" data-wz="pick" data-s="' + s.k + '" data-h="' + esc(p.h) + '" aria-pressed="' + on + '">' + (top ? '<span class="bp-wz__top">' + ic('star', 10) + L.top + '</span>' : '') + '<span class="bp-wz__ck">' + ic('check', 14) + '</span><span class="bp-wz__im"><img src="' + esc(img(p.img, 300)) + '" alt="" width="150" height="150" loading="lazy"></span><span class="bp-wz__br">' + esc(p.b) + '</span><span class="bp-wz__tt">' + esc(p.t) + '</span><span class="bp-wz__pr">' + money(p.pr) + '</span></button>';
  }
  function panel(a, s) {
    var w = W(a); w.more = w.more || {}; var data = stepProducts(a, s), ks = kinds(a, s), kc = w.kind[s.k] || 'all';
    if (kc !== 'all' && !ks.some(function (k) { return k.n === kc; })) kc = 'all';
    var vis = data.list.filter(function (p) { return fOK(a, p); });
    var top = vis.length ? vis[0].h : '';
    var shown = vis.filter(function (p) { return kc === 'all' || p.kind === kc; }), cap = window.innerWidth < 750 ? 8 : 12, more = shown.length > cap && !w.more[s.k + kc]; if (more) shown = shown.slice(0, cap);
    var chips = ks.length > 1 && !data.loading ? '<div class="bp-wz__kinds" role="group">' + [{ n: 'all', l: L.all }].concat(ks.map(function (k) { return { n: k.n, l: k.n }; })).map(function (k) { var c = vis.filter(function (p) { return k.n === 'all' || p.kind === k.n; }).length; return '<button type="button" class="bp-wz__kind" data-wz="kind" data-s="' + s.k + '" data-k="' + esc(k.n) + '" aria-pressed="' + (kc === k.n) + '">' + esc(k.l) + ' <small>' + c + '</small></button>'; }).join('') + '</div>' : '';
    var body = data.loading ? '<div class="bp-wz__grid">' + [0, 1, 2, 3, 4].map(function () { return '<span class="bp-wz__sk"></span>'; }).join('') + '</div><p class="visually-hidden" role="status">' + L.loading + '</p>'
      : shown.length ? '<div class="bp-wz__grid">' + shown.map(function (p) { return pcard(a, s, p, p.h === top); }).join('') + '</div>' + (more ? '<button type="button" class="bp-wz__btn bp-wz__btn--line bp-wz__more" data-wz="more" data-s="' + s.k + '" data-k="' + esc(kc) + '">' + L.show_more + '</button>' : '')
      : '<p class="bp-wz__empty">' + L.none + (a === 'skin' && S.need !== 'all' ? ' <button type="button" class="bp-wz__link" data-wz="need" data-n="all">' + L.show_all + '</button>' : '') + '</p>';
    var n = sel(a, s.k).length, L2 = steps(a), i = L2.indexOf(s), last = i === L2.length - 1;
    return '<div class="bp-wz__panel"><div class="bp-wz__ph"><b>' + esc(s.n) + (data.loading ? '' : ' · ' + plural(vis.length)) + '</b><small>' + esc(s.d) + '</small></div>' + chips + body +
      '<div class="bp-wz__foot"><small>' + (n ? plural(n) + ' ' + L.sel_more : L.pick1) + '</small>' + (n ? '<button type="button" class="bp-wz__btn" data-wz="next" data-s="' + s.k + '">' + (last && done(a) === L2.length ? L.done_b : L.next_s) + ' ' + ic('arr', 15) + '</button>' : '') + '</div></div>';
  }
  function wizard(a) {
    var A = area(a), w = W(a), L2 = steps(a), T = L2.length, n = done(a), ps = picks(a);
    if (!w.cur || !L2.some(function (s) { return s.k === w.cur; })) { var f = L2.filter(function (s) { return !has(a, s.k); })[0]; w.cur = (f || L2[0]).k; }
    var s = L2.filter(function (x) { return x.k === w.cur; })[0], i = L2.indexOf(s);
    var h = '<button type="button" class="bp-wz__back" data-wz="home">' + ic('back', 16) + L.all_r + '</button>' +
      '<div class="bp-wz__hd"><span class="bp-wz__ti">' + ic(a, 20) + '</span><span class="bp-wz__tx"><b>' + esc(A.title) + '</b><small>' + esc(A.sub) + '</small></span>' +
      (a === 'skin' ? '<div class="bp-wz__seg" role="group" aria-label="' + esc(C.time_label || '') + '"><button type="button" data-wz="time" data-t="am" aria-pressed="' + (S.time === 'am') + '">' + esc(C.am || 'Morning') + '</button><button type="button" data-wz="time" data-t="pm" aria-pressed="' + (S.time === 'pm') + '">' + esc(C.pm || 'Evening') + '</button></div>' : '') + '</div>';
    if (a === 'skin') h += '<div class="bp-wz__needs"><span class="bp-wz__nl" id="bp-wz-nl">' + esc(C.needs_label || '') + '</span><div class="bp-wz__chips" role="group" aria-labelledby="bp-wz-nl">' + NEEDS.map(function (k) { return '<button type="button" class="bp-wz__chip" data-wz="need" data-n="' + k + '" aria-pressed="' + (S.need === k) + '">' + esc(needName(k)) + '</button>'; }).join('') + '</div></div>' + (S.need !== 'all' ? '<p class="bp-wz__note">' + L.showing.replace('{n}', esc(needName(S.need).toLowerCase())) + '</p>' : '');
    var m = msg[a] || '';
    h += '<div class="bp-wz__prog"><div class="bp-wz__bar" role="progressbar" aria-valuemin="0" aria-valuemax="' + T + '" aria-valuenow="' + n + '"><i style="width:' + (n / T * 100) + '%"></i></div><span class="bp-wz__ptx"><b>' + n + ' ' + L.of + ' ' + T + ' ' + L.steps + '</b> · ' + plural(ps.length) + ' · ' + money(total(ps)) + '</span>' +
      (ps.length ? '<button type="button" class="bp-wz__btn bp-wz__btn--line" data-wz="cart">' + (m === 'adding' ? L.adding : L.add.replace('{n}', ps.length)) + '</button>' : '') + '</div>';
    if (m === 'added') h += '<p class="bp-wz__msg" role="status">' + L.added + ' · <a href="' + esc(C.cart || base + 'cart') + '">' + L.view_cart + '</a></p>';
    if (m === 'err') h += '<p class="bp-wz__msg is-err" role="alert">' + L.err + '</p>';
    h += '<div class="bp-wz__stc"><b>' + L.step + ' ' + (i + 1) + ' ' + L.of + ' ' + T + ' · ' + esc(s.n) + '</b><span class="bp-wz__ar"><button type="button" data-wz="go" data-s="' + (i ? L2[i - 1].k : '') + '"' + (i ? '' : ' disabled') + ' aria-label="' + L.prev + '">' + ic('l', 18) + '</button><button type="button" data-wz="go" data-s="' + (i < T - 1 ? L2[i + 1].k : '') + '"' + (i < T - 1 ? '' : ' disabled') + ' aria-label="' + L.next_s + '">' + ic('r', 18) + '</button></span></div>';
    h += '<div class="bp-wz__slider"><button type="button" class="bp-wz__sa bp-wz__sa--l" data-sl="-1" aria-label="' + L.back_s + '" hidden>' + ic('l', 18) + '</button><div class="bp-wz__cards">' + L2.map(function (x, k) { return card(a, x, k, w.cur); }).join('') + '</div><button type="button" class="bp-wz__sa bp-wz__sa--r" data-sl="1" aria-label="' + L.more + '" hidden>' + ic('r', 18) + '</button><div class="bp-wz__dots" aria-hidden="true" hidden>' + L2.map(function () { return '<i></i>'; }).join('') + '</div></div>';
    h += panel(a, s);
    if (n === T) h += '<div class="bp-wz__done"><div><b>' + L.complete.replace('{a}', esc(A.word)) + '</b><small>' + plural(ps.length) + ' · ' + money(total(ps)) + ' · ' + L.every + '</small></div><div class="bp-wz__acts"><button type="button" class="bp-wz__btn bp-wz__btn--line" data-wz="reset">' + L.edit + '</button><button type="button" class="bp-wz__btn" data-wz="cart">' + L.add_all + ' ' + ic('arr', 16) + '</button></div></div>';
    return '<div class="bp-wz--' + a + '">' + h + '</div>';
  }
  function slider() {
    var sl = app.querySelector('.bp-wz__slider'); if (!sl) return;
    var c = sl.querySelector('.bp-wz__cards'), pv = sl.querySelector('.bp-wz__sa--l'), nx = sl.querySelector('.bp-wz__sa--r'), dw = sl.querySelector('.bp-wz__dots'), dots = dw.querySelectorAll('i');
    function up() {
      var over = c.scrollWidth > c.clientWidth + 2;
      pv.hidden = !over || c.scrollLeft < 4; nx.hidden = !over || c.scrollLeft > c.scrollWidth - c.clientWidth - 4; dw.hidden = !over;
      var f = c.firstElementChild, w = f ? f.getBoundingClientRect().width + 10 : 1, vis = Math.max(1, Math.round(c.clientWidth / w)), st = Math.round(c.scrollLeft / w);
      for (var i = 0; i < dots.length; i++) dots[i].className = i >= st && i < st + vis ? 'is-on' : '';
    }
    c.addEventListener('scroll', up, { passive: true });
    var on = c.querySelector('.is-on');
    if (on && lastCur[view] !== W(view).cur) {
      var l = on.offsetLeft - c.offsetLeft, r = l + on.offsetWidth;
      if (l < c.scrollLeft || r > c.scrollLeft + c.clientWidth) c.scrollLeft = Math.max(0, l - 12);
    }
    lastCur[view] = W(view).cur;
    up();
  }
  var keepX = 0;
  function render() {
    var c0 = app.querySelector('.bp-wz__cards'); keepX = c0 ? c0.scrollLeft : 0;
    app.innerHTML = view ? wizard(view) : home();
    var c1 = app.querySelector('.bp-wz__cards'); if (c1) c1.scrollLeft = keepX;
    slider();
  }
  function top() { var r = root.getBoundingClientRect(); if (r.top < 0 || r.top > window.innerHeight * .5) root.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
  function cart(a) {
    var ps = picks(a); if (!ps.length) return;
    msg[a] = 'adding'; render();
    fetch(base + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, credentials: 'same-origin', body: JSON.stringify({ items: ps.map(function (p) { return { id: p.id, quantity: 1 }; }) }) })
      .then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function () { msg[a] = 'added'; render(); document.dispatchEvent(new CustomEvent('cart:update', { bubbles: true })); })
      .catch(function () { msg[a] = 'err'; render(); });
  }
  app.addEventListener('click', function (e) {
    var sb = e.target.closest('[data-sl]');
    if (sb) { var c = app.querySelector('.bp-wz__cards'); c.scrollBy({ left: +sb.getAttribute('data-sl') * c.clientWidth * .8, behavior: 'smooth' }); return; }
    var b = e.target.closest('[data-wz]'); if (!b || b.disabled) return;
    var act = b.getAttribute('data-wz'), a = view, s = b.getAttribute('data-s'), w = a ? W(a) : null;
    if (a) msg[a] = msg[a] === 'adding' ? 'adding' : '';
    if (act === 'open') { view = b.getAttribute('data-a'); render(); top(); return; }
    if (act === 'home') { view = null; render(); top(); return; }
    if (act === 'go') { if (s) w.cur = s; }
    else if (act === 'kind') { w.kind[s] = b.getAttribute('data-k'); }
    else if (act === 'more') { w.more = w.more || {}; w.more[s + b.getAttribute('data-k')] = 1; }
    else if (act === 'need') { S.need = b.getAttribute('data-n'); }
    else if (act === 'time') { S.time = b.getAttribute('data-t'); }
    else if (act === 'pick') {
      var data = stepProducts(a, steps(a).filter(function (x) { return x.k === s; })[0]), h = b.getAttribute('data-h');
      var p = data.list.filter(function (x) { return x.h === h; })[0], cur = sel(a, s).slice(), k = -1;
      cur.forEach(function (x, j) { if (x.h === h) k = j; });
      if (k > -1) cur.splice(k, 1); else if (p) cur.push({ h: p.h, id: p.id, t: p.t, b: p.b, img: p.img, pr: p.pr });
      w.sel[s] = cur;
    }
    else if (act === 'next') {
      var L2 = steps(a), i = L2.map(function (x) { return x.k; }).indexOf(s);
      var nx = L2.slice(i + 1).concat(L2.slice(0, i)).filter(function (x) { return !has(a, x.k); })[0];
      if (nx) w.cur = nx.k; else if (i < L2.length - 1) w.cur = L2[i + 1].k;
      save(); render();
      if (!nx && done(a) === L2.length) { var d = app.querySelector('.bp-wz__done'); if (d) d.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
      else { var st = app.querySelector('.bp-wz__stc'); if (st && st.getBoundingClientRect().top < 0) st.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
      return;
    }
    else if (act === 'reset') { S.A[a] = { sel: {}, cur: null, kind: {} }; }
    else if (act === 'cart') { cart(a); return; }
    save(); render();
  });
  render();
})();
