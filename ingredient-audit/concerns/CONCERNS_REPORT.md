# Shop by skin concern and skin type (step 10C)

Date: 2026-11-19. The labels are calculated from ingredient lists and product descriptions. They are a
grouping aid, not advice, and nobody with dermatological training has checked them.

## What exists now

| | |
|---|---|
| Product fields (definitions) | `beauty.concerns` and `beauty.skin_types` (lists of `skin_concern` / `skin_type` records) |
| Tags | `concern-<handle>` (9) and `skin-<handle>` (5); no other tag was touched |
| Collections | 14 smart collections, one per tag, published to the Online Store, sorted by best selling |
| Menu | one new top-level item "Skin" after "Ingredients", with "By skin concern" (9) and "By skin type" (5) |
| Theme (saved, **not published**) | product page shows the labels as small links; ingredient page links its "Often used for" and "Skin types" values |
| Script | `build_product_concerns.py` (`run`, `run --dry-run`, `verify`, `show`), see README.md |

The collections, the tags, the fields and the **menu item are live now** (menus are not part of the theme).
Only the links on product and ingredient pages wait for the theme to be published.

## Numbers (first full run, read back and verified: 0 differences)

Products read: 3,401. Skin-care products that can get labels: 2,557. The other 844 (make-up, hair, nails,
lenses, supplements, tools, fragrance, goods) get none by design.

| Skin concern | Products | Collection |
|---|---:|---|
| Dryness | 1,019 | /collections/skin-concern-dryness |
| Redness and sensitivity | 713 | /collections/skin-concern-redness-and-sensitivity |
| Dullness and uneven tone | 435 | /collections/skin-concern-dullness-and-uneven-tone |
| Fine lines and loss of firmness | 365 | /collections/skin-concern-fine-lines-and-loss-of-firmness |
| Excess oil and visible pores | 156 | /collections/skin-concern-excess-oil-and-visible-pores |
| Weakened skin barrier | 155 | /collections/skin-concern-weakened-skin-barrier |
| Blemish-prone skin | 125 | /collections/skin-concern-blemish-prone-skin |
| Rough texture | 117 | /collections/skin-concern-rough-texture |
| Dark spots | 91 | /collections/skin-concern-dark-spots |

| Skin type | Products | Collection |
|---|---:|---|
| Sensitive | 588 | /collections/skin-type-sensitive |
| Dry | 207 | /collections/skin-type-dry |
| Oily | 67 | /collections/skin-type-oily |
| Combination | 28 | /collections/skin-type-combination |
| Normal | 11 | /collections/skin-type-normal |

- Skin-care products by number of concerns: none 561, one 1,058, two 696, three 242.
- By number of skin types: none 1,780, one 653, two 124.
- Skin-care products with **no label at all: 435** (mostly cleansers and sunscreens whose title names no
  concern, and plain products such as lip balms).
- 166 skin-care products have no linked ingredients; 139 of them still got a label from their own text.
- Shopify shows the same counts in the 14 collections.

## The rule

In full in README.md. In three lines:

1. Skin care only; each linked ingredient that carries a concern counts by its place on the label (1.0 for
   the first five, then 0.7 / 0.4 / 0.2), and half if it is in more than a fifth of all products.
2. A concern is given if the title names it, or the ingredients alone reach 2.0 (dryness 3.5), or the
   description mentions it and the ingredients reach 0.8 (dryness 2.0); cleansers, sun care and sets need
   their own text. At most 3 concerns.
3. Skin types come from the product's own words ("for sensitive skin"), rarely from ingredients; at most 2.

## How it was tuned

The first version let any mention of a moisture word in the description count: 1,591 products (62%) got
"Dryness" and titles such as "Ceramide Cream" or "Brightening Peeling Gel" got nothing. I then read about
110 labelled products across all categories, in three rounds, and changed:

- the **title** became the strongest signal (enough on its own); the description counts only together with
  ingredients;
- dryness got higher bars, and cleansers / sun care / sets were stopped from getting labels from ingredients
  alone (a cleansing oil scored 6.2 for dryness);
- "spot cream" no longer means dark spots (most are blemish creams); "relief" was dropped as a redness word
  (it matched "Relief Sun"); "apply to clean, dry skin" no longer counts as "dry skin";
- title words added: hyaluronic, hydra, moist, whitening, tone-up, madeca, master patch, and "barrier"
  inside a word (Atobarrier, CeraBarrier).

## What a human should still check

1. **Titles decide a lot.** "Collagen", "Peptide", "Retinol" in a title give "Fine lines"; "Glow" gives
   "Dullness"; "Tea tree" or "AC" gives "Blemish-prone"; "Centella", "Cica", "Heartleaf", "Mugwort" give
   "Redness and sensitivity". That mirrors how the products are sold, not evidence. Heartleaf and mugwort have
   no supported ingredient link (see the review report), so these products are labelled by their name only.
2. **"Sensitive skin" (588)** mostly means the description says "suitable for sensitive skin". It is the
   supplier's claim, repeated.
3. **"Blemish-prone skin"** includes products whose titles say "acne". The collection wording is cosmetic;
   decide whether that is acceptable for the US.
4. **Dryness (1,019)** is still large; it is true of most Korean skin care. If the collection should be
   sharper, raise `ALONE_BY_CONCERN` / `WITH_DETAILS_BY_CONCERN` for dryness in the script.
5. **Small collections**: Normal skin (11), Combination skin (28). Consider hiding them from the menu.
6. Products with `partial` ingredient status are scored on the ingredients that could be linked; the
   positions are then approximate.
7. The label on the product page reads "Ingredients often used for", although a label can also come from
   the product's own title. The small note below says so. Both texts are block settings.
8. Collection descriptions and titles are English only.
9. The daily sync does not run this script yet. `../sync/` belongs to another work stream and was not
   touched: add `python3 ingredient-audit/concerns/build_product_concerns.py run` as the last step there.

## Checks

- `verify` after the run: 0 products differ from a fresh calculation.
- Collections: counts in Shopify equal the label counts above for all 14.
- Menu: the full tree was resent. Before sending, every collection id in the payload was checked against
  Shopify by script (id -> handle must equal the link shown in the menu; 78 of 78 agree; one of them,
  Cica & Centella, could only be confirmed through the connector, not with the direct token). After the update
  Shopify returned all 92 earlier items with the same id, title and link, in the same order, plus the 17 new
  ones; 109 items in total.
- Theme: screenshots of two product pages (phone and desktop) and two ingredient pages (phone, desktop):
  chips appear under the buy buttons, are hidden for products without labels, and the ingredient page values
  are links.

## Theme files changed (theme 161928380487, saved, not published)

`blocks/bp-product-info.liquid` (new row and three settings: two labels and a note; an empty label hides its
row), `sections/bp-ingredient.liquid` (values become links when the collection exists),
`assets/bp-product.css`. Publishing the theme will also publish whatever else is saved and waiting in it
(the ingredient index file of the sync work).

## Mistakes

None on live data. One thing to know: the "Skin" menu item went live immediately, while the product-page
links wait for the theme.
