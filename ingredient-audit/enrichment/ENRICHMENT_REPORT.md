# Ingredient editorial content (step 6): first 200 ingredients drafted

> Superseded in part by step 10: the 200 texts were checked against public references, some links were removed,
> 148 ingredients were added and the status is now `ai_source_checked`. See ../review/REVIEW_REPORT.md.

Date: 2026-11-19. Everything described here was written by an AI model from general cosmetic knowledge.
**No specialist has reviewed it.** It is marked as such in the data and on the page.

## What was added

| | Count |
|---|---:|
| New field on the `ingredient` definition: `editorial_status` (none / ai_draft / reviewed) | 1 |
| `skin_concern` records | 9 |
| `skin_type` records | 5 |
| Ingredients with a description and `editorial_status` = ai_draft | 200 |
| ...of which formulation helpers (description only, no concerns, no skin types) | 126 |
| ...of which skin-care ingredients | 74 (63 with at least one concern, 23 with a skin type) |
| Ingredients skipped because I was not sure what they are | 0 |
| Ingredients not touched | 2,881 |

- Skin concerns: Dryness; Dullness and uneven tone; Dark spots; Fine lines and loss of firmness; Blemish-prone
  skin; Excess oil and visible pores; Redness and sensitivity; Rough texture; Weakened skin barrier.
- Skin types: Dry, Oily, Combination, Sensitive, Normal. Each record has a one-sentence neutral description
  (the texts are at the top of `load_enrichment.py`).
- The 200 ingredients are the verified ingredients that appear in the most products (from 2,641 products for
  1,2-Hexanediol down to 104). Two ingredients have 104 products: Polyacrylate Crosspolymer-6 is in, Tripeptide-1
  is number 201 and is out.
- `verification_status` was not sent for any record; all 3,081 still read "verified". Cautions, "pairs well
  with" and "use with care with" are still empty everywhere. No product, product field, collection or menu was touched.
- The 2,881 other ingredients have an **empty** `editorial_status` (not the word "none"). The page treats empty
  and "none" the same.

## Rules followed when writing

- One or two plain sentences, at most 45 words (longest is 37): what the ingredient is and what it does in a formula.
- The role follows the EU CosIng function where there is one; where I added general knowledge, the sentence
  says "commonly used in..." rather than stating an effect. No brand names, no numbers, no percentages, no studies.
- No medical or drug wording. The loader refuses to run if a description contains words such as treat, cure,
  heal, prevent, inflammation, acne, eczema, irritation, repair, wrinkle, anti-ageing, whitening, SPF, clinical
  or any number that is not part of a name (the full list is `BANNED` in `load_enrichment.py`).
- Solvents, preservatives, emulsifiers, thickeners, pH adjusters, chelators, fragrance components, colourants,
  UV filters, silicones and synthetic texture oils are "formulation helpers": role only, no concerns, no skin types.
- Skin types are filled only where an ingredient is commonly aimed at one (for example rich plant oils: Dry;
  centella compounds: Sensitive). "Normal" is not used on any ingredient yet.
- Nothing was written where I was unsure. For eight ingredients I was sure what they are but not what they are
  commonly used for, so they only say what they are and repeat the EU function, with no concerns: neem leaf and
  neem flower extract, holy basil leaf extract, ivy gourd fruit extract, Corallina officinalis (red seaweed)
  extract, cacao extract, Lactobacillus ferment, sodium DNA.

## Second read

After loading I re-read all 200 looking for medical claims and statements that are too sure of themselves.
Seven were softened and reloaded: "mild" removed from two emulsifiers and one cleanser sentence, "gentle" removed
from gluconolactone, "commonly obtained from fish" changed to "often" for sodium DNA, "nowadays usually
plant-derived" changed to "often" for squalane, and "designed to cling to skin and hair" removed from
hydroxypropyltrimonium hyaluronate.

## Checks (read back from Shopify)

- 9 `skin_concern` and 5 `skin_type` records exist.
- 200 ingredients have `editorial_status` ai_draft; 0 reviewed; 2,881 empty.
- All 200 were read back and compared with the drafts file field by field: 0 differences. No ingredient outside
  the file has a description, concern or skin type. 10 records were also read back one by one
  (niacinamide, carbomer, salicylic acid, sodium DNA, squalane and five picked at random): 10 of 10 match.

## What a reviewer should look at first

1. **Salicylic acid.** In the United States it is also a regulated drug ingredient for acne. The text only
   says it is "commonly used in exfoliating products for oily and blemish-prone skin" and is linked to
   Blemish-prone skin, Excess oil and Rough texture. Decide whether that link is acceptable for US shoppers.
2. **UV filters** (titanium dioxide, zinc oxide, diethylamino hydroxybenzoyl hexyl benzoate, ethylhexyl
   methoxycinnamate). They are described only as UV filters "used in sun care products", with no protection claim.
3. **Concern links that rest on common marketing use rather than on the EU function**: vitamin C -> Dark spots;
   niacinamide, glutathione, licorice root, propolis, ginseng -> Dullness and uneven tone; adenosine and the five
   peptides, ginseng -> Fine lines and loss of firmness; heartleaf -> Blemish-prone skin; green tea -> Excess oil;
   Japanese elm root -> Dryness.
4. **The 19 "Redness and sensitivity" / "Sensitive" links** (centella and its four compounds, panthenol,
   allantoin, beta-glucan, licorice salts, purslane, skullcap, aloe). "Sensitive" here means "often found in
   products made for sensitive skin", not "safe for sensitive skin". A reviewer may prefer to remove the skin type.
5. **Plant sources stated as usual** ("usually from coconut or palm", "often plant-derived", "often obtained
   from fish sources"): true in general, not checked for the products in this store.
6. **Colour codes.** CI 77491 / 77492 / 77499 are only called "an iron oxide pigment" (no colour), in line with
   the earlier decision. CI 19140, CI 15985 and CI 15850 are named tartrazine, sunset yellow and "a red pigment"
   from general knowledge, not from the reference file.
7. Everything is in English only. Colombian shoppers see the same English text; there is no Spanish version yet.

## Storefront

`sections/bp-ingredient.liquid` and `assets/bp-product.css` in the live theme (id 161928380487) were changed and
**saved but not published**; shoppers do not see any of this until the theme is published. Publishing will also
release the earlier saved-but-unpublished ingredient work (`blocks/bp-product-info.liquid`,
`templates/metaobject/ingredient.json`), which is waiting in the same theme.

- The description appears under the ingredient name, with this note directly below it while the status is
  ai_draft: "This summary was drafted by AI from general cosmetic knowledge and has not been reviewed by a
  specialist. It is not medical advice."
- "Often used for" and "Skin types" rows appear in their own block below the reference rows and the source
  line, so the CosIng source line does not seem to cover them. The button stays last.
- The two labels and the note are section settings (empty label hides the row; empty note hides the note).
- When a reviewer sets `editorial_status` to "reviewed", the note disappears for that ingredient.
- Screenshots on phone and desktop: niacinamide (description, note, "Often used for"), panthenol (both rows),
  carbomer (description and note only), Tripeptide-1 (no draft: identical to the page before the change).

## Files

- `ingredient_drafts.jsonl`: one line per ingredient (rank, handle, name, product count, CosIng functions,
  category, description, concerns, skin_types, editorial_status). **Edit this file to change a text**, then run the loader.
- `load_enrichment.py`: `check` (validates the file, no network), `load` (creates or updates the concern and
  type records by handle, then updates only the four fields on each ingredient), `verify` (reads back and compares).
  Running it again is safe. A line whose description is empty is not sent, so emptying a line does not clear what
  is already in Shopify.
