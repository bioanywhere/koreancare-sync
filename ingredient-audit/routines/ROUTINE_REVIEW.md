# Routine review: does the five-step routine still fit the catalogue?

Date: 2026-11-20. Read-only review. **Nothing was changed in Shopify or in the theme.** Everything below is a
proposal for the owner to approve or reject.

Data: all 3,401 products read with the Shopify connector on 2026-11-20 (tags, dates, status, ingredient links,
supplier ingredient text and how-to-use text), all 290 collections with their rules and creation times, both menus,
and the live theme "Beauty Planner product page (draft)" (role MAIN). Products were sorted into kinds (cleanser,
toner, essence, sheet mask ...) by their title and tags with `build_routine_review.py` in this folder. That sorting
is automatic; a sample of 45 was read by hand and looked right, but expect a few mistakes per hundred.

---

## Summary

- **The store is three days old, so "added since the routine" is a large part of the catalogue.** The step
  collections were created on 18 Nov between 18:20 and 18:26 UTC. 952 products (28 %) arrived after that,
  676 of them skin care. Because every step is a tag rule, the new products dropped into the steps by themselves;
  only 6 new skin-care products got no step (they have no tags at all).
- **The biggest problem is not new products but where the steps point.** The "Step N of 5" label on 791 products
  links to a collection that does not contain them: 488 masks and eye products say "Treat" but Treat opens
  *Serums*; 171 lotions, lip balms and face oils say "Moisturise" but it opens *Creams*; 132 pads and mists say
  "Tone" but it opens *Toners*.
- **"Treat" is overloaded.** It holds 1,061 products, 366 of which are masks, patches and peels that people use
  once or twice a week, plus 28 sleeping masks that belong at the end of a night routine.
- **The supplier's "essence" category has disappeared.** 73 essences, a classic Korean step, are tagged as serums
  (68) or toners (5). There is no essence, emulsion, vegan, face, skin or moisture tag in the store at all.
- **About 30 products are clearly mis-tagged** (a facial device and a pimple extractor under Treat, an eye palette
  under masks, highlighters under lotions, a primer under sun care, a serum and lip balms under makeup, a cushion
  under lip makeup, 10 products with no tags). 100 cushions and foundations with SPF sit only under Makeup.
- **Duplicates crowd the steps.** 18 products are listed twice (mostly `_MX` copies), and 324 listings are the same
  product in another size, strength or pack (125 groups), for example 10 listings of VT Reedle Shot.
- **The data supports personal routines for the common needs, not for all.** Dryness, redness/sensitivity,
  dullness and fine lines fill every step. Dark spots (0 cleansers, 1 sunscreen), blemish-prone (4 sunscreens),
  rough texture (0 sunscreens) and the skin types normal, combination and oily are thin or empty in some steps.
- **Five new routines are well filled today:** Double cleanse, Weekly care, Night (sleeping masks and retinoids),
  Eye and lip, and Sensitive skin. Men's (15 products) and Body and hair (72) are too small for a routine and
  work better as plain collections.

---

## 1. What changed since the routine was built

| When (UTC) | What |
|---|---|
| 17 Nov 03:19 | first product imported from Hypercape |
| 18 Nov 18:20:17 – 18:20:30 | top-level collections: Sun Care, Cleansing, Skincare, Mask Packs, Body, Hair ... |
| 18 Nov 18:25:38 – 18:26:14 | sub-collections: Creams (18:25:39), Serums (18:26:13), Toners (18:26:14), Pads, Mists, Lotions, Eye Care, Exfoliators ... |
| 18 Nov 21:51 / 19 Nov 02:15 | 30 ingredient collections |
| 19 Nov 17:13 | 14 skin concern / skin type collections |
| 19 Nov 12:25 | last product imported |

Cut-off used: **18 Nov 18:20:17 UTC** (first step collection).

| | Before cut-off | After cut-off | All |
|---|---:|---:|---:|
| Products | 2,449 | 952 | 3,401 |
| of which skin care | 1,828 | 676 | 2,504 |
| makeup | 389 | 243 | 632 |
| body and hair | 55 | 17 | 72 |
| sets and kits | 35 | 6 | 41 |
| lenses, K-pop, nails, tools, supplements, oral care, fragrance | 142 | 10 | 152 |

Status: 3,400 active, 1 draft. After the cut-off the biggest arrivals were creams (127), serums (125), sheet masks
(58), sun creams (50), toners (47), foam cleansers (45), lotions (30), essences (23), oil cleansers (23), wash-off
masks (21) and sun sticks (18).

