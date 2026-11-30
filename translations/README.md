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
