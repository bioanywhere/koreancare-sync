# Routine and Shop menu redesign: what was built

Date: 2026-11-20. Implements the two approved previews (phone "Build your routine" sheet, desktop Shop mega menu)
and the decisions in the brief, on top of the review in `ROUTINE_REVIEW.md`.

Status: **store data is live** (tags, collections, the shop metafield, the page, the menu). **The theme changes are
committed to the live theme "beauty plan" (gid://shopify/OnlineStoreTheme/161928380487) but not published**:
until someone publishes it after a click-test, visitors keep seeing the old theme code, which still works with the
new menu (see "Before the theme is published").

---

## 1. Data checked first

- The catalogue snapshot used by the classifier (`products_all.json`, 3,401 products, read 2026-11-20 06:29 UTC)
  was compared with live data: the newest product update in Shopify was 05:36 UTC, and the five products updated
  that day had the same tags and status in the snapshot. Re-running `build_routine_review.py` on it reproduced
  `routine_products.csv` and `summary.json` byte for byte. No re-read was needed.
- Direct Admin API token: still 401. Everything below went through the Shopify connector.

## 2. Tag scheme (our own tags only)

Written by `apply_routine_tags.py` from the classifier's kind (`build_routine_review.detect_type`) plus a few rules
of its own (makeup group, starter sets, acid toners split into toner / pad). Only `bp-` tags are ever added or
removed; supplier tags are untouched. Only ACTIVE products are tagged.

| Tag | Meaning | Products |
|---|---|---:|
| `bp-step-1` … `bp-step-5` | main step (exactly one per skin-care product) | 267 / 401 / 600 / 608 / 212 |
| `bp-weekly` | Weekly care (instead of a step) | 415 |
| `bp-sub-first-cleanse`, `bp-sub-second-cleanse` | 1a oils, balms, waters, milks / 1b foams, gels | 93 / 174 |
| `bp-sub-essence` | 2b Essence | 73 |
| `bp-sub-sleeping-mask` | 4b Sleeping mask (evening) | 29 |
| `bp-type-toner`, `-toner-pad`, `-mist`, `-essence` | kinds in Tone | 199 / 95 / 34 / 73 |
| `bp-type-serum`, `-eye`, `-spot` | kinds in Treat | 488 / 74 / 38 |
| `bp-type-cream`, `-lotion`, `-face-oil`, `-lip-care`, `-sleeping-mask` | kinds in Moisturise | 407 / 109 / 13 / 50 / 29 |
| `bp-type-sun-cream`, `-sun-stick`, `-sun-cushion` | kinds in Protect (sun serums and fluids count as sun cream) | 171 / 35 / 6 |
| `bp-type-sheet-mask`, `-wash-off-mask`, `-peel`, `-patch` | kinds in Weekly care (exfoliators moved here) | 278 / 60 / 49 / 28 |
| `bp-type-spf-makeup` | makeup that also has SPF (not a Protect step) | 100 |
| `bp-makeup-prep`, `-base`, `-conceal-set`, `-cheeks`, `-eyes-brows`, `-lips` | makeup in application order | 15 / 223 / 21 / 127 / 88 / 158 |
| `bp-hb-hair`, `-body`, `-fragrance`, `-nails` | hair & body | 37 / 35 / 3 / 40 |
| `bp-also-oral-care`, `-tools`, `-inner-beauty`, `-colour-lenses` | also | 8 / 32 / 9 / 35 |
| `bp-starter-set` | multi-step kits (line gift sets, travel and trial kits, routine bundles) | 19 |

Totals: **6,058 tags added to 3,353 products, 0 removed**, in 68 connector calls of up to 50 aliased `tagsAdd`, all
without userErrors. Not tagged (48): 25 K-pop albums, 22 sets that are one product with a gift, double packs,
single-step discovery kits or makeup refill sets, and the PapaRecipe draft (left alone as decided).
The 18 exact duplicate listings were tagged like any other product (nothing merged, hidden or deleted).

Makeup groups come from the supplier tag (`lip`, `cheek`, `eye`, `brow`) refined by the title for `base`-tagged and
untagged makeup (primer / tone-up base → prep; concealer, powder, pact, fixer → conceal & set; lip & cheek → cheeks).
Known judgement calls: three skin-care powders tagged `base` by the supplier (MIXSOON Vitamin C Powder, numbuzin
No.1 Pantothenic Powder, Etude AC Clean Up Pink Powder Spot) sit in Conceal & set because the classifier calls them
makeup; numbuzin "Full Face Pack Sheet" is filed as a wash-off mask (it is in Weekly care either way).

## 3. Collections

All smart collections on tag rules (`productTag`, match ANY), sorted best-selling, with a one-line description,
published to the Online Store (publication gid://shopify/Publication/217905037383). 38 new; 7 existing collections
reused because their supplier-tag rule gives exactly the same products today (they were not edited, so they keep
their own sort order "most relevant"). No existing collection was edited or deleted.

| Handle | Title | Rule | Products |
|---|---|---|---:|
| `routine-cleanse` | Cleanse | `bp-step-1` | 267 |
| `routine-first-cleanse` | First cleanse | `bp-sub-first-cleanse` | 93 |
| `routine-second-cleanse` | Second cleanse | `bp-sub-second-cleanse` | 174 |
| `routine-tone` | Tone | `bp-step-2` | 401 |
| `routine-toners` | Toners | `bp-type-toner` | 199 |
| `routine-toner-pads` | Toner pads | `bp-type-toner-pad` | 95 |
| `mists` (reused) | Mists | supplier `mist` | 34 |
| `routine-essence` | Essences | `bp-sub-essence` | 73 |
| `routine-treat` | Treat | `bp-step-3` | 600 |
| `routine-serums` | Serums & ampoules | `bp-type-serum` | 488 |
| `routine-eye-care` | Eye care | `bp-type-eye` | 74 |
| `routine-spot-care` | Spot care | `bp-type-spot` | 38 |
| `routine-moisturise` | Moisturise | `bp-step-4` (includes sleeping masks) | 608 |
| `routine-creams` | Creams | `bp-type-cream` | 407 |
| `routine-lotions` | Lotions & emulsions | `bp-type-lotion` | 109 |
| `routine-face-oils` | Face oils | `bp-type-face-oil` | 13 |
| `routine-lip-care` | Lip care | `bp-type-lip-care` | 50 |
| `routine-sleeping-masks` | Sleeping masks | `bp-sub-sleeping-mask` | 29 |
| `routine-protect` | Protect | `bp-step-5` | 212 |
| `routine-sun-cream` | Sun cream | `bp-type-sun-cream` | 171 |
| `routine-sun-sticks` | Sun sticks | `bp-type-sun-stick` | 35 |
| `sun-cushion` (reused) | Sun Cushion | supplier `suncushion` | 6 |
| `makeup-with-spf` | Makeup with SPF | `bp-type-spf-makeup` | 100 |
| `weekly-care` | Weekly care | `bp-weekly` | 415 |
| `weekly-sheet-masks` | Sheet masks | `bp-type-sheet-mask` | 278 |
| `weekly-wash-off-masks` | Wash-off masks | `bp-type-wash-off-mask` | 60 |
| `weekly-peels-scrubs` | Peels & scrubs | `bp-type-peel` | 49 |
| `weekly-patches` | Patches | `bp-type-patch` | 28 |
| `routine-starter-sets` | Starter sets | `bp-starter-set` | 19 |
| `makeup-all` | All makeup | any `bp-makeup-*` | 632 |
| `makeup-prep` | Makeup prep | `bp-makeup-prep` | 15 |
| `makeup-base` | Cushions & foundations | `bp-makeup-base` | 223 |
| `makeup-conceal-set` | Conceal & set | `bp-makeup-conceal-set` | 21 |
| `makeup-cheeks` | Cheeks | `bp-makeup-cheeks` | 127 |
| `makeup-eyes-brows` | Eyes & brows | `bp-makeup-eyes-brows` | 88 |
| `makeup-lips` | Lips | `bp-makeup-lips` | 158 |
| `hair-body` | Hair & body | any `bp-hb-*` | 115 |
| `hair-body-hair` | Hair care & styling | `bp-hb-hair` | 37 |
| `hair-body-body-hands` | Body & hands | `bp-hb-body` | 35 |
| `fragrance` (reused) | Fragrance | supplier `fragrance` | 3 |
| `nails` (reused) | Nails | supplier `nail` | 40 |
| `oral-care` (reused) | Oral Care | supplier `oralcare` | 8 |
| `also-tools` | Tools & accessories | `bp-also-tools` | 32 |
| `inner-beauty` (reused) | Inner Beauty | supplier `innerbeauty` | 9 |
| `color-lenses` (reused) | Color Lenses | supplier `colorlens` | 35 |

Starter sets: a new collection (`routine-starter-sets`, 19 multi-step kits found by `apply_routine_tags.py`), not the
existing `sets` collection, which mixes kits with single products that come with a gift.

### Checks (all passed)

- Every count above, read back from Shopify after creation, equals the plan (`routine_counts.json`).
- Per tag, `productsCount(tag:…)` equals the plan.
- The products with no main tag (step, weekly, makeup, hair & body, also, starter set) are exactly the 48 planned
  ones, and the main-tag counts add up to the 3,353 tagged products: every product carries exactly one main tag, so
  no product sits in two main steps (or a step and Weekly care), and every active skin-care product is in a step or
  Weekly care (the tagging script refuses to write otherwise).
- 30 products, one per kind, read back with their tags and collections: all 30 as planned.
- Tag filtering works in this theme: `/collections/routine-tone/concern-dryness` shows 183 items (plan: 183).

## 4. "For my skin" counts

Chips: All, Dryness (`concern-dryness`), Sensitive (`concern-redness-and-sensitivity`, as in the preview counts),
Dull tone (`concern-dullness-and-uneven-tone`), Fine lines (`concern-fine-lines-and-loss-of-firmness`), Oily
(`concern-excess-oil-and-visible-pores`), Blemish-prone (`concern-blemish-prone-skin`).

Liquid cannot count a tag-filtered collection other than the one being viewed (it would have to page through up to
600 products per step), so the per-chip counts are **precomputed** by `apply_routine_tags.py` into the shop
metafield `bp_routine.counts` (type json, gid://shopify/Metafield/43619230285895): products per routine collection
and per chip. Totals ("All") are read live from `collections[handle].products_count`. The planner hides a link at 0
("None yet for …"), and adds "few options yet" under 10. The metafield needs refreshing after tagging new products
(`apply_routine_tags.py counts --write`); if it is stale, links still work, only the small counts lag.

## 5. Page

"Your routine", `/pages/routine` (gid://shopify/Page/138301603911), template suffix `routine`. Its body text (a short
list of the five steps with links) is what shows until the theme is published, because the live (published) code
has no `page.routine` template yet.

## 6. Menu `beauty-planner-main` (gid://shopify/Menu/258200502343)

Before (`menu_before.json`, 109 items): Shop → 1. Cleanse (Cleansing Foam, Oil, Water, Exfoliators), 2. Tone
(Toners, Pads, Mists), 3. Treat (Serums, Ampoules, Eye Care, Spot Care, Mask Packs), 4. Moisturise (Creams,
Lotions, Face Oils, Lip Care), 5. Protect (Sun Cream, Stick, Cushion), Makeup (Base, Lip, Eye, Cheek), Hair & Body
(Hair Care, Hair Styling, Body Care, Fragrance, Nails); then Ingredients, Skin, Brands, New, Sets & Deals.

After (`menu_after.json`, 133 items):

- **Shop** (same item, same id and link) →
  Start here (→ /pages/routine: Morning routine `?time=am`, Evening routine `?time=pm`, Double cleanse →
  routine-first-cleanse, Sensitive skin routine `?need=sensitive`, Starter sets → routine-starter-sets) ·
  1. Cleanse (First cleanse, Second cleanse, Shop all Cleanse) ·
  2. Tone (Toners, Toner pads, Mists, Essences, Shop all Tone) ·
  3. Treat (Serums & ampoules, Eye care, Spot care, Shop all Treat) ·
  4. Moisturise (Creams, Lotions & emulsions, Lip care, Sleeping masks (night), Shop all Moisturise) ·
  5. Protect (Sun cream, Sun sticks, Sun cushions, Makeup with SPF, Shop all Protect) ·
  + Weekly care (Sheet masks, Wash-off masks, Peels & scrubs, Patches, Shop all Weekly care) ·
  Makeup: face (Primers, Cushions & foundations, Concealers & powders) ·
  Makeup: colour (Cheeks, Eyes & brows, Lips, Shop all Makeup) ·
  Hair & body (Hair care & styling, Body & hands, Fragrance, Nails) ·
  Also (Oral care, Tools & accessories, Inner beauty, Colour lenses).
- **Routine** (new, → /pages/routine).
- Ingredients, Skin, Brands, New, Sets & Deals: unchanged.

How: `build_routine_menu.py payload` built the full tree from the menu as read from Shopify (saved to a file by the
connector, never retyped) and collection / page ids read by handle; `build_routine_menu.py verify` compared the
read-back with the before-file item by item: 0 errors, the 5 untouched top-level items (73 items) have the same id,
title, type, url / resource and tags in the same order; Shop keeps its id and link; Routine links to the page.

Notes: the "1." numbering is kept in the step titles because both the old and the new theme code find the steps by
the leading digit. `?time=` is used instead of `?view=` because Shopify reserves `view` for alternate templates
(`/pages/routine?view=pm` would look for a `page.pm` template and fall back to the plain page).
The mega menu is Horizon's, unchanged: with its "featured products" style it lays the 11 Shop groups out four columns
per row next to two product images, not six across as in the preview. Switching the header's menu style to "text"
would give six columns, but it changes every mega menu (Ingredients, Skin), so it was left for the owner. Hover could
not be captured in screenshots; the layout above follows from `snippets/mega-menu-list.liquid` and the menu
read-back.

## 7. Theme files touched (committed, not published)

| File | Change |
|---|---|
| `snippets/bp-routine-planner.liquid` (new) | the shared planner: Skin / Makeup / Hair & body, Morning / Evening, chips, steps and sub-steps, Weekly care, URL hooks `tab`, `time`, `need` |
| `snippets/bp-routine-link.liquid` (new) | one collection link with live total and the chip counts as data attributes |
| `assets/bp-routine.css` (new) | planner styles, `--bp-*` tokens only (light and dark) |
| `sections/bp-routine-page.liquid`, `templates/page.routine.json` (new) | the /pages/routine page (desktop grid) |
| `snippets/bp-tabbar.liquid` | Routine sheet renders the planner; Shop sheet: Weekly care tile, Makeup tile found by /collections/makeup-all, one list per Shop group |
| `assets/bp-tabbar.css` | group-title links in the Shop sheet |
| `blocks/bp-routine-step.liquid` | reads `bp-` tags; sub-steps (1a/1b/2b/4b), Weekly care, makeup group; supplier-tag fallback for untagged products (maskpack → Weekly care) |
| `templates/product.json` | step block settings → routine-* collections and the new sub-step / weekly settings |
| `templates/index.json` | homepage routine section → routine-cleanse … routine-protect, "Shop this step", updated one-liners |
| `assets/bp-product.css` | one rule for the label without a numeral (makeup) |
| `locales/en.default.json`, `locales/es.json` | new `bp_routine.*` strings (English and Spanish) |
| `DESIGN.md` | routine planner, Shop sheet, menu and test-hook contract |

Screenshots checked (pending edits, before commit): /pages/routine desktop light and phone dark (Evening +
Sensitive), the phone Routine sheet (Skin, and Makeup via `&tab=makeup`), the phone Shop sheet, product pages of an
essence, sheet mask (dark), sleeping mask, cleansing oil (dark) and SPF cushion, the filtered collection
`routine-tone/concern-dryness`, the homepage routine section (dark) and the desktop header with "Routine".

## Before the theme is published

The menu and collections are already live. With the old theme code: the desktop mega menu shows the new Shop menu
and "Routine"; /pages/routine shows its plain body text; the phone Routine sheet lists the five steps from the menu
(now linking to the new step collections); the phone Shop sheet shows the steps, Deals, Brands and Ingredients
tiles but **no Makeup tile** (the old code looked for a menu item with handle "makeup"); product labels still say
"Step 3 of 5" on masks and link to the old collections. All of this switches over when the theme is published.

## How new imports get classified

New Hypercape products arrive with supplier tags only. Until they get `bp-` tags they are in no routine collection
(the product label falls back to the supplier-tag mapping, so it still shows a step). The daily run, once the direct
API token works again: `apply_routine_tags.py apply --write`, then `apply_routine_tags.py counts --write` (see
`README.md`).

## Not automated while the direct API token is broken

- Tagging new products and refreshing the chip counts (both need `apply` / `counts --write`). Workaround: `plan
  --batches` and send the files through the connector, then `metafieldsSet` with `routine_counts.json`.
- If a reused supplier-tag collection (mists, sun-cushion, fragrance, nails, oral-care, inner-beauty, color-lenses)
  ever drifts from the `bp-` tags, create the `bp-` version; nothing checks this automatically yet.

## Makeup and Hair & body cards, live counters (Nov 2026)

- Makeup and Hair & body in `snippets/bp-routine-planner.liquid` use the same cards as Skin: number, title,
  description, kind pills and "Shop this step". The Also group uses the "+" extra cards.
- Makeup pills are tag views of the step collection, e.g. `/collections/makeup-base/bp-kind-cushion`. The
  `bp-kind-*` tags come from `makeup_kind()` in `apply_routine_tags.py` (one kind per product, first match wins).
  Hair & body pills use the supplier tags (`shampoo`, `hairessence`, `hairtreatment`, `hairstyling`,
  `bodywash`, `bodylotion`, `handfoot`).
- First paint counts: `bp_routine.kind_counts` (shop metafield, written by `counts --write`, also saved to
  `routine_kind_counts.json`).
- Live counts: `templates/collection.bp-count.liquid` returns `{"n": products_count, "all": all_products_count}`
  for any collection URL (tag path and storefront filters included). The planner script re-counts every link
  whose URL differs from its plain collection (kind tag, skin need, Match my profile filters) whenever a link URL
  or the area changes, so each number equals what the link opens. A pill at 0 is hidden; a step at 0 shows
  "Nothing matches your profile here yet".
- Profile filters (`makeup_finish`, `base_shade`, `care_focus`) only narrow results once those filters are
  turned on in Search & Discovery; until then the counts (correctly) show the unfiltered numbers.
- New products: run `apply` (or `plan --json` + connector batches) so they get their `bp-kind-*` tag.

## Second check of the classification (audit_kinds.py)

`audit_kinds.py LIVE_JSON ../../profile/data_full.json` re-reads every title with its own vocabulary and cross-checks
the tags against the type metafield and the profile engine's format attributes. First run (Nov 2026) found and
fixed: lip balms filed as Base, Heartlighter / Aegyo-sal / Skin Veil Base / Face Blur / Multi Sealer / "Eye Palette -
Blush" in the wrong step, jelly sticks and "Tint Glossy" in the wrong lip pill, a fixing pact as setting spray, body
creams outside every pill (new `bp-kind-body-moisturiser`, pill "Body lotions & creams"), and `\bbrow` matching
"Brown" (15 product type metafields corrected). Remaining `weak-kind` lines are read by hand and correct (BB creams,
"Oh My Line" liners, blending sticks, face palettes). Latest report: `audit_kinds.csv`.