What the new products did to the routine: all arrived through the existing tags, so they appear in the right
tag collections. They brought the same kinds of problems as the older ones, in proportion: 100 new products would
move to "extras" (masks, peels), 30 sit in a step that does not match what they are (20 of them essences), 29 have
acids worth a sunscreen reminder and 28 contain a retinoid.

### Category tags the store really uses

Hypercape's category list was: promotion, ampoule, cleanser, cream, emulsion, essence, eye, face, lip, lotion, mask,
moisture, serum, skin, toner, vegan. What the store has:

| Supplier word | Tag in the store | Products |
|---|---|---:|
| ampoule | `ampoule` used once; ampoules are tagged `serum` | 1 (serum: 573) |
| cleanser | `cleanser` used twice; cleansers are `cleansing` + `cleansingfoam` / `cleansingoil` / `cleansingwater` / `cleansinggel` / `cleansingpad` | 2 (cleansing: 309) |
| cream | `cream` | 423 |
| emulsion | none; emulsions are tagged `lotion` | 0 (lotion: 111) |
| essence | none; essences are tagged `serum` or `toner` | 0 |
| eye | `eye` means **eye makeup**; eye care is `eyecare` | 74 / 66 |
| face, moisture, skin, vegan | none | 0 (41 skin-care titles say "vegan") |
| lip | `lip` means **lip makeup**; lip care is `lipcare` | 160 / 46 |
| lotion | `lotion` | 111 |
| mask | `mask` used once; masks are `maskpack` + `sheetmask` / `washoff` / `sleepingmask` / `patch` | 1 (maskpack: 421) |
| promotion | `promotion` | 12 |
| serum, toner | `serum`, `toner` | 573, 198 |

Other tags in use: skincare 1,608, makeup 648, base 259, suncare 209 (suncream 170, sunstick 29, suncushion 6), pad 98,
mist 34, faceoil 14, lipcare 46, eyecare 66, spotcare 1, exfoliator 37, skincareset 23, set 21, bundle 20, new 12,
plus the 9 `concern-*` and 5 `skin-*` tags.

---

## 2. How the routine works today (checked)

- **Homepage** (`templates/index.json`, section `bp-routine`): Cleanse → `cleansing`, Tone → `toners`,
  Treat → `serums`, Moisturise → `creams`, Protect → `sun-care`.
- **Product page** (`blocks/bp-routine-step.liquid`, used in `templates/product.json`): reads the tags in alphabetical
  order. `cleansing` always means step 1 and `suncare` always step 5; otherwise the first match wins:
  toner/pad/mist = 2, serum/ampoule/eyecare/spotcare/maskpack = 3, cream/lotion/faceoil/lipcare = 4. The step name
  links to the same five collections as the homepage.
- **Header menu `beauty-planner-main` → Shop** and the **phone "Routine" and "Shop" sheets**
  (`snippets/bp-tabbar.liquid` reads the same menu): 1. Cleanse (Cleansing Foam, Oil, Water, Exfoliators),
  2. Tone (Toners, Pads, Mists), 3. Treat (Serums, Ampoules, Eye Care, Spot Care, Mask Packs), 4. Moisturise (Creams,
  Lotions, Face Oils, Lip Care), 5. Protect (Sun Cream, Stick, Cushion), then Makeup and Hair & Body.

| Step | Collection it links to | Products in it | Products whose label says this step | Labelled but not in the linked collection |
|---|---|---:|---:|---:|
| 1 Cleanse | Cleansing | 309 | 309 | 0 |
| 2 Tone | Toners | 198 | 330 | 132 (pads, mists) |
| 3 Treat | Serums | 573 | 1,061 | 488 (masks, eye care, patches) |
| 4 Moisturise | Creams | 423 | 594 | 171 (lotions, lip care, face oils) |
| 5 Protect | Sun Care | 209 | 209 | 0 |
| no step | | | 898 | (626 makeup, 149 other, 70 body/hair, 31 sets, 22 skin care) |

No product sits in two of the five step collections, and only one product (the K-Pharmacy Set bundle) carries tags
from two steps. So "double counting" between steps is not a problem today; the problem is the reverse: steps that
are too narrow on the homepage and too wide on the product page.

---

## 3. Coverage and gaps

"Step link" = the collection the homepage, tab sheet and product label open. "Menu" = any sub-list under 1–5 in the
header and phone menu.

