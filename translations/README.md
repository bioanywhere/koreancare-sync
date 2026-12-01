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
- `python3 translations/data_values.py shopify`: Spanish names and descriptions of the skin_concern and skin_type
  metaobjects (the "Problema de la piel" and "Tipo de piel" filters). Their definitions are translatable since 1 Dec 2026.
- `python3 translations/data_values.py snippet`: rebuilds `snippets/bp-value-es.liquid` in a clone of koreancare-theme
  (KC_THEME_DIR, default ../koreancare-theme); commit it there. The profile page, fit reasons and filters use it.
  `shopify_es` in the JSON lists Shopify's automatic Spanish names, so the theme can show ours until the nightly run fixes them.
