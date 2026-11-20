# About us page (/pages/about)

Built 20 Nov 2026. Facts only: the store has no public history yet, so the page states what is true today
(founded 2026 in Armenia, Colombia; 3,300+ products; 150+ brands; 3,000+ ingredient entries; delivery within
Colombia at first; since 20 Nov 2026 31 countries, DDP). Mission and vision are proposals, editable in the theme editor (section "BP about page").

## Pieces
- Theme files (copied in `theme/`): `sections/bp-about.liquid`, `assets/bp-about.css`, `templates/page.about.json`,
  token `--bp-logo-tile` in `assets/bp-theme.css`, a "Beauty Planner" links block (footer menu) in
  `sections/footer-group.json`. Live in theme "Beauty Planner (About page)" (gid://shopify/OnlineStoreTheme/162005712967),
  a copy of the previous live theme made because the theme editor had changed footer/product files.
- Page: "About us", handle `about`, template suffix `about`, SEO title/description set.
- Menus: "About" added to `beauty-planner-main`; footer menu now has About us, Your routine, Ingredients A–Z,
  All brands, Contact, Search.
- Brand carousel data: shop metafield `bp_about.brands` (json) written by `build_brand_data.py --write`
  from `brand_descriptions.json` (researched, sourced; confidence per brand) and `sprite/sprite_index.json`.
- Logos: one sprite image in Shopify Files, `bp-brand-logos.png` (119 official logos, 360x96 cells),
  built by `build_sprite.py` from `logos/` + `logos.csv` (source URL of every logo; 35 brands without a verifiable
  official logo show a name tile). Logos and names are trademarks of their owners; the page says so.

## Updating
New brand: add its research to `brand_descriptions.json`, its logo to `logos/` + `logos.csv`, then
`python3 build_sprite.py`, upload `sprite/bp-brand-logos.png` to Files under the same name (replace), and
`python3 build_brand_data.py --write`.

## Brands A–Z page (/pages/brands)
Added 20 Nov 2026 because the default /collections page showed only 20 of 180 collections (no pagination, mixed
with ingredient/step collections). Section `sections/bp-brands-page.liquid`, template `templates/page.brands.json`,
styles appended to `assets/bp-about.css`. Same data as the About carousel (metafield `bp_about.brands`, sprite
`bp-brand-logos.png`). Menus: main "Brands" and "All brands", footer "All brands", About page links all point here.
`brand_audit.py` checks that every [Brand] prefix on active products has a brand collection.