| Kind of product | Products | New since cut-off | Step label now | In the step link | In a menu sub-list | Proposed place |
|---|---:|---:|---|---:|---:|---|
| Oil, balm, water, milk cleansers, removers | 93 | 23 | 1 | 93 | 93 | 1a First cleanse |
| Foam, gel, powder cleansers | 174 | 45 | 1 (3 show 3, 1 none) | 170 | 173 | 1b Second cleanse |
| Peels, scrubs, peeling pads/gels | 49 | 14 | 1 (39), 2–4 (10) | 47 | 49 | Weekly care (also listed in Cleanse) |
| Toners | 188 | 47 | 2 (5 show 3) | 185 | 187 | 2 Tone |
| Toner pads | 90 | 26 | 2 | **0** | 90 | 2 Tone |
| Exfoliating toners and pads (AHA/BHA) | 16 | 2 | 2 | 11 | 16 | 2 Tone, marked "acid" |
| Mists | 34 | 8 | 2 | **0** | 34 | 2 Tone |
| Essences | 73 | 23 | 3 (68), 2 (5) | 73 | 73 | **2b Essence (new sub-step)** |
| Serums, ampoules | 478 | 125 | 3 | 474 | 477 | 3 Treat |
| Exfoliating serums | 10 | 2 | 3 (8), 1 (2) | 10 | 10 | 3 Treat, marked "acid" |
| Spot treatments and spot patches | 38 | 7 | 3 (27), 4 (10), 2 (1) | 20 | 38 | 3 Treat: spot care |
| Eye creams, eye serums | 74 | 15 | 3 (68), 4 (4), none (2) | 6 | 72 | 3 Treat: eye care |
| Eye patches | 18 | 5 | 3 | 0 | 18 | Weekly care: masks and patches |
| Sheet and gel masks | 278 | 58 | 3 | **0** | 277 | Weekly care |
| Wash-off, clay, mud, film masks | 60 | 21 | 3 (57), none (3) | 0 | 57 | Weekly care |
| Other patches | 10 | 2 | 3 | 0 | 10 | Weekly care |
| Sleeping / overnight masks | 29 | 4 | 3 (28), 4 (1) | 1 | 29 | **4 Moisturise, night** |
| Lotions, emulsions | 109 | 30 | 4 | **2** | 109 | 4 Moisturise |
| Creams, gels, balms | 408 | 127 | 4 (5 show 3, 3 none) | 402 | 405 | 4 Moisturise |
| Face oils | 13 | 6 | 4 | 0 | 13 | 4 Moisturise |
| Lip care | 50 | 1 | 4 (45), none (4) | 1 | 46 | 4 Moisturise (or Eye and lip) |
| Sun creams | 126 | 50 | 5 (2 show 4, 2 none) | 124 | 124 | 5 Protect |
| Sun serums, fluids, tone-up bases | 45 | 15 | 5 | 42 | 43 | 5 Protect |
| Sun sticks | 35 | 18 | 5 (2 none) | 33 | 33 | 5 Protect (top-up) |
| Sun cushions | 6 | 2 | 5 | 6 | 6 | 5 Protect (top-up) |
| Makeup with SPF (cushions, foundations, BB) | 100 | 28 | none | 1 | 1 | Makeup, with an SPF note; not a sunscreen step |
| Sets and kits | 41 | 6 | none (31) | 8 | 10 | Starter sets |
| Body and hand | 35 | 9 | none | 1 | 2 | Body and hair |
| Hair | 37 | 8 | none | 0 | 0 | Body and hair |
| Makeup | 532 | 215 | none | – | – | not in the routine |
| Tools, lenses, K-pop, nails, supplements, oral care, fragrance | 152 | 10 | none (3 show 3–4) | – | – | not in the routine |

Reach, skin care and sets only (2,545 products): 1,708 (67 %) can be found from the five step links; 2,492 (98 %)
from the header menu sub-lists.

Gaps in the menu itself:

- Under **Treat**, "Ampoules" opens a collection with **1** product and "Spot Care" one with **1** product, although
  the store has 478 ampoules and serums and 38 spot products.
- Under **Cleanse**, Cleansing Pads (6), Cleansing Gel (1) and Cleansers (2) are missing from the routine menu
  (they are in the old main menu). 11 cleansing products are not in any Cleanse sub-list, e.g.
  `pyunkangyul-low-ph-cleansing-pad-140ml-70ea`, `purito-mighty-bamboo-panthenol-cleanser-150ml`,
  `numbuzin-zero-blemish-oil-free-micellar-cleansing-jelly-200ml`.
- "Masks" (1 product), "Powder" under Makeup (1 product, and it is a skin-care spot powder) are near-empty.
- Sleeping Masks (18 in its collection, 29 by name) are reachable only through Mask Packs under Treat.

---

## 4. Problems found

### 4.1 The step label sends people to the wrong shelf — 791 products

