/* Homepage routine wizards (snippets/bp-wizard.liquid, styles assets/bp-wizard.css).
   Five separate wizards: Skin, Makeup, Hair, Body and Wellness. The section opens on five tiles; a tile turns the section
   into that wizard: step counter with arrows, a row of step cards (a slider when they don't fit; dotted while a
   step is empty), and the open step's products below (type chips, pick one or more, Top pick, Next step).
   Products come from the step collections' products.json (kind = collection, or parent collection + tag).
   Picks, the skin need and morning/evening are kept in this browser only (localStorage "bp-wizard-1"). */
(function () {
  var root = document.querySelector('[data-bp-wz]'); if (!root) return;
  var app = root.querySelector('[data-bp-wz-app]'), hero = document.querySelector('[data-bp-wz-hero]');       // hero: the same routine cards at the top of the home page
  var C = {}; try { C = JSON.parse(root.querySelector('[data-bp-wz-cfg]').textContent); } catch (e) {}
  var es = C.lang === 'es', base = (C.root || '/').replace(/\/?$/, '/');
  function t(en, sp) { return es ? sp : en; }
  var L = {
    tiles_h: t('What would you like to build?', '¿Qué quieres crear?'),
    steps: t('steps', 'pasos'), start: t('Start', 'Empezar'), cont: t('Continue', 'Continuar'), ready: t('Ready', 'Lista'),
    all_r: t('Close', 'Cerrar'), back_r: t('All routines', 'Todas las rutinas'), step: t('Step', 'Paso'), of: t('of', 'de'),
    prev: t('Previous step', 'Paso anterior'), next_s: t('Next step', 'Siguiente paso'), more: t('More steps', 'Más pasos'), back_s: t('Earlier steps', 'Pasos anteriores'),
    choose: t('Choose products', 'Elegir productos'), choosing: t('Choosing…', 'Eligiendo…'),
    product: t('product', 'producto'), products: t('products', 'productos'), all: t('All', 'Todo'),
    top: t('Top pick', 'Recomendado'), loading: t('Loading products…', 'Cargando productos…'),
    none: t('No products for this skin need here yet.', 'Aún no hay productos para esta necesidad aquí.'), show_all: t('Show all', 'Ver todo'), pages: t('Product pages', 'Páginas de productos'), pg_prev: t('Previous page', 'Página anterior'), pg_next: t('Next page', 'Página siguiente'), fit: t('Fits my profile', 'Encaja con mi perfil'), fits_you: t('Fits you', 'Para ti'), fit_need: t('Tell us about your skin, hair and the ingredients you avoid to see products that fit you.', 'Cuéntanos sobre tu piel, tu cabello y los ingredientes que evitas para ver productos que encajan contigo.'), fit_go: t('Complete my beauty profile', 'Completar mi perfil de belleza'), fit_on: t('Products that fit your beauty profile come first; ones with ingredients you avoid are hidden.', 'Los productos que encajan con tu perfil de belleza aparecen primero; se ocultan los que tienen ingredientes que evitas.'), opt: t('Optional', 'Opcional'), skip: t('Skip', 'Omitir'), skip_req: t('Skip for now', 'Omitir por ahora'), opt_n: t('optional', 'opcionales'), t_am: t('Morning routine', 'Rutina de mañana'), t_pm: t('Evening routine', 'Rutina de noche'), t_am_x: t('ends with SPF', 'termina con SPF'), t_pm_x: t('double cleanse', 'doble limpieza'), w_am: t('Morning', 'Mañana'), w_pm: t('Evening', 'Noche'), w_both: t('Morning & evening', 'Mañana y noche'),
    pick1: t('Pick one or more products', 'Elige uno o más productos'), sel_more: t('selected · tap more to add, tap again to remove', 'seleccionados · toca más para añadir, toca de nuevo para quitar'),
    done_b: t('Done', 'Listo'), add: t('Add {n} to cart', 'Añadir {n} al carrito'), adding: t('Adding…', 'Añadiendo…'), added: t('Added to cart', 'Añadido al carrito'),
    view_cart: t('View cart', 'Ver carrito'), err: t('Could not add to cart. Please try again.', 'No se pudo añadir al carrito. Inténtalo de nuevo.'),
    complete: t('Your {a} routine is complete', 'Tu rutina de {a} está completa'), every: t('every step covered', 'todos los pasos cubiertos'),
    add_all: t('Add all to cart', 'Añadir todo al carrito'), edit: t('Start over', 'Empezar de nuevo'),
    showing: t('Showing products for {n} in every step; the Top pick follows your choice.', 'Mostramos productos para {n} en cada paso; el Recomendado sigue tu elección.'),
    f_type: t('Product type', 'Tipo de producto'), f_need: t('Skin need', 'Necesidad de la piel'), f_bar: t('Filter products', 'Filtrar productos'), clear: t('Clear', 'Borrar'), clear_all: t('Clear all', 'Borrar todo'), remove: t('Remove filter', 'Quitar filtro'), none_f: t('No products match these filters.', 'Ningún producto coincide con estos filtros.'), lay: t('Layout', 'Vista'), lay_post: t('Poster', 'Póster'), lay_row: t('One row', 'Una fila'), lay_grid: t('Grid', 'Cuadrícula'), see_all: t('See all {n}', 'Ver los {n}'), r_prev: t('Previous products', 'Productos anteriores'), r_next: t('More products', 'Más productos'),
    ql: t('Quick look', 'Vista rápida'), cmp: t('Compare', 'Comparar'), prev_p: t('Previous product', 'Producto anterior'), next_p: t('Next product', 'Producto siguiente'), ql_of: t('{i} of {n}', '{i} de {n}'),
    t_ov: t('Overview', 'Resumen'), t_ing: t('Ingredients', 'Ingredientes'), t_how: t('How to use', 'Modo de uso'), key_i: t('Key ingredients', 'Ingredientes clave'), full_l: t('Full list · {n} ingredients', 'Lista completa · {n} ingredientes'), per100: t('per 100 ml', 'por 100 ml'), n_ing: t('{n} ingredients', '{n} ingredientes'),
    add_to: t('Add to {s}', 'Añadir a {s}'), added_to: t('Added to {s}', 'Añadido a {s}'), page: t('Full product page', 'Ver página del producto'), pic: t('Picture {n}', 'Imagen {n}'), no_how: t('See the product page for directions.', 'Consulta la página del producto para el modo de uso.'),
    fit_ok: t('Good match for your profile', 'Buena opción para tu perfil'), fit_w: t('Check before adding', 'Revisa antes de añadir'), fit_w_x: t('Contains {i}, which your profile says you avoid.', 'Contiene {i}, que tu perfil indica que evitas.'), fit_n: t('Neutral for your profile', 'Neutral para tu perfil'),
    fit_none: t('Does it suit you?', '¿Es para ti?'), fit_none_x: t('Complete your beauty profile to see matches and ingredient alerts.', 'Completa tu perfil de belleza para ver coincidencias y alertas de ingredientes.'), fit_unk: t('No ingredient list to check against your profile.', 'Sin lista de ingredientes para comparar con tu perfil.'), no_avoid: t('No ingredients you avoid.', 'Sin ingredientes que evitas.'),
    cmp_n: t('{n} of 3 to compare', '{n} de 3 para comparar'), cmp_t: t('Compare {n} products', 'Comparar {n} productos'), cmp_clr: t('Clear comparison', 'Quitar comparación'), best: t('best value', 'mejor precio'), price: t('Price', 'Precio'), for_you: t('For you', 'Para ti'), good: t('Good match', 'Buena opción'), neutral: t('Neutral', 'Neutral'), contains: t('Contains {i}', 'Contiene {i}'), cmp_sel: t('Compare ({n})', 'Comparar ({n})'), cmp_hint: t('Select 2 or more products to compare them', 'Selecciona 2 o más productos para compararlos')
  };
  var ICON = {
    skin: '<path d="M12 3c3 4 6 7.2 6 11a6 6 0 01-12 0c0-3.8 3-7 6-11z"/>',
    makeup: '<path d="M9 21h6V11H9zM10 11V7l4-3v7"/>',
    body: '<path d="M5 19c0-8 6-14 14-14 0 8-6 14-14 14zM5 19l7-7"/>', well: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    hair: '<path d="M6 21c0-6 3-8 3-12S8 4 8 3M12 21c0-6 3-8 3-12s-1-5-1-6M18 21c0-5 2-7 2-10"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>', arr: '<path d="M5 12h14M13 6l6 6-6 6"/>', back: '<path d="M19 12H5M11 6l-6 6 6 6"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>',
    dn: '<path d="M6 9l6 6 6-6"/>', eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>', plus: '<path d="M12 5v14M5 12h14"/>', cmp: '<rect x="3" y="4" width="7" height="16" rx="1.5"/><rect x="14" y="4" width="7" height="16" rx="1.5"/>', ext: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V7a1 1 0 011-1h5"/>', user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>', l: '<path d="M15 6l-6 6 6 6"/>', r: '<path d="M9 6l6 6-6 6"/>', star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z" fill="currentColor" stroke="none"/>'
  };
  var TIC = {        // time of day: small icons on step cards, and the art on the Morning / Evening cards
    am: '<svg viewBox="0 0 24 24" fill="none" stroke="#E8931A" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="#FFC44D"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/></svg>',
    pm: '<svg viewBox="0 0 24 24" fill="none" stroke="#5B5FC7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" fill="#C9CDF2"/></svg>',
    both: '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="7.5" cy="12" r="3" fill="#FFC44D" stroke="#E8931A"/><path d="M7.5 6.5v1.2M7.5 16.3v1.2M2 12h1.2" stroke="#E8931A"/><path d="M21 14a5 5 0 0 1-6.6-6.6A5.5 5.5 0 1 0 21 14Z" fill="#C9CDF2" stroke="#5B5FC7"/></svg>',
    sunrise: '<svg viewBox="0 0 40 40" fill="none" aria-hidden="true"><path d="M4 30h32" stroke="#E8931A" stroke-width="2" stroke-linecap="round"/><path d="M11 30a9 9 0 0 1 18 0" fill="#FFC44D"/><path d="M20 9v4M9 14l3 3M31 14l-3 3" stroke="#E8931A" stroke-width="2" stroke-linecap="round"/></svg>',
    night: '<svg viewBox="0 0 40 40" fill="none" aria-hidden="true"><path d="M30 24A12 12 0 0 1 15 9a12 12 0 1 0 15 15Z" fill="#C9CDF2"/><circle cx="29" cy="9" r="1.4" fill="#E9ECFF"/><circle cx="33" cy="16" r="1" fill="#E9ECFF"/><circle cx="24" cy="5" r="1" fill="#E9ECFF"/></svg>'
  };
  function ic(k, w) { return '<svg viewBox="0 0 24 24" width="' + (w || 16) + '" height="' + (w || 16) + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + ICON[k] + '</svg>'; }
  function K(en, sp, h) { return { n: t(en, sp), h: h }; }
  function ST(k, en, sp, den, dsp, kinds, o) { o = o || {}; return { k: k, n: t(en, sp), d: t(den, dsp), kinds: kinds, when: o.when, opt: !!o.opt, tip: o.tip }; }
  var OPT = { opt: true };
  var AREAS = [
    { k: 'skin', n: t('Skin', 'Piel'), title: t('Build your skin routine', 'Crea tu rutina de piel'), sub: t('Cleanse to SPF, morning or evening, matched to your skin.', 'De la limpieza al SPF, de mañana o de noche, según tu piel.'), word: t('skin', 'piel'), steps: [
      ST('cleanse', 'Cleanse', 'Limpieza', 'A gentle foam or gel to start the day fresh.', 'Una espuma o gel suave para empezar el día.', [K('Foams & gels', 'Espumas y geles', 'routine-second-cleanse')], { when: 'am' }),
      ST('cleanse1', 'First cleanse', 'Primera limpieza', 'Oil, balm or water to melt off SPF and makeup.', 'Aceite, bálsamo o agua para retirar el SPF y el maquillaje.', [K('Oils & balms', 'Aceites y bálsamos', 'routine-first-cleanse')], { when: 'pm' }),
      ST('cleanse2', 'Second cleanse', 'Segunda limpieza', 'A foam or gel to wash away what is left.', 'Una espuma o gel para quitar lo que queda.', [K('Foams & gels', 'Espumas y geles', 'routine-second-cleanse')], { when: 'pm' }),
      ST('tone', 'Tone', 'Tónico', 'Toners, pads and mists that prep and balance.', 'Tónicos, discos y brumas que preparan y equilibran.', [K('Toners', 'Tónicos', 'routine-toners'), K('Toner pads', 'Discos', 'routine-toner-pads'), K('Mists', 'Brumas', 'mists')]),
      ST('essence', 'Essence', 'Esencia', 'A light, watery layer that preps skin for treatments.', 'Una capa ligera y acuosa que prepara la piel para los tratamientos.', [K('Essences', 'Esencias', 'routine-essence')], OPT),
      ST('treat', 'Treat', 'Tratamiento', 'Serums, ampoules, eye and spot care.', 'Sérums, ampollas, contorno de ojos y granitos.', [K('Serums & ampoules', 'Sérums y ampollas', 'routine-serums'), K('Eye care', 'Contorno de ojos', 'routine-eye-care'), K('Spot care', 'Granitos', 'routine-spot-care')], { tip: { pm: t('Using retinol or acids tonight? Wear SPF tomorrow morning.', '¿Usas retinol o ácidos esta noche? Usa SPF mañana por la mañana.') } }),
      ST('moisturise', 'Moisturise', 'Hidratación', 'Creams, lotions, face oils and lip care that seal everything in.', 'Cremas, lociones, aceites faciales y cuidado de labios que lo sellan todo.', [K('Creams', 'Cremas', 'routine-creams'), K('Lotions', 'Lociones', 'routine-lotions'), K('Face oils', 'Aceites faciales', 'routine-face-oils'), K('Lip care', 'Cuidado de labios', 'routine-lip-care')]),
      ST('sleeping', 'Sleeping mask', 'Mascarilla de noche', 'A final overnight layer, a few nights a week.', 'Una última capa para la noche, algunas noches por semana.', [K('Sleeping masks', 'Mascarillas de noche', 'routine-sleeping-masks')], { when: 'pm', opt: true }),
      ST('protect', 'Protect', 'Protección', 'Daily SPF: creams, sticks and cushions.', 'SPF diario: cremas, barras y cushions.', [K('Sun cream', 'Crema solar', 'routine-sun-cream'), K('Sun sticks', 'Barras solares', 'routine-sun-sticks'), K('Sun cushions', 'Cushions solares', 'sun-cushion')], { when: 'am' }),
      ST('weekly', 'Weekly care', 'Cuidado semanal', 'Masks, peels and patches, 1 to 3 times a week.', 'Mascarillas, exfoliantes y parches, de 1 a 3 veces por semana.', [K('Sheet masks', 'Mascarillas de tela', 'weekly-sheet-masks'), K('Wash-off masks', 'Mascarillas con enjuague', 'weekly-wash-off-masks'), K('Peels & scrubs', 'Exfoliantes', 'weekly-peels-scrubs'), K('Patches', 'Parches', 'weekly-patches')], OPT)
    ] },
    { k: 'makeup', n: t('Makeup', 'Maquillaje'), title: t('Build your makeup look', 'Crea tu look de maquillaje'), sub: t('From prep to lips, after your skincare and SPF.', 'De la preparación a los labios, después de tu skincare y SPF.'), word: t('makeup', 'maquillaje'), steps: [
      ST('prep', 'Prep', 'Preparación', 'Primers and tone-up bases that smooth and help makeup last.', 'Prebases y bases iluminadoras que alisan y fijan el maquillaje.', [K('Primers', 'Prebases', 'makeup-prep')]),
      ST('base', 'Base', 'Base', 'Cushions, foundations and skin tints.', 'Cushions, bases y tintes de piel.', [K('Cushions', 'Cushions', 'makeup-base/bp-kind-cushion'), K('Foundations & tints', 'Bases y tintes', 'makeup-base/bp-kind-foundation'), K('With SPF', 'Con SPF', 'makeup-base/bp-type-spf-makeup')]),
      ST('conceal', 'Conceal & set', 'Corrector y fijación', 'Concealers, powders and setting sprays.', 'Correctores, polvos y fijadores.', [K('Concealers', 'Correctores', 'makeup-conceal-set/bp-kind-concealer'), K('Powders', 'Polvos', 'makeup-conceal-set/bp-kind-powder'), K('Setting sprays', 'Fijadores', 'makeup-conceal-set/bp-kind-setting-spray')]),
      ST('cheeks', 'Cheeks', 'Mejillas', 'Blush, highlighter and contour.', 'Colorete, iluminador y contorno.', [K('Blush', 'Colorete', 'makeup-cheeks/bp-kind-blush'), K('Highlighters', 'Iluminadores', 'makeup-cheeks/bp-kind-highlighter'), K('Contour', 'Contorno', 'makeup-cheeks/bp-kind-contour')]),
      ST('eyes', 'Eyes & brows', 'Ojos y cejas', 'Shadows, liners, mascaras and brows.', 'Sombras, delineadores, máscaras y cejas.', [K('Eyeshadows', 'Sombras', 'makeup-eyes-brows/bp-kind-eyeshadow'), K('Eyeliners', 'Delineadores', 'makeup-eyes-brows/bp-kind-eyeliner'), K('Mascaras', 'Máscaras', 'makeup-eyes-brows/bp-kind-mascara'), K('Brows', 'Cejas', 'makeup-eyes-brows/bp-kind-brow')]),
      ST('lenses', 'Colour lenses', 'Lentes de color', 'Coloured contact lenses to finish the eye look.', 'Lentes de contacto de color para completar la mirada.', [K('Colour lenses', 'Lentes de color', 'color-lenses')], OPT),
      ST('lips', 'Lips', 'Labios', 'Tints, glosses and lipsticks.', 'Tintes, brillos y barras de labios.', [K('Lip tints', 'Tintes de labios', 'makeup-lips/bp-kind-lip-tint'), K('Glosses', 'Brillos', 'makeup-lips/bp-kind-lip-gloss'), K('Lipsticks', 'Barras de labios', 'makeup-lips/bp-kind-lipstick')]),
      ST('nails', 'Nails', 'Uñas', 'Nail colours and nail care.', 'Esmaltes y cuidado de uñas.', [K('Nails', 'Uñas', 'nails')], OPT),
      ST('tools', 'Tools & puffs', 'Herramientas', 'Puffs, brushes, devices and accessories.', 'Esponjas, brochas, dispositivos y accesorios.', [K('Tools', 'Herramientas', 'also-tools')], OPT),
      ST('remove', 'Take it off', 'Desmaquillar', 'In the evening, an oil or balm cleanser melts makeup off.', 'Por la noche, un aceite o bálsamo limpiador retira el maquillaje.', [K('Oils & balms', 'Aceites y bálsamos', 'routine-first-cleanse')], OPT)
    ] },
    { k: 'hair', n: t('Hair', 'Cabello'), title: t('Build your hair routine', 'Crea tu rutina capilar'), sub: t('Cleanse, treat and nourish, from scalp to ends.', 'Limpia, trata y nutre, del cuero cabelludo a las puntas.'), word: t('hair', 'cabello'), steps: [
      ST('hwash', 'Cleanse scalp & hair', 'Limpiar cuero cabelludo', 'Shampoos and scalp cleansers.', 'Champús y limpiadores del cuero cabelludo.', [K('Shampoos', 'Champús', 'hair-body-hair/shampoo')]),
      ST('htreat', 'Treat', 'Tratar', 'Hair masks and treatments that repair the lengths.', 'Mascarillas y tratamientos que reparan las puntas.', [K('Masks & treatments', 'Mascarillas y tratamientos', 'hair-body-hair/hairtreatment')]),
      ST('hnour', 'Nourish & style', 'Nutrir y peinar', 'Essences and oils for shine, then styling.', 'Esencias y aceites para dar brillo, y luego peinado.', [K('Essences & oils', 'Esencias y aceites', 'hair-body-hair/hairessence'), K('Styling', 'Peinado', 'hair-body-hair/hairstyling')])
    ] },
    { k: 'body', n: t('Body', 'Cuerpo'), title: t('Build your body routine', 'Crea tu rutina corporal'), sub: t('Wash and moisturise, with extra care for hands and feet.', 'Lava e hidrata, con cuidado extra para manos y pies.'), word: t('body', 'cuerpo'), steps: [
      ST('bwash', 'Body wash', 'Gel de baño', 'Body washes and soaps.', 'Geles de baño y jabones.', [K('Body washes', 'Geles de baño', 'hair-body-body-hands/bodywash')]),
      ST('bcare', 'Moisturise body', 'Hidratar el cuerpo', 'Lotions and creams, best on still-damp skin.', 'Lociones y cremas, mejor con la piel aún húmeda.', [K('Lotions & creams', 'Lociones y cremas', 'hair-body-body-hands/bodylotion')]),
      ST('hands', 'Hands & feet', 'Manos y pies', 'Hand creams and foot care.', 'Cremas de manos y cuidado de pies.', [K('Hand & foot', 'Manos y pies', 'hair-body-body-hands/handfoot')], OPT)
    ] },
    { k: 'well', n: t('Wellness', 'Bienestar'), title: t('Build your wellness routine', 'Crea tu rutina de bienestar'), sub: t('Fragrance, oral care and inner beauty.', 'Fragancia, cuidado bucal y belleza interior.'), word: t('wellness', 'bienestar'), steps: [
      ST('fragrance', 'Fragrance', 'Fragancia', 'A last touch on the pulse points.', 'Un último toque en los puntos de pulso.', [K('Fragrance', 'Fragancia', 'fragrance')]),
      ST('oral', 'Oral care', 'Cuidado bucal', 'Toothpastes and mouth care.', 'Pastas de dientes y cuidado bucal.', [K('Oral care', 'Cuidado bucal', 'oral-care')]),
      ST('inner', 'Inner beauty', 'Belleza interior', 'Supplements that care for skin from within.', 'Suplementos que cuidan la piel desde dentro.', [K('Supplements', 'Suplementos', 'inner-beauty')])
    ] }
  ];
  var NEEDS = ['all', 'dry', 'sens', 'dull', 'lines', 'oily', 'blem'];
  var FIL = { dry: ['concern-dryness', 'skin-dry'], sens: ['skin-sensitive', 'concern-redness-and-sensitivity', 'concern-weakened-skin-barrier'], dull: ['concern-dullness-and-uneven-tone', 'concern-dark-spots'], lines: ['concern-fine-lines-and-loss-of-firmness'], oily: ['skin-oily', 'concern-excess-oil-and-visible-pores'], blem: ['concern-blemish-prone-skin', 'skin-acne-prone', 'skin-combination'] };
  var KEY = 'bp-wizard-1';
  var S = { need: '', time: 'am', A: {} };
  try { var sv = JSON.parse(localStorage.getItem(KEY)); if (sv && sv.A) S = sv; } catch (e) {}
  (function migrate() {   // picks saved when Hair & body was one wizard move to the Body, Wellness and Makeup wizards
    var h = S.A.hair, map = { bwash: 'body', bcare: 'body', fragrance: 'well', oral: 'well', inner: 'well', nails: 'makeup' };
    if (!h || !h.sel || S.v === 2) { S.v = 2; return; }
    for (var k in map) if (h.sel[k]) { var to = S.A[map[k]] || (S.A[map[k]] = { sel: {}, cur: null, kind: {} }); to.sel[k] = h.sel[k]; delete h.sel[k]; }
    if (map[h.cur]) h.cur = null; S.v = 2;
  })();
  if (!S.need) { S.need = 'all'; try { var pf = JSON.parse(localStorage.getItem('bp-beauty-profile')); if (pf) { var have = [].concat(pf.skin_type || [], pf.concerns || []).join(' '); for (var nk in FIL) { if (FIL[nk].some(function (tg) { return have.indexOf(tg) > -1 || have.indexOf(tg.replace(/^(skin|concern)-/, '')) > -1; })) { S.need = nk; break; } } } } catch (e) {} }
  if (!Array.isArray(S.needs)) S.needs = S.need && S.need !== 'all' ? [S.need] : [];       // skin needs: several at once (was one)
  var view = null, msg = {}, lastCur = {}, swapT = false, pop = null, popNew = false;       // pop: the open filter dropdown ('type' or 'need'); popNew: animate it only as it opens
  function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }
  function W(a) { var w = S.A[a] || (S.A[a] = { sel: {}, cur: null, kind: {} }); w.ks = w.ks || {}; return w; }
  function area(a) { return AREAS.filter(function (x) { return x.k === a; })[0]; }
  function timeOK(x) { return !x.when || S.time === x.when; }
  function steps(a) { return area(a).steps.filter(function (s) { return a !== 'skin' || timeOK(s); }); }
  function kinds(a, s) { return s.kinds.filter(function (k) { return a !== 'skin' || timeOK(k); }); }
  function sel(a, k) { return W(a).sel[k] || []; }
  function has(a, k) { return sel(a, k).length > 0; }
  function req(a) { return steps(a).filter(function (s) { return !s.opt; }); }
  function done(a) { return req(a).filter(function (s) { return has(a, s.k); }).length; }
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
    return { h: p.handle, id: v.id, t: title, b: brand, img: p.images[0].src, pr: Number(v.price), kinds: [kn], f: f, imgs: p.images.slice(0, 5).map(function (x) { return x.src; }), body: p.body_html || '' };
  }
  function stepProducts(a, s) {
    var key = a + ':' + s.k + ':' + (a === 'skin' ? S.time : '');
    if (prodCache[key]) return prodCache[key];
    var ks = kinds(a, s);
    prodCache[key] = { loading: true, list: [] };
    Promise.all(ks.map(function (k) { return kindProducts(k.h); })).then(function (res) {
      var seen = {}, list = [];
      res.forEach(function (ps, i) { var c = 0; ps.forEach(function (p) { var kn = ks[i].n, x = seen[p.handle]; if (x) { if (x.kinds.indexOf(kn) < 0) x.kinds.push(kn); return; } if (c >= 24) return; var n = norm(p, kn); if (!n) return; var g = (n.b + '|' + n.t.replace(/\s*(#|\(|\s-|\d+\s*(ml|g|ea|mL)\b).*$/i, '')).toLowerCase(); if (seen[g]) { seen[p.handle] = seen[g]; if (seen[g].kinds.indexOf(kn) < 0) seen[g].kinds.push(kn); return; } seen[p.handle] = n; seen[g] = n; c++; list.push(n); }); });
      prodCache[key] = { loading: false, list: list };
      if (view === a) render();
    });
    return prodCache[key];
  }
  var PF = null, PFready = false;
  try { PF = JSON.parse(localStorage.getItem('bp-beauty-profile')); } catch (e) {}
  function pfFilled() { var p = PF; return !!(p && (p.skin_type || p.sensitivity || (p.concerns || []).length || (p.groups || []).length || (p.avoid || []).length || (p.brands || []).length || (p.types || []).length || p.budget)); }
  function profileLoad() { if (!pfFilled() || !window.BPProfile || !BPProfile.ready) return; BPProfile.ready().then(function (D) { BPProfile._D = BPProfile._D || D; PFready = true; render(); }).catch(function () {}); }
  document.addEventListener('bp:profile', function (e) { PF = e.detail || null; PFready = false; profileLoad(); render(); });
  function fits(a, p) {
    if (!PFready) return false;
    var e; try { e = BPProfile.evaluate(p.h); } catch (x) { return false; }
    if (!e || (e.alerts && e.alerts.length) || e.level === 'allergen' || e.level === 'review' || e.level === 'unverified') return false;
    return a === 'skin' ? (e.level === 'great' || e.level === 'good') : true;
  }
  function strong(p) { if (!PFready) return false; var e; try { e = BPProfile.evaluate(p.h); } catch (x) { return false; } return !!e && !(e.alerts && e.alerts.length) && (e.level === 'great' || e.level === 'good'); }
  function needOK(a, p, nd) { return a !== 'skin' || !nd.length || nd.some(function (n) { return p.f.indexOf(n) > -1; }); }
  function fitOK(a, p) { return !S.fit || !PFready || fits(a, p); }
  function typeOK(p, ty) { return !ty.length || ty.some(function (k) { return p.kinds.indexOf(k) > -1; }); }


  /* ---------- views ---------- */
  function tile(a) {
    var A = area(a), T = req(a).length, O = steps(a).length - T, n = done(a), ps = picks(a);
    return '<button type="button" class="bp-wz__tile bp-wz--' + a + (view === a ? ' is-active' : '') + '" data-wz="open" data-a="' + a + '" aria-expanded="' + (view === a) + '"><span class="bp-wz__ti">' + ic(a, 22) + '</span><span class="bp-wz__tx"><b>' + esc(A.title) + '</b><small>' + T + ' ' + L.steps + (O ? ' + ' + O + ' ' + (O === 1 ? L.opt.toLowerCase() : L.opt_n) : '') + ' · ' + esc(A.sub) + '</small></span><span class="bp-wz__tb">' +
      (ps.length ? '<span class="bp-wz__thumbs">' + ps.slice(0, 4).map(function (p) { return '<span class="bp-wz__th"><img src="' + esc(img(p.img, 96)) + '" alt="" width="34" height="34" loading="lazy"></span>'; }).join('') + '</span>' : '') +
      '<span class="bp-wz__mini" aria-hidden="true"><i style="width:' + (n / T * 100) + '%"></i></span><span class="bp-wz__go">' + (n === T ? L.ready + ' ✓' : n ? L.cont : L.start) + ' ' + ic('arr', 14) + '</span></span></button>';
  }
  function home() { return '<p class="bp-wz__ask">' + L.tiles_h + '</p><div class="bp-wz__tiles">' + AREAS.map(function (A) { return tile(A.k); }).join('') + '</div>'; }
  function card(a, s, i, cur) {
    var ps = sel(a, s.k), ok = ps.length > 0, on = s.k === cur;
    var lab = ps.length === 1 ? esc(ps[0].t) : plural(ps.length) + ' · ' + money(total(ps));
    return '<button type="button" class="bp-wz__card' + (s.opt ? ' is-opt' : '') + (ok ? ' is-ok' : '') + (on ? ' is-on' : '') + '" data-wz="go" data-s="' + s.k + '"' + (on ? ' aria-current="step"' : '') + '><span class="bp-wz__ch"><span class="bp-wz__num">' + (ok ? ic('check', 16) : i + 1) + '</span><b>' + esc(s.n) + '</b>' + (s.opt && !ok ? '<span class="bp-wz__opt">' + L.opt + '</span>' : '') + (ps.length > 1 ? '<span class="bp-wz__cnt">' + ps.length + '</span>' : '') + '</span>' + (a === 'skin' ? '<span class="bp-wz__when">' + TIC[s.when || 'both'] + L['w_' + (s.when || 'both')] + '</span>' : '') +
      (ok ? '<span class="bp-wz__pick"><span class="bp-wz__stack">' + ps.slice(0, 3).map(function (p) { return '<span class="bp-wz__th"><img src="' + esc(img(p.img, 96)) + '" alt="" width="40" height="40" loading="lazy"></span>'; }).join('') + '</span><span>' + lab + '</span></span>'
        : '<small>' + esc(s.d) + '</small><span class="bp-wz__cta">' + (on ? L.choosing : L.choose) + '</span>') + '</button>';
  }
  function pcard0(a, s, p, top) {
    var on = sel(a, s.k).some(function (x) { return x.h === p.h; });
    return '<button type="button" class="bp-wz__pc' + (on ? ' is-on' : '') + (top ? ' is-top' : '') + '" data-wz="pick" data-s="' + s.k + '" data-h="' + esc(p.h) + '" aria-pressed="' + on + '">' + (top ? '<span class="bp-wz__top">' + ic('star', 10) + L.top + '</span>' : '') + '<span class="bp-wz__ck">' + ic('check', 14) + '</span>' + (strong(p) ? '<span class="bp-wz__fit">' + ic('user', 11) + L.fits_you + '</span>' : '') + '<span class="bp-wz__im"><img src="' + esc(img(p.img, 300)) + '" alt="" width="150" height="150" loading="lazy"></span><span class="bp-wz__br">' + esc(p.b) + '</span><span class="bp-wz__tt">' + esc(p.t) + '</span><span class="bp-wz__pr">' + money(p.pr) + '</span></button>';
  }
  function pcard(a, s, p, top) {       // the card picks on tap; Quick look sits on the top left of its picture
    return '<div class="bp-wz__pw">' + pcard0(a, s, p, top) + '<span class="bp-wz__pov"><button type="button" class="bp-wz__qlb" data-wz="ql" data-s="' + s.k + '" data-h="' + esc(p.h) + '" aria-label="' + esc(L.ql + ': ' + p.t) + '" title="' + L.ql + '">' + ic('eye', 15) + '</button></span></div>';
  }


  /* Product filters (design 2, Sephora style): a "Fits my profile" switch, then "Product type" and "Skin need" pills
     that open a checklist with counts (a bottom sheet on phones). Several choices per group (any of them matches);
     the groups combine. Active filters repeat as removable chips with Clear all. */
  /* Product layout (S.wv): One row (default, at most ROWN products and a See all card), Poster (one large picture that slides through the step's first ROWN products, like the
     Discover posters, with the shown product's details and Add / Quick look beside it), or the full grid. */
  var ROWN = 12, PI = {}, LIC = { post: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="3" width="16" height="13" rx="2"/><path d="M9 20h1M14 20h1" stroke-linecap="round"/></svg>', row: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="6" width="5.5" height="12" rx="1.5"/><rect x="9.25" y="6" width="5.5" height="12" rx="1.5"/><path d="M16 6h4a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 20 18h-4"/></svg>', grid: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7.5" height="7.5" rx="1.5"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.5"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.5"/></svg>' };
  function rowUp() {
    var r = app.querySelector('.bp-wz__row'); if (!r) return;
    var up = function () { var l = app.querySelector('.bp-wz__rsa--l'), g = app.querySelector('.bp-wz__rsa--r'), over = r.scrollWidth > r.clientWidth + 2; if (l) l.hidden = !over || r.scrollLeft < 4; if (g) g.hidden = !over || r.scrollLeft > r.scrollWidth - r.clientWidth - 4; };
    if (!r._wz) { r._wz = 1; r.addEventListener('scroll', up, { passive: true }); }
    up();
  }
  function postHtml(a, s, list, top, total) {       // Poster layout: the picture slides; tapping it picks the shown product
    var k = a + ':' + s.k, i = Math.min(PI[k] || 0, list.length - 1), p = list[i], cur = sel(a, s.k), on = function (h) { return cur.some(function (x) { return x.h === h; }); }, n = list.length, nm = s.n;
    var pic = '<div class="bp-wz__pw2"><div class="bp-wz__pss" data-wzp="' + k + '">' + list.map(function (x) { return '<button type="button" class="bp-wz__psl" data-wz="pick" data-s="' + s.k + '" data-h="' + esc(x.h) + '" aria-pressed="' + on(x.h) + '" aria-label="' + esc(x.b + ' ' + x.t) + '"><img src="' + esc(img(x.img, 600)) + '" alt="" width="300" height="300" loading="lazy"><span class="bp-wz__pck">' + ic('check', 16) + '</span></button>'; }).join('') + '</div>' +
      (n > 1 ? '<button type="button" class="bp-wz__rsa bp-wz__rsa--l" data-wzpa="-1" aria-label="' + L.r_prev + '"' + (i ? '' : ' hidden') + '>' + ic('l', 18) + '</button><button type="button" class="bp-wz__rsa bp-wz__rsa--r" data-wzpa="1" aria-label="' + L.r_next + '"' + (i < n - 1 ? '' : ' hidden') + '>' + ic('r', 18) + '</button>' : '') + '</div>';
    var tx = '<div class="bp-wz__ptx">' + (n > 1 ? '<div class="bp-wz__pdh"><span class="bp-wz__pdots" aria-hidden="true">' + list.map(function (x, j) { return '<i class="' + (j === i ? 'is-on' : '') + (on(x.h) ? ' is-pk' : '') + '"></i>'; }).join('') + '</span><small>' + fmt(L.ql_of, { i: i + 1, n: n }) + '</small></div>' : '') +
      ((p.h === top || strong(p)) ? '<span class="bp-wz__pbg">' + (p.h === top ? '<span class="bp-wz__pbt">' + ic('star', 10) + L.top + '</span>' : '') + (strong(p) ? '<span class="bp-wz__pbf">' + ic('user', 11) + L.fits_you + '</span>' : '') + '</span>' : '') +
      '<span class="bp-wz__br">' + esc(p.b) + '</span><b class="bp-wz__ptt">' + esc(p.t) + '</b><span class="bp-wz__ppr">' + money(p.pr) + '</span>' +
      '<div class="bp-wz__pact"><button type="button" class="bp-wz__btn bp-wz__qadd' + (on(p.h) ? ' is-on' : '') + '" data-wz="pick" data-s="' + s.k + '" data-h="' + esc(p.h) + '" aria-pressed="' + on(p.h) + '">' + (on(p.h) ? ic('check', 15) + esc(fmt(L.added_to, { s: nm })) : ic('plus', 15) + esc(fmt(L.add_to, { s: nm }))) + '</button>' +
      '<button type="button" class="bp-wz__fp bp-wz__pql" data-wz="ql" data-s="' + s.k + '" data-h="' + esc(p.h) + '" aria-label="' + esc(L.ql + ': ' + p.t) + '">' + ic('eye', 15) + L.ql + '</button></div>' +
      (total > ROWN ? '<button type="button" class="bp-wz__link bp-wz__pall" data-wz="lay" data-k="grid">' + L.see_all.replace('{n}', total) + ' ' + ic('arr', 14) + '</button>' : '') + '</div>';
    return '<div class="bp-wz__post">' + pic + tx + '</div>';
  }
  function postUp() {       // keep the poster on the stored product, and follow swipes: a new product re-renders the details
    var r = app.querySelector('[data-wzp]'); if (!r) return;
    var k = r.getAttribute('data-wzp'), w = r.clientWidth || 1, want = PI[k] || 0;
    if (Math.round(r.scrollLeft / w) !== want && !r._busy) r.scrollLeft = want * w;
    if (r._wz) return; r._wz = 1;
    r.addEventListener('scroll', function () {
      if (r._t) return; r._t = requestAnimationFrame(function () { r._t = 0; var i = Math.round(r.scrollLeft / (r.clientWidth || 1)); if (i !== (PI[k] || 0)) { PI[k] = i; r._busy = 1; render(); r._busy = 0; } });
    }, { passive: true });
  }
  /* Page numbers: all of them up to 7 pages; otherwise first, last and the pages around the current one, with … between. */
  function pgList(n, c) {
    if (n <= 7) return Array.apply(null, Array(n)).map(function (x, j) { return j; });
    var k = [0, n - 1, c - 1, c, c + 1].filter(function (j, i, a) { return j >= 0 && j < n && a.indexOf(j) === i; }).sort(function (x, y) { return x - y; }), o = [];
    k.forEach(function (j, i) { if (i && j - k[i - 1] > 1) o.push(-1); o.push(j); });
    return o;
  }
  function ddHtml(k, lab, n, rows) {
    return '<span class="bp-wz__dd"><button type="button" class="bp-wz__fp" data-wz="pop" data-k="' + k + '" aria-expanded="' + (pop === k) + '" aria-haspopup="true"' + (n ? ' data-on' : '') + '>' + lab + (n ? '<span class="bp-wz__fn">' + n + '</span>' : '') + ic('dn', 14) + '</button>' +
      (pop === k ? '<span class="bp-wz__scrim" data-wz="pop" data-k="' + k + '"></span><div class="bp-wz__pop' + (popNew ? ' is-new' : '') + '" role="group" aria-label="' + esc(lab) + '"><b class="bp-wz__poph">' + lab + '</b>' + rows + '<div class="bp-wz__popf"><button type="button" class="bp-wz__link" data-wz="clr" data-k="' + k + '">' + L.clear + '</button><button type="button" class="bp-wz__btn" data-wz="pop" data-k="' + k + '">' + L.done_b + '</button></div></div>' : '') + '</span>';
  }
  function row(act, v, lab, on, c) { return '<button type="button" class="bp-wz__opt2" role="checkbox" data-wz="' + act + '" data-n="' + esc(v) + '" aria-checked="' + on + '"' + (c || on ? '' : ' data-zero') + '><i>' + ic('check', 12) + '</i>' + esc(lab) + '<small>' + c + '</small></button>'; }
  function panel(a, s) {
    var w = W(a); var data = stepProducts(a, s), ks = kinds(a, s);
    var ty = (w.ks[s.k] || []).filter(function (n) { return ks.some(function (k) { return k.n === n; }); });
    var nd = a === 'skin' ? S.needs : [];
    var base0 = data.list.filter(function (p) { return fitOK(a, p); });
    var vis = base0.filter(function (p) { return needOK(a, p, nd); });
    if (PFready) vis = vis.map(function (p, i) { return [p, i, strong(p) ? 0 : fits(a, p) ? 1 : 2]; }).sort(function (x, y) { return x[2] - y[2] || x[1] - y[1]; }).map(function (x) { return x[0]; });
    var shown = vis.filter(function (p) { return typeOK(p, ty); }), top = shown.length ? shown[0].h : '', total0 = shown.length, rowL = shown.slice(0, ROWN), lay = S.wv === 'grid' || S.wv === 'post' ? S.wv : 'row';
    qlLists[a + ':' + s.k] = shown.slice();
    var kc = ty.join('|') + '#' + nd.join('|'), cap = window.innerWidth < 750 ? 8 : 12, pages = Math.max(1, Math.ceil(shown.length / cap));
    w.pg = w.pg || {}; var pg = Math.min(pages - 1, w.pg[s.k + kc] || 0); shown = shown.slice(pg * cap, pg * cap + cap);
    var pager = pages > 1 ? '<nav class="bp-wz__pager" aria-label="' + L.pages + '"><button type="button" data-wz="pg" data-s="' + s.k + '" data-k="' + esc(kc) + '" data-p="' + (pg - 1) + '"' + (pg ? '' : ' disabled') + ' aria-label="' + L.pg_prev + '">' + ic('l', 16) + '</button>' +
      pgList(pages, pg).map(function (j) { return j < 0 ? '<span class="bp-wz__gap" aria-hidden="true">…</span>' : '<button type="button" data-wz="pg" data-s="' + s.k + '" data-k="' + esc(kc) + '" data-p="' + j + '"' + (j === pg ? ' aria-current="page"' : '') + '>' + (j + 1) + '</button>'; }).join('') +
      '<button type="button" data-wz="pg" data-s="' + s.k + '" data-k="' + esc(kc) + '" data-p="' + (pg + 1) + '"' + (pg < pages - 1 ? '' : ' disabled') + ' aria-label="' + L.pg_next + '">' + ic('r', 16) + '</button></nav>' : '';
    var bar = '<div class="bp-wz__fbar" role="group" aria-label="' + L.f_bar + '"><button type="button" class="bp-wz__sw" role="switch" data-wz="fit" aria-checked="' + !!S.fit + '"><i></i>' + L.fit + '</button>';
    if (ks.length > 1 && !data.loading) bar += ddHtml('type', L.f_type, ty.length, ks.map(function (k) { var c = vis.filter(function (p) { return p.kinds.indexOf(k.n) > -1; }).length; return row('tk', k.n, k.n, ty.indexOf(k.n) > -1, c); }).join(''));
    if (a === 'skin') bar += ddHtml('need', L.f_need, nd.length, NEEDS.slice(1).map(function (k) { var c = base0.filter(function (p) { return typeOK(p, ty) && p.f.indexOf(k) > -1; }).length; return row('nk', k, needName(k), nd.indexOf(k) > -1, c); }).join(''));
    var nSel = sel(a, s.k).length;
    bar += '<button type="button" class="bp-wz__fp bp-wz__cmpbtn" data-wz="cmpsel" data-s="' + s.k + '"' + (nSel < 2 ? ' aria-disabled="true" title="' + L.cmp_hint + '"' : '') + '>' + ic('cmp', 15) + fmt(L.cmp_sel, { n: nSel }) + '</button>';
    bar += '<span class="bp-wz__lay" role="group" aria-label="' + L.lay + '">' + [['row', L.lay_row, LIC.row], ['post', L.lay_post, LIC.post], ['grid', L.lay_grid, LIC.grid]].map(function (x) { return '<button type="button" data-wz="lay" data-k="' + x[0] + '" aria-pressed="' + (lay === x[0]) + '" aria-label="' + x[1] + '" title="' + x[1] + '">' + x[2] + '</button>'; }).join('') + '</span></div>';
    var x = function (act, v, lab) { return '<button type="button" class="bp-wz__ax" data-wz="' + act + '" data-n="' + esc(v) + '" aria-label="' + esc(L.remove + ': ' + lab) + '">' + esc(lab) + ic('x', 12) + '</button>'; };
    var nAct = (S.fit ? 1 : 0) + ty.length + nd.length;
    var act = nAct ? '<div class="bp-wz__act">' + (S.fit ? x('fit', '', L.fit) : '') + ty.map(function (k) { return x('tk', k, k); }).join('') + nd.map(function (k) { return x('nk', k, needName(k)); }).join('') + '<button type="button" class="bp-wz__link" data-wz="clrall">' + L.clear_all + '</button></div>' : '';
    var fitBox = S.fit && !pfFilled() ? '<p class="bp-wz__note bp-wz__note--box">' + L.fit_need + ' <a href="' + esc(C.profile || base + 'pages/my-beauty-profile') + '">' + L.fit_go + '</a></p>' : '';
    var body = data.loading ? '<div class="bp-wz__grid">' + [0, 1, 2, 3, 4].map(function () { return '<span class="bp-wz__sk"></span>'; }).join('') + '</div><p class="visually-hidden" role="status">' + L.loading + '</p>'
      : shown.length && lay === 'post' ? postHtml(a, s, rowL, top, total0)
      : shown.length && lay === 'row' ? '<div class="bp-wz__shelf"><button type="button" class="bp-wz__rsa bp-wz__rsa--l" data-rs="-1" aria-label="' + L.r_prev + '" hidden>' + ic('l', 18) + '</button><div class="bp-wz__row">' + rowL.map(function (p) { return pcard(a, s, p, p.h === top); }).join('') + (total0 > ROWN ? '<button type="button" class="bp-wz__all" data-wz="lay" data-k="grid">' + L.see_all.replace('{n}', total0) + ' ' + ic('arr', 16) + '</button>' : '') + '</div><button type="button" class="bp-wz__rsa bp-wz__rsa--r" data-rs="1" aria-label="' + L.r_next + '" hidden>' + ic('r', 18) + '</button></div>'
      : shown.length ? '<div class="bp-wz__grid">' + shown.map(function (p) { return pcard(a, s, p, p.h === top); }).join('') + '</div>' + pager
      : '<p class="bp-wz__empty">' + (nAct ? L.none_f + ' <button type="button" class="bp-wz__link" data-wz="clrall">' + L.clear_all + '</button>' : L.none) + '</p>';
    var n = sel(a, s.k).length, L2 = steps(a), i = L2.indexOf(s), last = i === L2.length - 1, tip = s.tip && s.tip[S.time] && a === 'skin' ? '<p class="bp-wz__note bp-wz__note--box">' + esc(s.tip[S.time]) + '</p>' : '';
    return '<div class="bp-wz__panel"><div class="bp-wz__ph"><b>' + esc(s.n) + (data.loading ? '' : ' · ' + plural(total0)) + '</b><small>' + esc(s.d) + '</small></div>' + tip + bar + act + fitBox + body +
      '<div class="bp-wz__foot"><small>' + (n ? plural(n) + ' ' + L.sel_more : L.pick1) + '</small>' + (n ? '<button type="button" class="bp-wz__btn" data-wz="next" data-s="' + s.k + '">' + (last ? L.done_b : L.next_s) + ' ' + ic('arr', 15) + '</button>' : (!last ? '<button type="button" class="bp-wz__link" data-wz="next" data-s="' + s.k + '">' + (s.opt ? L.skip : L.skip_req) + '</button>' : '')) + '</div></div>';
  }
  function timesHtml() {         // Skin: the Morning and Evening routines as two cards; the chosen one fills warm cream or night indigo
    var all = area('skin').steps, cnt = function (w) { var l = all.filter(function (x) { return !x.when || x.when === w; }), r = l.filter(function (x) { return !x.opt; }).length, o = l.length - r; return r + ' ' + L.steps + (o ? ' + ' + o + ' ' + (o === 1 ? L.opt.toLowerCase() : L.opt_n) : ''); };
    return '<div class="bp-wz__times" role="group" aria-label="' + esc(C.time_label || '') + '">' + [['am', L.t_am, L.t_am_x, 'sunrise'], ['pm', L.t_pm, L.t_pm_x, 'night']].map(function (x) {
      return '<button type="button" class="bp-wz__tm bp-wz__tm--' + x[0] + '" data-wz="time" data-t="' + x[0] + '" aria-pressed="' + (S.time === x[0]) + '"><span class="bp-wz__tma">' + TIC[x[3]] + '</span><b>' + x[1] + '</b><small>' + cnt(x[0]) + ' · ' + x[2] + '</small><span class="bp-wz__tmk">' + ic('check', 13) + '</span></button>'; }).join('') + '</div>';
  }
  function wizard(a) {
    var A = area(a), w = W(a), L2 = steps(a), T = req(a).length, n = done(a), ps = picks(a);
    if (!w.cur || !L2.some(function (s) { return s.k === w.cur; })) { var f = L2.filter(function (s) { return !has(a, s.k); })[0]; w.cur = (f || L2[0]).k; }
    var s = L2.filter(function (x) { return x.k === w.cur; })[0], i = L2.indexOf(s);
    var h = '<button type="button" class="bp-wz__back" data-wz="home">' + ic('back', 16) + L.back_r + '</button>' +       // the routine opens as its own view; back returns to the routine cards
      '<div class="bp-wz__hd"><span class="bp-wz__ti">' + ic(a, 20) + '</span><span class="bp-wz__tx"><b>' + esc(A.title) + '</b><small>' + esc(A.sub) + '</small></span></div>' + (a === 'skin' ? timesHtml() : '');
    var m = msg[a] || '';
    h += '<div class="bp-wz__prog"><div class="bp-wz__bar" role="progressbar" aria-valuemin="0" aria-valuemax="' + T + '" aria-valuenow="' + n + '" aria-label="' + esc(n + ' ' + L.of + ' ' + T + ' ' + L.steps + ' · ' + plural(ps.length) + ' · ' + money(total(ps))) + '"><i style="width:' + (n / T * 100) + '%"></i></div></div>';
    if (m === 'added') h += '<p class="bp-wz__msg" role="status">' + L.added + ' · <a href="' + esc(C.cart || base + 'cart') + '">' + L.view_cart + '</a></p>';
    if (m === 'err') h += '<p class="bp-wz__msg is-err" role="alert">' + L.err + '</p>';
    h += '<div class="bp-wz__stc"><b>' + L.step + ' ' + (i + 1) + ' ' + L.of + ' ' + L2.length + ' · ' + esc(s.n) + (s.opt ? ' <span class="bp-wz__opt">' + L.opt + '</span>' : '') + '</b></div>';       // filters sit right above the step title; steps move by the cards and Next step
    h += '<div class="bp-wz__slider"><button type="button" class="bp-wz__sa bp-wz__sa--l" data-sl="-1" aria-label="' + L.back_s + '" hidden>' + ic('l', 18) + '</button><div class="bp-wz__cards">' + L2.map(function (x, k) { return card(a, x, k, w.cur); }).join('') + '</div><button type="button" class="bp-wz__sa bp-wz__sa--r" data-sl="1" aria-label="' + L.more + '" hidden>' + ic('r', 18) + '</button><div class="bp-wz__dots" aria-hidden="true" hidden>' + L2.map(function () { return '<i></i>'; }).join('') + '</div></div>';
    h += panel(a, s);
    if (n === T) h += '<div class="bp-wz__done"><div><b>' + L.complete.replace('{a}', esc(A.word)) + '</b><small>' + plural(ps.length) + ' · ' + money(total(ps)) + ' · ' + L.every + '</small></div><div class="bp-wz__acts"><button type="button" class="bp-wz__btn bp-wz__btn--line" data-wz="reset">' + L.edit + '</button><button type="button" class="bp-wz__btn" data-wz="cart">' + L.add_all + ' ' + ic('arr', 16) + '</button></div></div>';
    return '<div class="bp-wz--' + a + '">' + h + '</div>';
  }
  /* Card slider: the scroller element is kept between renders (only its cards are swapped), so its scroll
     position never resets; it only scrolls, smoothly, when the current step's card is out of view. */
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function slider() {
    var sl = app.querySelector('.bp-wz__slider'); if (!sl) return;
    var c = sl.querySelector('.bp-wz__cards');
    c._up = function () {
      var pv = sl.querySelector('.bp-wz__sa--l'), nx = sl.querySelector('.bp-wz__sa--r'), dw = sl.querySelector('.bp-wz__dots'), dots = dw.querySelectorAll('i');
      var over = c.scrollWidth > c.clientWidth + 2;
      pv.hidden = !over || c.scrollLeft < 4; nx.hidden = !over || c.scrollLeft > c.scrollWidth - c.clientWidth - 4; dw.hidden = !over;
      var f = c.firstElementChild, w = f ? f.getBoundingClientRect().width + 10 : 1, vis = Math.max(1, Math.round(c.clientWidth / w)), st = Math.round(c.scrollLeft / w);
      for (var i = 0; i < dots.length; i++) dots[i].className = i >= st && i < st + vis ? 'is-on' : '';
    };
    if (!c._wz) { c._wz = 1; c.addEventListener('scroll', function () { c._up(); }, { passive: true }); }
    var on = c.querySelector('.is-on');
    if (on && lastCur[view] !== W(view).cur) {
      var l = on.offsetLeft - c.offsetLeft, r = l + on.offsetWidth;
      if (l < c.scrollLeft || r > c.scrollLeft + c.clientWidth) c.scrollTo({ left: Math.max(0, l - 12), behavior: reduce || lastCur[view] === undefined ? 'auto' : 'smooth' });
    }
    lastCur[view] = W(view).cur;
    c._up();
  }
  /* morph(o, n): bring the live node o in line with the freshly built n, keeping o (and its children) wherever the
     element type matches. Returns o, or n when o has to be swapped out. */
  function morph(o, n) {
    if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName) return n;
    if (o.nodeType !== 1) { if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue; return o; }
    if (o.isEqualNode(n)) return o;
    if (o.nodeName === 'IMG' && o.getAttribute('src') !== n.getAttribute('src')) return n;
    var sl = Array.prototype.slice, oc = sl.call(o.childNodes), ncs = sl.call(n.childNodes);
    ncs.forEach(function (c, i) { if (i >= oc.length) { o.appendChild(c); return; } var r = morph(oc[i], c); if (r !== oc[i]) o.replaceChild(r, oc[i]); });       // shared leading children are kept
    for (var k = oc.length - 1; k >= ncs.length; k--) o.removeChild(oc[k]);
    sl.call(o.attributes).forEach(function (a) { if (!n.hasAttribute(a.name)) o.removeAttribute(a.name); });
    sl.call(n.attributes).forEach(function (a) { if (o.getAttribute(a.name) !== a.value) o.setAttribute(a.name, a.value); });
    return o;
  }
  var FA = ['data-wz', 'data-s', 'data-h', 'data-k', 'data-n', 'data-t', 'data-a', 'data-sl'];
  function render() {
    var key = view ? view + ':' + (view === 'skin' ? S.time : '') : '', oldC = app.querySelector('.bp-wz__cards');
    var ae = document.activeElement, fsel = '';
    if (ae && ae !== app && app.contains(ae)) FA.forEach(function (n) { var v = ae.getAttribute(n); if (v != null) fsel += '[' + n + '="' + v.replace(/"/g, '\\"') + '"]'; });
    var tmp = document.createElement('div'); tmp.innerHTML = view ? wizard(view) : home();       // a routine replaces the cards; All routines brings them back
    var nc = tmp.querySelector('.bp-wz__cards');
    var A2 = Array.prototype.slice;
    if (oldC && nc && key && app.getAttribute('data-wz-k') === key && oldC.children.length === nc.children.length) {
      // Keep the scroller in the page (a detached element loses its scroll offset): swap its cards, then everything around it.
      // Only what changed is touched (morph), so finished steps don't replay their check animation and pictures don't reload.
      A2.call(nc.children).forEach(function (ch, i) { var o = oldC.children[i], r = morph(o, ch); if (r !== o) oldC.replaceChild(r, o); });
      var oSl = oldC.parentNode, oW = oSl.parentNode, nSl = nc.parentNode, nW = nSl.parentNode, used = [];
      var olds = A2.call(oW.children).filter(function (x) { return x !== oSl; });
      var want = A2.call(nW.children).map(function (x) {
        if (x === nSl) return oSl;
        var o = olds.filter(function (y) { return used.indexOf(y) < 0 && y.nodeName === x.nodeName && y.className === x.className; })[0];
        if (!o) return x;
        used.push(o); return morph(o, x);
      });
      want.forEach(function (x, i) { if (oW.children[i] !== x) oW.insertBefore(x, oW.children[i] || null); });       // kept nodes already in place are not moved (moving restarts animations)
      while (oW.children.length > want.length) oW.removeChild(oW.children[want.length]);
      oW.className = nW.className;
      var ot = app.querySelector('.bp-wz__tiles'), nt = tmp.querySelector('.bp-wz__tiles'); if (ot && nt) { var rt = morph(ot, nt); if (rt !== ot) ot.parentNode.replaceChild(rt, ot); }
    } else {
      while (app.firstChild) app.removeChild(app.firstChild);
      while (tmp.firstChild) app.appendChild(tmp.firstChild);
    }
    app.setAttribute('data-wz-k', key);
    if (fsel) { var f = app.querySelector(fsel); if (f) f.focus({ preventScroll: true }); }
    heroRender();
    slider();
    rowUp(); postUp();
    ovSync();
    if (swapT) { swapT = false; app.classList.add('is-swap'); setTimeout(function () { app.classList.remove('is-swap'); }, 800); }      // steps slide in when morning / evening changes
  }
  function top() { var r = root.getBoundingClientRect(); if (r.top < 0 || r.top > window.innerHeight * .5) root.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
  /* Add all to cart, the same way the shop's Add to cart works: product pictures fly to the cart icon, and the theme's
     cart event (CartLinesUpdateEvent from @shopify/events) updates the cart count and drawer straight away. */
  function fly(ps) {
    var icon = document.querySelector('.header-actions__cart-icon'); if (!icon || !customElements.get('fly-to-cart') || reduce) return;
    ps.slice(0, 4).forEach(function (p, i) {
      setTimeout(function () {
        var th = app.querySelector('.bp-wz__pc[data-h="' + p.h + '"] img') || app.querySelector('.bp-wz__card .bp-wz__th img[src*="' + (p.img || '').split('?')[0].split('/').pop() + '"]') || app.querySelector('[data-wz="cart"]');
        if (!th) return;
        var f = document.createElement('fly-to-cart');
        f.classList.add('fly-to-cart--main'); f.style.setProperty('background-image', 'url(' + img(p.img, 200) + ')'); f.style.setProperty('--start-opacity', '0');
        f.source = th; f.destination = icon; document.body.appendChild(f);
      }, i * 140);
    });
  }
  /* The theme's cart events module, loaded through a small module script: Shopify's asset minifier rewrites import()
     in this file, so it can't be imported here directly. Loaded once, early, so it's ready by the time Add all is pressed. */
  var evP = null;
  function shopEvents() {
    if (window.BPShopEvents) return Promise.resolve(window.BPShopEvents);
    if (!evP) evP = new Promise(function (res) {
      document.addEventListener('bp:shop-events', function () { res(window.BPShopEvents || null); }, { once: true });
      setTimeout(function () { res(window.BPShopEvents || null); }, 4000);
      var m = document.createElement('script'); m.type = 'module';
      m.textContent = "import * as E from '@shopify/events'; window.BPShopEvents = E; document.dispatchEvent(new CustomEvent('bp:shop-events'));";
      document.head.appendChild(m);
    });
    return evP;
  }
  function cart(a) {
    var ps = picks(a); if (!ps.length) return;
    msg[a] = 'adding'; render(); fly(ps);
    var secs = [].map.call(document.querySelectorAll('cart-items-component'), function (c) { return c.dataset.sectionId; }).filter(Boolean).join(',');
    var lines = ps.map(function (p) { return { id: p.id, quantity: 1 }; });
    var evs = shopEvents();
    function cartJson() { var ci = document.querySelector('cart-items-component'); return ci && ci.fetchCartData ? ci.fetchCartData() : fetch(base + 'cart.js', { credentials: 'same-origin', headers: { Accept: 'application/json' } }).then(function (r) { return r.json(); }); }
    evs.then(function (E) {
      var d = E && E.CartLinesUpdateEvent && E.CartLinesUpdateEvent.createPromise ? E.CartLinesUpdateEvent.createPromise() : null;
      if (d) document.dispatchEvent(new E.CartLinesUpdateEvent({ action: 'add', context: 'product', lines: lines.map(function (l) { return { merchandiseId: String(l.id), quantity: 1 }; }), promise: d.promise }));
      return fetch(base + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, credentials: 'same-origin', body: JSON.stringify({ items: lines, sections: secs }) })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok && !j.status, j: j }; }); })
        .then(function (res) {
          return cartJson().then(function (c) {
            if (d) d.resolve({ cart: E.CartLinesUpdateEvent.createCartFromAjaxResponse(c), detail: { items: c.items, source: 'product-form-component', sourceId: 'bp-wizard', itemCount: lines.length, sections: res.j.sections, didError: !res.ok } });
            if (!res.ok) throw 0;
            msg[a] = 'added'; render(); document.dispatchEvent(new CustomEvent('cart:update', { bubbles: true }));
          });
        })
        .catch(function (e) { if (d) d.reject(e || new Error('add failed')); msg[a] = 'err'; render(); });
    });
  }
  function togglePick(a, s, h) {
    var w = W(a), data = stepProducts(a, steps(a).filter(function (x) { return x.k === s; })[0]);
    var p = data.list.filter(function (x) { return x.h === h; })[0], cur = sel(a, s).slice(), k = -1;
    cur.forEach(function (x, j) { if (x.h === h) k = j; });
    if (k > -1) cur.splice(k, 1); else if (p) cur.push({ h: p.h, id: p.id, t: p.t, b: p.b, img: p.img, pr: p.pr });
    w.sel[s] = cur;
  }
  app.addEventListener('click', function (e) {
    var pa = e.target.closest('[data-wzpa]');
    if (pa) { var pr = app.querySelector('[data-wzp]'); if (pr) pr.scrollBy({ left: +pa.getAttribute('data-wzpa') * pr.clientWidth, behavior: reduce ? 'auto' : 'smooth' }); return; }
    var rb = e.target.closest('[data-rs]');
    if (rb) { var rw = app.querySelector('.bp-wz__row'); if (rw) rw.scrollBy({ left: +rb.getAttribute('data-rs') * rw.clientWidth * .8, behavior: reduce ? 'auto' : 'smooth' }); return; }
    var sb = e.target.closest('[data-sl]');
    if (sb) { var c = app.querySelector('.bp-wz__cards'); c.scrollBy({ left: +sb.getAttribute('data-sl') * c.clientWidth * .8, behavior: 'smooth' }); return; }
    var b = e.target.closest('[data-wz]'); if (!b || b.disabled) return;
    var act = b.getAttribute('data-wz'), a = view, s = b.getAttribute('data-s'), w = a ? W(a) : null;
    if (a) msg[a] = msg[a] === 'adding' ? 'adding' : '';
    if (act === 'ql') { qlOpen(a, s, b.getAttribute('data-h')); return; }
    if (act === 'cmpsel') { if (sel(a, s).length < 2) { msgCmp(b); return; } cmpK = a + ':' + s; cmpOpen = true; ovFocus = '.bp-wz__cmp [data-q="cmpclose"]'; ovSync(); return; }
    if (act === 'open') { view = b.getAttribute('data-a'); render(); top(); var bk = app.querySelector('.bp-wz__back'); if (bk) bk.focus({ preventScroll: true }); return; }
    if (act === 'home') { var was = view; view = null; render(); top(); var tl = was && app.querySelector('.bp-wz__tile[data-a="' + was + '"]'); if (tl) tl.focus({ preventScroll: true }); return; }
    if (act !== 'tk' && act !== 'nk' && act !== 'clr' && act !== 'pop') pop = null;
    if (act === 'go') { if (s) w.cur = s; }
    else if (act === 'pop') { pop = pop === b.getAttribute('data-k') ? null : b.getAttribute('data-k'); popNew = !!pop; render(); popNew = false; if (pop) { var o = app.querySelector('.bp-wz__pop [role="checkbox"]'); if (o) o.focus({ preventScroll: true }); } else { var pb = app.querySelector('.bp-wz__fp[data-k="' + b.getAttribute('data-k') + '"]'); if (pb) pb.focus({ preventScroll: true }); } return; }
    else if (act === 'tk' || act === 'nk') { var v = b.getAttribute('data-n'), cs = act === 'tk' ? (w.ks[w.cur] || []) : S.needs, j = cs.indexOf(v); cs = j > -1 ? cs.filter(function (x) { return x !== v; }) : cs.concat(v); if (act === 'tk') w.ks[w.cur] = cs; else S.needs = cs; }
    else if (act === 'clr') { if (b.getAttribute('data-k') === 'type') w.ks[w.cur] = []; else S.needs = []; }
    else if (act === 'lay') { var was = S.wv; S.wv = b.getAttribute('data-k'); save(); render(); if (b.classList.contains('bp-wz__all') || was !== S.wv) { var gp = app.querySelector('.bp-wz__lay [aria-pressed="true"]'); if (gp) gp.focus({ preventScroll: true }); } return; }
    else if (act === 'clrall') { S.fit = false; S.needs = []; w.ks[w.cur] = []; pop = null; }
    else if (act === 'pg') { w.pg = w.pg || {}; w.pg[s + b.getAttribute('data-k')] = +b.getAttribute('data-p'); save(); render(); var pn = app.querySelector('.bp-wz__panel'); if (pn && pn.getBoundingClientRect().top < 0) pn.scrollIntoView({ block: 'start', behavior: reduce ? 'auto' : 'smooth' }); return; }
    else if (act === 'fit') { S.fit = !S.fit; if (S.fit) profileLoad(); }
    else if (act === 'time') { if (S.time !== b.getAttribute('data-t')) swapT = true; S.time = b.getAttribute('data-t'); }
    else if (act === 'pick') { togglePick(a, s, b.getAttribute('data-h')); }
    else if (act === 'next') {
      var L2 = steps(a), i = L2.map(function (x) { return x.k; }).indexOf(s);
      var nx = L2.slice(i + 1).filter(function (x) { return !has(a, x.k); })[0] || L2.slice(0, i).filter(function (x) { return !x.opt && !has(a, x.k); })[0];
      if (nx) w.cur = nx.k; else if (i < L2.length - 1) w.cur = L2[i + 1].k;
      save(); render();
      if (!nx && done(a) === req(a).length) { var d = app.querySelector('.bp-wz__done'); if (d) d.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
      else { var st = app.querySelector('.bp-wz__stc'); if (st && st.getBoundingClientRect().top < 0) st.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
      return;
    }
    else if (act === 'reset') { S.A[a] = { sel: {}, cur: null, kind: {}, ks: {} }; }
    else if (act === 'cart') { cart(a); return; }
    save(); render();
  });
  document.addEventListener('click', function (e) { if (pop && e.target.isConnected && !e.target.closest('.bp-wz__dd')) { pop = null; render(); } });
  app.addEventListener('keydown', function (e) { if (e.key === 'Escape' && pop) { var k = pop; pop = null; render(); var pb = app.querySelector('.bp-wz__fp[data-k="' + k + '"]'); if (pb) pb.focus(); } });
  function heroRender() { if (hero) hero.innerHTML = AREAS.map(function (A) { return tile(A.k); }).join(''); }
  if (hero) hero.addEventListener('click', function (e) {        // a hero card opens its routine in the section below
    var b = e.target.closest('[data-wz="open"]'); if (!b) return;
    e.preventDefault(); view = b.getAttribute('data-a'); render();
    (document.getElementById('bp-routine') || root).scrollIntoView({ block: 'start', behavior: reduce ? 'auto' : 'smooth' });
  });
  /* ---------- Quick look and Compare ----------
     Quick look: the eye on a product picture opens a side panel (a bottom sheet on phones) with pictures, fit for the
     beauty profile, price per 100 ml, and tabs for overview, ingredients and how to use, read from the product
     description. Arrows walk through the step's products; "Add to {step}" picks without closing.
     Compare: the Compare pill in the filter row sets the products picked in the step side by side. Both live in one overlay layer
     outside the wizard (so re-rendering the wizard never closes them) and share the wizard's pick logic. */
  var qlLists = {}, ql = null, cmpK = '', cmpOpen = false, ovHtml = '', ovFocus = '';
  var ov = document.createElement('div'); ov.className = 'bp-wz bp-wz-ov'; document.body.appendChild(ov);
  var ACT = [['Heartleaf', 'Heartleaf', /houttuynia/], ['Centella', 'Centella', /centella/], ['Madecassoside', 'Madecassoside', /madecass/], ['Hyaluronic acid', 'Ácido hialurónico', /hyaluron/], ['Niacinamide', 'Niacinamida', /niacinamide/], ['Ceramides', 'Ceramidas', /ceramide/], ['Panthenol', 'Pantenol', /panthenol/], ['Glutathione', 'Glutatión', /glutathione/], ['Azelaic acid', 'Ácido azelaico', /azelaic/], ['Vitamin C', 'Vitamina C', /ascorb/], ['Retinol', 'Retinol', /retin/], ['Peptides', 'Péptidos', /peptide/], ['Snail mucin', 'Baba de caracol', /snail/], ['Propolis', 'Propóleo', /propolis/], ['Rice', 'Arroz', /oryza sativa/], ['Green tea', 'Té verde', /camellia sinensis/], ['Mugwort', 'Artemisa', /artemisia/], ['Tea tree', 'Árbol de té', /melaleuca/], ['Salicylic acid', 'Ácido salicílico', /salicylic/], ['Glycolic acid', 'Ácido glicólico', /glycolic/], ['Allantoin', 'Alantoína', /allantoin/], ['Beta-glucan', 'Betaglucano', /glucan/], ['Tranexamic acid', 'Ácido tranexámico', /tranexamic/], ['Zinc oxide', 'Óxido de zinc', /zinc oxide/], ['Squalane', 'Escualano', /squalane/]];
  function fmt(s, o) { for (var k in o) s = s.split('{' + k + '}').join(o[k]); return s; }
  function info(p) {        // description, how to use and full ingredients, read from the product description's sections
    if (p._x) return p._x;
    var raw = String(p.body || '').replace(/<(br|\/p|\/div|\/li|\/h[1-6]|\/tr|\/td|\/ul|\/ol|\/section)[^>]*>/gi, '\n').replace(/<[^>]+>/g, ' ');
    var ta = document.createElement('textarea'); ta.innerHTML = raw; raw = ta.value;
    var lines = raw.split('\n').map(function (x) { return x.replace(/[\s\u200b]+/g, ' ').trim(); }).filter(Boolean), sec = { _: [] }, cur = '_';
    lines.forEach(function (l) {
      var k = /^(description|details|key points|descripci[oó]n|detalles)$/i.test(l) ? 'desc' : /^(how to use|directions|modo de uso|c[oó]mo usar)$/i.test(l) ? 'how' : /^(full ingredients|ingredientes completos)$/i.test(l) ? 'ingf' : /^(ingredients|ingredientes)$/i.test(l) ? 'ing' : /^(cautions?|precautions?|precauci[oó]n(es)?|warning)$/i.test(l) ? 'cau' : '';
      if (k) { cur = k; sec[k] = sec[k] || []; return; }
      (sec[cur] = sec[cur] || []).push(l);
    });
    var desc = (sec.desc && sec.desc.length ? sec.desc : sec._).join(' ').replace(/^["“]|["”]$/g, '').replace(/^\d+\.\s*/, '');
    var sn = desc.match(/[^.!]+[.!]*\s*/g) || [], d2 = '';
    for (var i = 0; i < sn.length && (d2 + sn[i]).length < 340; i++) d2 += sn[i];
    d2 = d2.trim();
    var okI = function (x) { return x.length > 20 && x.split(',').length > 3; }, i1 = (sec.ingf || []).join(', '), i2 = (sec.ing || []).join(', ');
    var ing = (okI(i1) ? i1 : okI(i2) ? i2 : '').replace(/^["“]|["”]$/g, '');       // the full list when it has one, else the plain ingredients section
    var low = ing.toLowerCase(), m = /(\d+(?:\.\d+)?)\s*(ml|g)\b/i.exec(p.t);
    p._x = { desc: d2 || desc.slice(0, 320), how: (sec.how || []).join(' ').slice(0, 420), ing: ing, n: ing ? ing.split(/,\s*/).length : 0,
      acts: ACT.filter(function (x) { return x[2].test(low); }).slice(0, 6), size: m ? m[1] + ' ' + m[2].toLowerCase() : '', ml: m && /ml/i.test(m[2]) ? Number(m[1]) : 0 };
    return p._x;
  }
  function fitInfo(p) {
    if (!pfFilled()) return { k: 'none' };
    if (!PFready) { profileLoad(); return { k: 'wait' }; }
    var e; try { e = BPProfile.evaluate(p.h); } catch (x) {}
    if (!e) return { k: 'neutral', why: [] };
    if (e.alerts && e.alerts.length) { var ii = []; e.alerts.forEach(function (x) { (x.ing || []).forEach(function (n) { if (ii.indexOf(n) < 0) ii.push(n); }); }); return { k: 'warn', ing: ii }; }
    if (e.level === 'great' || e.level === 'good') return { k: 'ok', why: e.reasons || [] };
    if (e.level === 'unverified') return { k: 'unk' };
    return { k: 'neutral', why: e.reasons || [] };
  }
  function fitBox(p) {
    var f = fitInfo(p);
    if (f.k === 'warn') return '<div class="bp-wz__fb is-w"><b>' + L.fit_w + '</b><span>' + esc(fmt(L.fit_w_x, { i: f.ing.slice(0, 4).join(', ') })) + '</span></div>';
    if (f.k === 'ok') return '<div class="bp-wz__fb"><b>' + L.fit_ok + '</b><span>' + esc((f.why.length ? f.why.slice(0, 3).join(' · ') + '. ' : '') + L.no_avoid) + '</span></div>';
    if (f.k === 'none') return '<div class="bp-wz__fb is-n"><b>' + L.fit_none + '</b><span>' + L.fit_none_x + ' <a href="' + esc(C.profile || base + 'pages/my-beauty-profile') + '">' + L.fit_go + '</a></span></div>';
    if (f.k === 'unk') return '<div class="bp-wz__fb is-n"><span>' + L.fit_unk + '</span></div>';
    if (f.k === 'wait') return '';
    return '<div class="bp-wz__fb is-n"><b>' + L.fit_n + '</b><span>' + esc((f.why.length ? f.why.slice(0, 2).join(' · ') + '. ' : '') + L.no_avoid) + '</span></div>';
  }
  function fitShort(p) { var f = fitInfo(p); return f.k === 'warn' ? '<span class="bp-wz__w">' + esc(fmt(L.contains, { i: f.ing.slice(0, 2).join(', ') })) + '</span>' : f.k === 'ok' ? '<span class="bp-wz__g">' + L.good + '</span>' : f.k === 'none' || f.k === 'wait' ? '—' : L.neutral; }
  function per100(p) { var x = info(p); return x.ml ? money(p.pr / x.ml * 100) : ''; }
  function stepOf(a, sk) { return area(a).steps.filter(function (x) { return x.k === sk; })[0]; }
  function whenTxt(a, sk) { var st = stepOf(a, sk); return a === 'skin' && st ? L['w_' + (st.when || 'both')] : ''; }
  function chips(p, warn) { var x = info(p); return x.acts.map(function (k) { var w = warn && warn.some(function (n) { return k[2].test(String(n).toLowerCase()); }); return '<span class="bp-wz__kc' + (w ? ' is-w' : '') + '">' + esc(es ? k[1] : k[0]) + '</span>'; }).join(''); }
  function ingList(p, warn) {
    return info(p).ing.split(/,\s*/).map(function (n) { var l = n.toLowerCase(), w = (warn || []).some(function (x) { return l.indexOf(String(x).toLowerCase()) > -1; }), k = !w && ACT.some(function (a2) { return a2[2].test(l); }); return w ? '<mark class="is-w">' + esc(n) + '</mark>' : k ? '<mark>' + esc(n) + '</mark>' : esc(n); }).join(', ');
  }
  function addBtn(a, sk, h) { var on = sel(a, sk).some(function (x) { return x.h === h; }), nm = (stepOf(a, sk) || {}).n || ''; return '<button type="button" class="bp-wz__btn bp-wz__qadd' + (on ? ' is-on' : '') + '" data-q="pick" data-h="' + esc(h) + '" aria-pressed="' + on + '">' + (on ? ic('check', 15) + esc(fmt(L.added_to, { s: nm })) : ic('plus', 15) + esc(fmt(L.add_to, { s: nm }))) + '</button>'; }
  function qlProduct() { if (!ql) return null; var L2 = qlLists[ql.a + ':' + ql.sk] || []; ql.list = L2.length ? L2 : ql.list || []; var i = -1; ql.list.forEach(function (x, j) { if (x.h === ql.h) i = j; }); if (i < 0) { var st = stepOf(ql.a, ql.sk), d = st ? stepProducts(ql.a, st).list : []; d.forEach(function (x) { if (x.h === ql.h) { ql.list = [x].concat(ql.list); i = 0; } }); } ql.i = i; return i > -1 ? ql.list[i] : null; }
  function qlHtml() {
    var p = qlProduct(); if (!p) return '';
    var x = info(p), f = fitInfo(p), warn = f.k === 'warn' ? f.ing : [], n = ql.list.length, wt = whenTxt(ql.a, ql.sk), tab = ql.tab;
    var facts = '<div class="bp-wz__facts"><div><b>' + money(p.pr) + '</b>' + esc(x.size) + '</div>' + (x.ml ? '<div><b>' + per100(p) + '</b>' + L.per100 + '</div>' : '') + (wt ? '<div><b>' + wt + '</b>' + (x.n ? fmt(L.n_ing, { n: x.n }) : '') + '</div>' : x.n ? '<div><b>' + x.n + '</b>' + L.t_ing.toLowerCase() + '</div>' : '') + '</div>';
    var body = tab === 'ing' ? (x.acts.length ? '<div class="bp-wz__qs"><h4>' + L.key_i + '</h4><div class="bp-wz__kcs">' + chips(p, warn) + '</div></div>' : '') + (x.ing ? '<div class="bp-wz__qs"><h4>' + fmt(L.full_l, { n: x.n }) + '</h4><p class="bp-wz__ingl">' + ingList(p, warn) + '</p></div>' : '<p class="bp-wz__qp">' + L.fit_unk + '</p>')
      : tab === 'how' ? '<div class="bp-wz__qs"><p class="bp-wz__qp">' + esc(x.how || L.no_how) + '</p>' + (wt ? '<div class="bp-wz__kcs"><span class="bp-wz__kc is-n">' + wt + '</span></div>' : '') + '</div>'
      : '<div class="bp-wz__qs"><p class="bp-wz__qp">' + esc(x.desc) + '</p></div>' + (x.acts.length ? '<div class="bp-wz__qs"><h4>' + L.key_i + '</h4><div class="bp-wz__kcs">' + chips(p, warn) + '</div></div>' : '');
    var gi = Math.min(ql.img || 0, p.imgs.length - 1);
    return '<div class="bp-wz__scr" data-q="close"></div><div class="bp-wz__ql" role="dialog" aria-modal="true" aria-labelledby="bp-wz-qlt"><div class="bp-wz__qh"><span class="bp-wz__br">' + esc(p.b) + '</span><span class="bp-wz__qn">' + (n > 1 ? '<small>' + fmt(L.ql_of, { i: ql.i + 1, n: n }) + '</small><button type="button" class="bp-wz__icb" data-q="step" data-v="-1"' + (ql.i ? '' : ' disabled') + ' aria-label="' + L.prev_p + '">' + ic('l', 16) + '</button><button type="button" class="bp-wz__icb" data-q="step" data-v="1"' + (ql.i < n - 1 ? '' : ' disabled') + ' aria-label="' + L.next_p + '">' + ic('r', 16) + '</button>' : '') + '<button type="button" class="bp-wz__icb" data-q="close" aria-label="' + L.all_r + '">' + ic('x', 16) + '</button></span></div>' +
      '<div class="bp-wz__qb"><h3 id="bp-wz-qlt">' + esc(p.t) + '</h3><div class="bp-wz__gal"><div class="bp-wz__gm"><img src="' + esc(img(p.imgs[gi] || p.img, 700)) + '" alt="' + esc(p.b + ' ' + p.t) + '"></div>' + (p.imgs.length > 1 ? '<div class="bp-wz__gt">' + p.imgs.map(function (u, k) { return '<button type="button" data-q="img" data-v="' + k + '" aria-pressed="' + (k === gi) + '" aria-label="' + fmt(L.pic, { n: k + 1 }) + '"><img src="' + esc(img(u, 120)) + '" alt="" loading="lazy"></button>'; }).join('') + '</div>' : '') + '</div>' +
      fitBox(p) + facts + '<div class="bp-wz__qtabs" role="group">' + [['ov', L.t_ov], ['ing', L.t_ing], ['how', L.t_how]].map(function (t2) { return '<button type="button" data-q="tab" data-v="' + t2[0] + '" aria-pressed="' + (tab === t2[0]) + '">' + t2[1] + '</button>'; }).join('') + '</div>' + body + '</div>' +
      '<div class="bp-wz__qf">' + addBtn(ql.a, ql.sk, p.h) + '<a class="bp-wz__qlink" href="' + esc(base + 'products/' + p.h) + '">' + L.page + ' ' + ic('ext', 13) + '</a></div></div>';
  }
  function msgCmp(b) {       // the Compare pill is inactive until 2 products are picked: say so beside it, briefly
    var t = app.querySelector('.bp-wz__cmphint'); if (t) t.remove();
    t = document.createElement('span'); t.className = 'bp-wz__cmphint'; t.setAttribute('role', 'status'); t.textContent = L.cmp_hint;
    b.parentNode.insertBefore(t, b.nextSibling); setTimeout(function () { if (t.parentNode) t.remove(); }, 2600);
  }
  function cmpProducts() {       // the products picked in this step, with their full data when the step's list has it
    var pr = cmpK.split(':'), st = stepOf(pr[0], pr[1]), d = st ? stepProducts(pr[0], st).list : [];
    return sel(pr[0], pr[1]).map(function (x) { return d.filter(function (y) { return y.h === x.h; })[0] || { h: x.h, t: x.t, b: x.b, img: x.img, pr: x.pr, imgs: [x.img], body: '' }; });
  }
  function cmpHtml() {
    if (!cmpOpen) return '';
    var ps = cmpProducts(), pr = cmpK.split(':'); if (ps.length < 1) { cmpOpen = false; return ''; }
    var pv = ps.map(function (p) { var x = info(p); return x.ml ? p.pr / x.ml : Infinity; }), best = Math.min.apply(null, pv);
    var rows = [['', function (p) { return '<span class="bp-wz__ci"><img src="' + esc(img(p.img, 200)) + '" alt=""></span><span class="bp-wz__br">' + esc(p.b) + '</span><b class="bp-wz__cn">' + esc(p.t) + '</b>'; }],
      [L.price, function (p) { return '<b>' + money(p.pr) + '</b> · ' + esc(info(p).size); }],
      [L.per100, function (p, k) { return per100(p) ? '<span class="' + (pv[k] === best && ps.length > 1 ? 'bp-wz__g' : '') + '">' + per100(p) + (pv[k] === best && isFinite(best) ? ' · ' + L.best : '') + '</span>' : '—'; }],
      pfFilled() ? [L.for_you, function (p) { return fitShort(p); }] : null,
      [L.key_i, function (p) { var f = fitInfo(p); return '<div class="bp-wz__kcs">' + (chips(p, f.k === 'warn' ? f.ing : []) || '—') + '</div>'; }],
      [L.t_how, function (p) { var hw = info(p).how; return esc(hw ? hw.slice(0, 150) + (hw.length > 150 ? '…' : '') : '—'); }],
      ['', function (p) { return addBtn(pr[0], pr[1], p.h) + '<button type="button" class="bp-wz__link bp-wz__cql" data-q="cmpql" data-h="' + esc(p.h) + '">' + L.ql + '</button>'; }]];
    return '<div class="bp-wz__scr" data-q="cmpclose"></div><div class="bp-wz__cmp" role="dialog" aria-modal="true" aria-labelledby="bp-wz-cmpt"><div class="bp-wz__qh"><b id="bp-wz-cmpt">' + fmt(L.cmp_t, { n: ps.length }) + '</b><button type="button" class="bp-wz__icb" data-q="cmpclose" aria-label="' + L.all_r + '">' + ic('x', 16) + '</button></div><div class="bp-wz__qb"><div class="bp-wz__cscr"><table class="bp-wz__ctab" style="--n:' + ps.length + '">' +
      rows.filter(Boolean).map(function (r) { return '<tr><th scope="row">' + r[0] + '</th>' + ps.map(function (p, k) { return '<td>' + r[1](p, k) + '</td>'; }).join('') + '</tr>'; }).join('') + '</table></div></div></div>';
  }
  function ovSync() {
    var h = (ql ? qlHtml() : '') + cmpHtml();
    if (h === ovHtml) return;
    var qb = ov.querySelector('.bp-wz__qb'), y = qb ? qb.scrollTop : 0, keep = ql && ov.getAttribute('data-h') === (ql && ql.h) && !ql.reset;
    // update only what changed (morph): the open panel and its backdrop stay, so they don't replay their opening animation and pictures don't reload
    var tmp = ov.cloneNode(false); tmp.innerHTML = h; ovHtml = h;
    var sig = function (x) { return Array.prototype.map.call(x.children, function (c) { return c.className; }).join(' '); };
    if (sig(ov) !== sig(tmp)) { ov.innerHTML = ''; while (tmp.firstChild) ov.appendChild(tmp.firstChild); } else morph(ov, tmp);       // a panel that opens or closes animates; one already open is updated in place
    ov.setAttribute('data-h', ql ? ql.h : '');
    if (ql) ql.reset = false;
    var nq = ov.querySelector('.bp-wz__qb'); if (nq) nq.scrollTop = keep ? y : 0;
    document.documentElement.classList.toggle('bp-wz-lock', !!(ql || cmpOpen));
    if (ovFocus) { var f = ov.querySelector(ovFocus); if (f) f.focus({ preventScroll: true }); ovFocus = ''; }
  }
  function backTo(h, wz) { var t = app.querySelector('[data-wz="' + wz + '"][data-h="' + (window.CSS && CSS.escape ? CSS.escape(h) : h) + '"]'); if (t) t.focus({ preventScroll: true }); }
  function qlOpen(a, sk, h) { ql = { a: a, sk: sk, h: h, tab: 'ov', img: 0, reset: true, from: h }; ovFocus = '[data-q="close"].bp-wz__icb'; ovSync(); }
  function qlClose() { var h = ql && ql.from; ql = null; ovSync(); if (h) backTo(h, 'ql'); }
  ov.addEventListener('click', function (e) {
    var b = e.target.closest('[data-q]'); if (!b || b.disabled) return;
    var q = b.getAttribute('data-q'), v = b.getAttribute('data-v');
    if (q === 'close') return qlClose();
    if (q === 'step' && ql) { var nx = ql.list[ql.i + Number(v)]; if (nx) { ql.h = nx.h; ql.img = 0; ql.reset = true; ovFocus = '[data-q="step"][data-v="' + v + '"]'; } }
    else if (q === 'tab' && ql) { ql.tab = v; ovFocus = '[data-q="tab"][data-v="' + v + '"]'; }
    else if (q === 'img' && ql) { ql.img = Number(v); ovFocus = '[data-q="img"][data-v="' + v + '"]'; }
    else if (q === 'pick') { var pr = ql ? [ql.a, ql.sk] : cmpK.split(':'); togglePick(pr[0], pr[1], b.getAttribute('data-h')); save(); ovFocus = '[data-q="pick"][data-h="' + b.getAttribute('data-h') + '"]'; render(); }
    else if (q === 'cmpopen') { cmpOpen = true; ovFocus = '.bp-wz__cmp [data-q="cmpclose"]'; }
    else if (q === 'cmpclose') { cmpOpen = false; ovSync(); var t = app.querySelector('.bp-wz__cmpbtn'); if (t) t.focus({ preventScroll: true }); return; }
    else if (q === 'cmpql') { var c2 = cmpK.split(':'); cmpOpen = false; qlOpen(c2[0], c2[1], b.getAttribute('data-h')); return; }
    ovSync();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && (ql || cmpOpen)) { if (ql) qlClose(); else { cmpOpen = false; ovSync(); var t = app.querySelector('.bp-wz__cmpbtn'); if (t) t.focus({ preventScroll: true }); } }
    else if (ql && (e.key === 'ArrowRight' || e.key === 'ArrowLeft') && !/INPUT|TEXTAREA/.test((e.target || {}).tagName || '')) { var nx = ql.list[ql.i + (e.key === 'ArrowRight' ? 1 : -1)]; if (nx) { ql.h = nx.h; ql.img = 0; ql.reset = true; ovSync(); } }
    else if (e.key === 'Tab' && (ql || cmpOpen)) {        // keep keyboard focus inside the open panel
      var dlg = ov.querySelector('.bp-wz__ql, .bp-wz__cmp'); if (!dlg) return;
      var fs = [].filter.call(dlg.querySelectorAll('button:not([disabled]), a[href]'), function (x) { return x.offsetParent !== null; }); if (!fs.length) return;
      if (e.shiftKey && document.activeElement === fs[0]) { e.preventDefault(); fs[fs.length - 1].focus(); } else if (!e.shiftKey && document.activeElement === fs[fs.length - 1]) { e.preventDefault(); fs[0].focus(); }
    }
  });
  profileLoad();
  render();
  shopEvents();
})();
