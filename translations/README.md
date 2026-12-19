# Spanish names (translations/)

Shopify's Translate & Adapt app translates the store into Spanish. It also translates names that must not change
and gets some menu names wrong. `keep_names.py` puts them right and is run by the nightly sync.

- Product names stay as the brand wrote them: the Spanish title of every product is removed (the Spanish
  description stays).
- Brand names stay as they are: the Spanish title of every brand collection in `about/brands.json` is removed.
- Menu links and collections whose English name is in `names_es.json` get the Spanish name written there.
  To change a Spanish menu or collection name, edit `names_es.json` (English name -> Spanish name).

Run: `python3 translations/keep_names.py` reports; add `--write` to apply. Safe to repeat.
It needs the app scopes `read_translations` and `write_translations` (added 30 Nov 2026).

## Store data values in Spanish (`data_values.py`, `data_values_es.json`)

The names that come from the store's data (skin concerns, skin types, beauty goals, ingredient groups, product types,
routine steps, makeup / hair / body options, key ingredients) are English in Shopify. `data_values_es.json` holds one
Spanish name for each (English -> Spanish). To change a Spanish name, edit it there, then run all three:

- `python3 translations/data_values.py metafields [--dry-run]`: writes the Spanish translation of the beauty.* filter
  metafields on every product (product type, routine step, finish, hair/body focus, key ingredients, base shade),
  replacing Shopify's automatic ones, which were wrong in places (Primer -> "Primero", Mist -> "Niebla") and split one
  value into several filter entries (Mugwort -> "Artemisa", "Hierba mora"...). Only differences are written. Nightly.
- `python3 translations/data_values.py shopify`: Spanish names and descriptions of the skin_concern, skin_type and beauty_choice (hair, body, makeup)
  metaobjects (the "Problema de la piel" and "Tipo de piel" filters). Their definitions are translatable since 1 Dec 2026.
- `python3 translations/data_values.py snippet`: rebuilds `snippets/bp-value-es.liquid` in a clone of koreancare-theme
  (KC_THEME_DIR, default ../koreancare-theme); commit it there. The profile page, fit reasons and filters use it.
  `shopify_es` in the JSON lists Shopify's automatic Spanish names, so the theme can show ours until the nightly run fixes them.

## Ingredient names in Spanish (`ingredient_names.py`, `ingredient_names_es.json`)

The INCI name is the official name of a cosmetic ingredient in the EU and Latin America and is never translated, so
it stays everywhere; product ingredient lists keep it, as on the label. `ingredient_names_es.json` adds the Spanish
common name (Glycerin -> Glicerina, Camellia Sinensis Leaf Extract -> Extracto de hoja de té verde). An empty value means
there is no established Spanish name (copolymers, most colour codes, names identical in Spanish): only the INCI name shows.

- `python3 translations/ingredient_names.py shopify [--dry-run]`: writes the ingredient field `name_es` (only differences).
- `python3 translations/ingredient_names.py asset`: rebuilds koreancare-theme `assets/bp-ingredients-index-es.json`
  (handle -> Spanish name) for the A–Z page; commit it there.
- `python3 translations/ingredient_names.py missing`: active ingredients that have no entry yet (new ones from the sync).

On /es the A–Z page shows, sorts and groups by the Spanish name with the INCI name under it, and search finds either;
the ingredient page heading is the Spanish name, with the INCI name in the facts below it.
2,758 of 3,122 names were written on 1 Dec 2026.

## Claude retranslation of Translate & Adapt content (1 Dec 2026)

- `STYLE_ES.md`: voice, Latin American vocabulary and the fixed glossary for all Spanish on the store.
- `claude_es/*.json`: what Claude translated from English (templates and pages `a`, collections/menus/shipping/filters
  `b`, policies and packing slip `c`, theme interface `d` (also in koreancare-theme locales/es.json), AI product
  descriptions `e`, variant quantity words `optval`). Re-apply with `apply.py`.
- `remove_technical.py`: removes Spanish translations of technical metafields (status codes, hashes, brands, pack data);
  machine translations of these broke theme logic. Variant (shade) names keep the brand's wording (`remove.py`).
- `dump.py` exports content of a resource type for review; `apply.py` registers translations.
- Not yet retranslated: product descriptions (body_html, 3,333 products) and Shopify notification emails.

## Seoul & Soul in Spanish (`seoul_es.py`, `seoul_es.json`)
The page's content is one JSON shop metafield (bp_seoul.content, from seoul-soul/build_content.py). `seoul_es.json`
holds the Spanish of every text (by JSON path, and by English text as a fallback); `seoul_es.py` registers the Spanish
translation of the metafield. Run it after build_content.py; new English texts stay English and are reported.