As in the table in section 2. Examples: `abib-sedum-hyaluron-pad-hydrating-touch-220ml-80-pads` (label "Tone",
not in Toners), `mediheal-hyaluronate-essential-mask-sheet-ultra-hydration-10ea` ("Treat", not in Serums),
`etudehouse-moistfull-collagen-eye-cream-28ml` ("Treat", not in Serums), `belif-creamy-moisturizer-deep-moist-125ml`
("Moisturise", not in Creams), `axis-y-vita-glow-lip-oil-cozy-fig-4-5ml` ("Moisturise", not in Creams).

### 4.2 Weekly products sit inside a daily step — 366 products in "Treat"

Sheet masks 277, wash-off masks 57, eye patches 18, other patches 10 and 4 peels all carry `maskpack` (or
`serum`) and show "Step 3 of 5". Another 39 peels sit in Cleanse and 6 in Tone or Moisturise. A daily five-step routine with 278 sheet masks in the middle is hard to shop. Examples:
`mediheal-derma-plus-camellia-mask-10ea`, `somebymi-super-matcha-pore-clean-clay-mask-100g`,
`snp-gold-collagen-perfection-eye-patch-60-patches`, `medicube-collagen-night-wrapping-mask-75ml`.

### 4.3 Wrong step — 136 products

| Kind | Products | Now | Should be | Examples |
|---|---:|---|---|---|
| Essences | 68 | Treat | Tone (2b Essence) | `imfrom-mugwort-essence-150ml`, `belif-prime-infusion-repair-essence-50ml`, `isoi-bulgarian-rose-blemish-care-tonic-essence-130ml` |
| Sleeping / overnight masks | 28 | Treat | Moisturise (night) | `sulwhasoo-overnight-vitalizing-mask-120ml`, `cosrx-ultimate-nourishing-rice-overnight-spa-mask-60ml`, `pyunkangyul-sleeping-mask-120ml` |
| Spot creams | 10 | Moisturise | Treat: spot care | `skin1004-madagascar-centella-tea-trica-spot-cream-20ml`, `benton-goodbye-redness-centella-spot-cream-15g`, `somebymi-aha-bha-pha-super-miracle-spot-all-kill-cream-30ml` |
| Toners tagged as serum ("tonic", "toner skin booster") | 5 | Treat | Tone | `abib-heartleaf-calming-toner-skin-booster-200ml`, `isoi-bulgarian-rose-pore-tightening-tonic-essence-130ml` |
| Cream-textured products tagged serum / mask | 5 | Treat | Moisturise | `abib-pdrn-volume-fill-it-booster-creme-2-5-tube-30ml` |
| Eye gels and butters tagged cream | 4 | Moisturise | Treat: eye care | `dear-klairs-fundamental-eye-awakening-gel-35ml`, `beplain-artemisia-eye-butter-25ml` |
| Wash-off packs that call themselves cleansers | 3 | Treat | Cleanse or Weekly | `centellian24-madeca-acnience-pore-pack-cleanser-120ml`, `brmud-recovery-mud-pack-to-foam-cleanser-110ml` |
| Serums tagged as cleansing foam | 2 | Cleanse | Treat | `farmstay-tea-tree-biome-calming-ampoule-50ml`, `laundryou-clean-pore-ultra-liquid-50ml` |
| Exfoliating serums tagged exfoliator | 2 | Cleanse | Treat (marked "acid") | `dr-jart-pore-remedy-pha-exfoliating-serum-30ml`, `haruharu-wonder-centella-3-pha-gentle-liquid-exfoliating-serum-120ml` |
| Sun products tagged cream or lotion | 3 | Moisturise | Protect | `dr-ceuracle-recovery-balm-spf-28-pa-45ml`, `innisfree-cherry-blossom-glow-tone-up-creamskin-fit-spf-50-pa-50ml` |
| Others (one each: lotion tagged serum, lip scrub tagged cleansing, toner tagged lotion, spot pack tagged pad, pad tagged serum) | 5 | | | `beautyofjoseon-revive-firming-moisturizer-ginseng-retinol-60ml` |

### 4.4 Mis-tagged or untagged — about 31 products, plus 100 SPF makeup items

| Problem | Products | Examples |
|---|---:|---|
| No tags at all (in no step, no collection) | 10 | `celimax-the-real-noni-ultimate-eye-cream-20ml`, `celimax-the-real-cica-soothing-cream-50ml`, `celimax-the-real-noni-acne-bubble-cleanser-155ml`, 6 CellFusionC sunscreens such as `cellfusionc-aquatica-cooling-sunscreen-spf50-pa-50ml` |
| Not skin care but shows a step | 11 | `medicube-age-r-booster-pro-mini-white-1ea` (device, "serum"), `pyunkangyul-pimple-extractor` (tool, "patch"), `etudehouse-play-multi-eyes-6-8g-milky-berry` (eye palette, "wash-off mask"), `colorgram-milk-bling-heartlighter-02-pink-heart` (highlighter, "lotion"), `hera-hydrating-radiance-primer-35ml` (primer, "sun cream"), `illiyoon-stretch-mark-cream-200ml` (body, "cream"), `mommycare-led-glow-lip-mask-1ea` (device, "lip care") |
| Skin care tagged as makeup (no step) | 8 | `blithe-pressed-serum-velvet-yam-50ml` ("lip makeup"), `tocobo-powder-cream-lip-balm-3types` ("base makeup"), `vt-cosmetics-reedle-shot-lip-plumper-expert-4-3g`, `dr-jart-britamine-brightening-eye-serum-stick-3-6g` |
| Makeup tagged as the wrong makeup | several | `espoir-protailor-be-velvet-cover-cushion-no-5-tan` (cushion tagged "lip") |
| Makeup with SPF, not linked to Protect | 100 | `sulwhasoo-the-new-perfecting-cushion-spf-50-pa-15g-2-25n1-amber`, `hera-black-cushion-spf-34-pa-no-17n1-ivory-15g-x-2ea`, `belif-uv-protector-stand-by-you-basic-bb-50-ml` (tagged sun cream) |

### 4.5 Sets and kits — 41 products, 31 with no step

About 20 are real multi-step kits (Pyunkang Yul "Line Gift Sets" ×5, SKIN1004 travel kits ×5, MIXSOON 9 Step Trial
Kit, TONYMOLY Snail Set of 3, Sungboon Green Tomato Travel Kit, bundles such as "Sensitive Skin Soothing Set",
"K-Pharmacy Set", "Cosrx Blemish Duo"). The rest are one product with a gift (PO:DL "+Special Gift" ×6), double
packs, mini discovery sets of one step, or makeup refill sets. Examples: `pyunkangyul-calming-line-gift-set-150ml-50ml-30ml`,
`mixsoon-9-step-trial-kit`, `skin1004-madagascar-centella-travel-kit`.

### 4.6 Duplicate listings — 36 exact, 324 near

- 18 products appear twice with the same title: mostly a `_MX` copy (`celimax-the-real-noni-energy-ampoule-30ml` and
  `..._mx`, `celimax-oil-control-mattifying-sun-stick-19g` and `..._mx`) or a `-1` handle
  (`skin1004-madagascar-centella-ampoule-3-size-1`). 23 handles end in `_mx` and 31 in `_brand`.
- 125 groups (324 listings) are one product in different sizes, strengths or packs, e.g. VT Reedle Shot (10
  listings), SKIN1004 Madagascar Centella Ampoule (5), celimax Noni Energy Ampoule (5), haruharu Black Rice Toner (4).
  Full list: `near_duplicates.csv`.

### 4.7 Products that fit two steps

Tags put each product in one step, but some products are two things by nature. They are labelled by their last
word, which is mostly right: serum toners and "ampoule skin" (toners), "essence in lotion" and "serum in emulsion"
(lotions), sun serums and tone-up sun bases (45, sunscreens), cleansing balms "to foam" (cleansers), toner pads with
acids (16, toners) and peel shots. They do not need a second step; they need the acid or SPF note in section 7.

---

## 5. Recommendations

Effort: small = settings, menu or a few collections; medium = new tags on many products or a theme block change;
large = new features.

| # | What to change | Why | Products | Effort | Risk |
|---|---|---|---|---|---|
| 1 | Make five "step" smart collections that match the label exactly (OR rules): Cleanse = cleansing; Tone = toner, pad, mist (+ essence); Treat = serum, ampoule, eyecare, spotcare (no masks); Moisturise = cream, lotion, faceoil, lipcare, sleepingmask; Protect = suncare. Point the homepage section, the product label block and the five menu headings at them. | The label and the shelf disagree for 791 products. | 791 (Tone +132, Treat +eye care and spot care, Moisturise +171; masks go to rec. 2) | small | low: new collections, old ones stay |
| 2 | Take masks, patches and peels out of Treat into a **Weekly care** extra (reuse Mask Packs + Exfoliators; label "Weekly care" instead of "Step 3 of 5"); move sleeping masks to Moisturise as a night option. | Treat holds 1,061 products, 366 of them weekly items. | 415 weekly (366 now in Treat) + 29 sleeping | small (one change in `bp-routine-step.liquid` + homepage block) | low; Mask Packs collection keeps working |
| 3 | Add **2b Essence** under Tone: tag the 73 essences `essence` (or a title rule "essence" limited to skin care, excluding sun, hair, pad and mask) and list it in the Tone menu. | Essence is a core Korean step and the supplier had it; today it is hidden in Serums. | 73 (23 new) | medium (tags on 73 products) | low; check the 5 "essence lotions/creams" stay in Moisturise |
| 4 | Fix the ~30 mis-tags, including the 10 untagged products; add an `spf` tag (or note) to the 100 SPF makeup items and show them as "also has SPF" under Protect, not as a sunscreen step. | They are missing from the routine or show a wrong step. | ~30 + 100 | small | low; Hypercape sync may re-send tags, check `ingredient-audit/sync` |
| 5 | Clean the routine menu: replace "Ampoules" (1) and "Spot Care" (1) with collections that really hold them (serums with "ampoule" in the title; 38 spot products by title or a `spotcare` tag), add Cleansing Pads/Gel to Cleanse, split Cleanse into "First cleanse" (93) and "Second cleanse" (174). | Near-empty links; 11 cleansers in no sub-list. | 38 + 11 + 267 | small | low |
| 6 | Deal with duplicates: unpublish or redirect the 18 exact duplicates (`_MX`, `-1`), and later group sizes as variants or at least sort the steps so one size shows first. | Same product fills a step several times. | 36 exact, 324 near | medium (exact) / large (variants) | medium: supplier sync and orders may depend on the copies; ask Hypercape first |
| 7 | Show a cosmetic **sunscreen reminder** on products with a retinoid or an early-listed AHA/BHA, and "use at night" on leave-on retinoids (section 7). | 256 products; customers mix these. | 256 | medium (tag + small block) | low if the wording stays "we suggest", no medical claims |
| 8 | "Your routine" filters: on each step page, let people pick a concern or skin type (the `concern-*` / `skin-*` tags already exist) and show the matrix gaps as "no match yet". | Personalisation with data the store already has. | 2,545 skin-care products | medium (theme filter UI) to large (quiz) | low; labels are calculated, not checked by a skin expert |
| 9 | Use the ~20 real kits as **starter routines** linked from the homepage routine section. | Easiest way to sell a full routine. | 20 kits (41 sets) | small | low |
| 10 | Men's (15) and Baby/kids/mum (45) as simple collections, not routines. | Too few for five steps. | 15 / 45 | small | low |

---

## 6. Proposed new routines

Counts are today's products. "Feeds" says which tags or rules fill each step.

### A. Daily AM / PM (replaces the single five-step list)

| Step | Morning | Evening | Feeds | Products |
|---|---|---|---|---:|
| 1 | Second cleanse only (or water) | 1a First cleanse + 1b Second cleanse | 1a: `cleansingoil`, `cleansingwater`, cleansing pads/balms/milks; 1b: `cleansingfoam`, `cleansinggel`, `cleanser` | 93 + 174 |
| 2 | Tone | Tone | `toner`, `pad`, `mist` | 312 (+16 acid toners and pads) |
| 2b | Essence | Essence | new `essence` tag | 73 |
| 3 | Treat (vitamin C fits here: 43 serums) | Treat (retinoid serums: 64) | `serum`, `ampoule`, `eyecare`, `spotcare` | 600 |
| 4 | Moisturise | Moisturise or sleeping mask | `cream`, `lotion`, `faceoil`, `lipcare`, `sleepingmask` | 580 + 29 |
| 5 | Protect | – | `suncare` | 212 |

Duplicates nothing: same collections, two orders. How-to-use texts are thin (only 13–27 % per step mention morning or night)
so AM/PM can not be filled from the data; it has to be a fixed rule per step.

### B. Double cleanse (evening)
Step 1 oil, balm, water or milk: **93** (e.g. `banilaco-clean-it-zero-cleansing-balm-pore-clarifying-100ml`,
`anua-heartleaf-pore-control-cleansing-oil-mild-200ml`, `banilaco-lip-eye-remover-100ml`).
Step 2 foam, gel or powder: **174** (e.g. `cosrx-low-ph-good-morning-gel-cleanser-150ml`,
`innisfree-green-tea-amino-acid-cleansing-foam-150ml`). It is a split of Cleanse, not a new collection.

### C. Weekly care (once or twice a week)
| Step | Feeds | Products | Examples |
|---|---|---:|---|
| Exfoliate | `exfoliator` + titles with peel / scrub / peeling pad | 49 | `iope-pro-peeling-soft-gel-100ml`, `medicube-red-succinic-acid-peeling-pads-70pcs` |
| Wash-off mask | `washoff` | 60 | `beplain-mung-bean-pore-clay-mask-120ml` |
| Sheet / gel mask | `sheetmask` | 278 | `numbuzin-no-5-glutathione-vitamin-concentrated-mask-5ea` |
| Patches | `patch` (eye and other) | 28 | `snp-birds-nest-moisturizing-eye-patch-60-patches` |

Overlaps the existing Mask Packs (421) and Exfoliators (37) collections; reuse them rather than copying.

### D. Night extras
Sleeping masks **29** (`laneige-bouncy-firm-sleeping-mask-60ml`, `skin1004-madagascar-centella-hyalu-cica-sleeping-pack-100ml`)
and leave-on retinoid products **110** (`isntree-hyper-retinol-ex-1-0-serum-20ml`, `cosrx-the-retinol-0-1-cream-20ml`,
`purito-retinol-retinal-2000-nad-serum-30ml`). The retinol ingredient collection already exists (55); this would be
a filter, not a new shelf.

### E. Eye and lip
Eye creams and serums 74 + eye patches 18 = **92** (`medicube-pdrn-pink-peptide-eye-cream-30ml`); lip care **50**
(`tocobo-lip-mask-4type`, `abib-pdrn-collagen-lip-mask-glazed-jelly-11g`). Duplicates Eye Care and Lip Care
collections; it is a menu grouping.

### F. Sensitive skin routine
Products tagged `skin-sensitive` or `concern-redness-and-sensitivity`, per step: Cleanse **90**, Tone **158**,
Treat **261**, Moisturise **197**, Protect **90**. Well filled. Uses existing tags only.

### G. Concern routines (from the existing labels)
Well filled: Dryness, Redness and sensitivity, Dullness, Fine lines. Thin: Blemish-prone (Protect 4), Dark spots
(Cleanse 0, Protect 1), Rough texture (Protect 0), Oil and pores (Protect 9). For thin steps show the general step.

### H. Starter sets
About 20 multi-step kits out of 41 sets (section 4.5). Link them from the routine section as "Start with a set".

### Not recommended as routines (too small)
Men's 15 (`laneige-homme-active-water-skin-toner-180ml`, `iope-men-all-day-perfect-all-in-one-120ml`), Body and
hair 72 (body/hand 35, hair 37), Baby/kids/mum 45 skin-care and body items. Better as plain collections.

---

## 7. Compatibility notes (cosmetic, cautious)

Based on the linked ingredient lists (2,378 skin-care products), supplier ingredient text (92) or nothing (75).
Order on the label tells roughly how much there is, not the strength; acids far down the list are often there to
adjust pH, so for AHA/BHA only the first 15 ingredients or the product name count.

| What | Products |
|---|---:|
| Contain a retinoid (retinol, retinal, retinyl esters, HPR) | 147 (55 say so in the name; 110 stay on the skin) |
| AHA or BHA early in the list or in the name | 110 (54 stay on the skin: toners, pads, serums, creams; 39 are cleansers) |
| PHA early or in the name | 82 |
| Vitamin C early or in the name | 96 (23 with pure ascorbic acid early) |
| Retinoid **and** AHA/BHA in the same product | 1 (`centellian24-aha-aqua-peeling-boosting-ampoule-30ml`) |
| Pure vitamin C **and** AHA/BHA in the same product | 0 |
| Would get a sunscreen reminder (retinoid or AHA/BHA) | 256 |

Where they sit: retinoids are in Treat 64, Moisturise 37, Weekly masks 30, Tone 6, Cleanse 5; AHA/BHA in Cleanse 39,
Tone 26, Treat 23, Weekly 14, Moisturise 5.

Suggested wording (no medical claims):
- On retinoid products: "Best used in the evening. Wear sunscreen the next day."
- When a routine or bundle would put a retinoid next to an acid toner, peel or exfoliating serum: "Many people use
  acids and retinoids on different evenings."
- On AHA/BHA products: "Can make skin more sensitive to the sun. Use sunscreen in the morning."
- Vitamin C serums: suggest the morning routine; do not bundle them with a strong acid toner.
- Do not build bundles that pair a retinoid serum with an AHA/BHA toner or peel; today no bundle does.

Full list: `compatibility.csv`.

---

## 8. Personalisation matrix

Products per proposed step and concern label (`concern-*` tags). A product can have up to 3 concerns.

| Step | Products | No label | Dry | Red/sens. | Dull | Lines | Oil/pores | Barrier | Blemish | Texture | Dark spots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 Cleanse | 267 | 100 | 30 | 54 | 9 | 6 | 33 | 12 | 24 | 21 | **0** |
| 2 Tone | 401 | 60 | 183 | 108 | 63 | 36 | 25 | 34 | 17 | 27 | 12 |
| 3 Treat | 600 | 79 | 258 | 196 | 143 | 141 | 36 | 17 | 38 | 18 | 52 |
| 4 Moisturise | 580 | 81 | 335 | 138 | 73 | 83 | 16 | 67 | 19 | **6** | 10 |
| 5 Protect | 212 | 64 | 33 | 58 | 38 | **5** | **9** | **7** | **4** | **0** | **1** |
| Weekly care | 415 | 54 | 147 | 134 | 86 | 79 | 30 | 12 | 15 | 39 | 12 |
| Night extra | 29 | 5 | 14 | 7 | 4 | 9 | 0 | 2 | 1 | 0 | 1 |

Skin type labels (`skin-*` tags):

| Step | Sensitive | Dry | Oily | Combination | Normal |
|---|---:|---:|---:|---:|---:|
| 1 Cleanse | 65 | 7 | 16 | 5 | 2 |
| 2 Tone | 96 | 39 | 10 | 3 | 4 |
| 3 Treat | 148 | 26 | 9 | 5 | **0** |
| 4 Moisturise | 118 | 71 | 18 | 9 | 2 |
| 5 Protect | 46 | 8 | 11 | 5 | 1 |
| Weekly care | 92 | 37 | 2 | 1 | 2 |
| Night extra | 3 | 2 | 0 | 0 | 0 |

How to use it: on each step page, a "for my skin" choice filters by these tags; under about 5 products show
"few matches, here is the whole step". Cleansers and sunscreens are the least labelled (100 of 267 and 64 of 212
have no label) because the labelling rule asks them for their own text; skin types other than "sensitive" and
"dry" are too thin to drive a routine yet. File: `personalisation_matrix.csv`.

---

## 9. Decisions for the owner

1. Change the five step links to new "step" collections that match the product label (rec. 1)? Yes / no.
2. Move masks, patches and peels out of "Treat" into a separate "Weekly care" extra (rec. 2)? And sleeping masks to
   Moisturise (night)?
3. Add "Essence" as step 2b (needs a new `essence` tag on 73 products), or keep five steps and only list essences
   under Tone?
4. Split Cleanse into First and Second cleanse, and offer AM / PM versions of the routine?
5. Fix the ~30 mis-tagged and 10 untagged products now (list in `routine_products.csv`, flags
   `non-skincare-in-step`, `skincare-tagged-as-makeup`, `no-category-tag`)? Tags may need re-checking after each
   Hypercape sync.
6. Show SPF makeup (100) as "also has SPF" under Protect, or keep it under Makeup only?
7. What to do with 18 exact duplicate listings (`_MX`, `-1`): unpublish, redirect, or ask Hypercape first?
8. Add the sunscreen / evening wording to 256 products (section 7)? Who approves the wording?
9. Which new routines to build first: Double cleanse, Weekly care, Night, Eye and lip, Sensitive skin, starter sets?
   Men's, Body and hair and Baby/kids/mum as collections only?
10. Build "for my skin" filters on the step pages now, or wait until skin type labels are fuller?

---

## Files in this folder

| File | What |
|---|---|
| `routine_products.csv` | every product: id, handle, title, tags, created_at, added after the routine, status, current step label, step collections it is in, detected kind, proposed step, concerns, skin types, actives, flags |
| `personalisation_matrix.csv` | the matrix in section 8 |
| `new_routine_candidates.csv` | product lists for each proposed routine and step |
| `compatibility.csv` | products with a retinoid, AHA/BHA, PHA or vitamin C, with notes |
| `near_duplicates.csv` | groups of listings that are the same product |
| `summary.json` | all counts used in this report |
| `build_routine_review.py` | the script; `python3 build_routine_review.py <catalog snapshot.json>` (read-only) |

## What could not be checked

- The product kinds come from titles and tags; a hand check of 45 random products found them right, but some edge
  cases (multi-use balms, peel shots, tinted moisturisers) could go either way.
- Concern and skin type labels are calculated by `../concerns/build_product_concerns.py`; nobody with skin training
  has checked them.
- Ingredient order shows roughly how much there is but not the strength; no concentrations were available. 75 skin-care
  products have no ingredient data at all.
- The Liquid label logic was simulated assuming Shopify gives tags in alphabetical order (it does for stored tags);
  the storefront itself was not opened.
- Only the live theme was read; the unpublished "Beauty Planner redesign (draft)" and "Horizon" themes may differ.
- "Added since" uses each product's creation date, not its publish date.
- Hypercape's own category feed was not re-read; the comparison uses the category list given in the brief.
