# Ingredient normalisation: what the cleaned-up ingredient data looks like

This is step 3 of the ingredient database. It is an offline analysis: **nothing in the Shopify store was read or changed in this step.** The script `normalize.py` re-read the supplier text saved by the audit (`../parsed/products.jsonl`), cleaned it, and compared every name with an official ingredient list. Every number below was written by the script from its own output (`stats.json`); none was typed by hand.

## The short version

- The audit counted **12,045** different "names". After cleaning there are **3,084 verified ingredients** (found in the EU reference list), **307 candidates** (not in the list, but they look like ingredient names and recur) and **3,743 unmatched leftovers** (typos, mistranslations, labels, one-offs).
- Of 3,392 products: **2,117 complete** (62.4%), **991 partial** (29.2%), **284 missing** (8.4%).
- Water is now one ingredient found in **2,639** products (the audit showed "Water" in 1,681).
- "Complete" means: a real list was found and every name in it was linked. It does **not** prove that the supplier's text is itself complete or correct.

## The reference list that was used

- **What:** the European Commission's CosIng "Ingredients and Fragrance inventory" (30,080 entries): INCI name, CAS number, function(s) and a restriction column that points to the annexes of the EU cosmetics regulation.
- **Where it came from:** the official download address no longer serves the file (it returns the CosIng web page) and the Commission's data service needs an access key, so an **unofficial public copy** was used: the file `COSING_Ingredients-Fragrance Inventory_v2.csv` from the Hugging Face dataset `nad949/CosIng`, retrieved 2026-11-19. Exact address, checksum and everything that was tried are in `reference/SOURCE.md`.
- **How current:** the newest entry in the file is dated **2023-06-13**. Ingredients registered after that are not in it and will show up here as candidates or unmatched even if they are legitimate.
- **Not verified against the live database.** Treat "verified" as "matches this copy of CosIng", not as a legal or regulatory confirmation.

## What "verified", "candidate" and "unmatched" mean

| Class | Meaning | Distinct names | In the master file? |
|---|---|---:|---|
| verified | The supplier's name matches an entry of the reference list | 3,084 | yes |
| candidate | Not in the reference; looks like an ingredient name and appears in at least 3 products of at least 2 brands. **Inferred, not confirmed** | 307 | yes, marked "candidate" |
| unmatched | Everything else that is not plainly a sentence: typos, mistranslations, shade labels, one-offs | 3,743 | no, see `review_unmatched.tsv` |
| **total** | | **7,134** (was 12,045) | |

- 2,983 of the 3,743 unmatched names appear in only one product.
- 842 unmatched names are one or two letters away from a reference name (for example "thromethamine" / TROMETHAMINE). These are **suggestions only** and were not merged; they are listed next to the name in `review_unmatched.tsv` for a person to approve or reject.
- 634 of the verified ingredients appear in only one product.
- Marketing sentences, headings, sales-restriction notices and gift notes are removed and are in neither list.

### How a supplier name gets matched (and how often each rule fired)

Only these rules link a name to a reference entry. A name that needs anything else stays unmatched.

| Rule | Example | Times used | Share |
|---|---|---:|---:|
| Same name apart from capitals, spaces, hyphens, punctuation | "1,2- Hexanediol", "Buty lene Glycol" | 102,998 | 86.0% |
| Reference name with an extra bracketed note or common name | "Melaleuca Alternifolia (Tea Tree) Leaf Water", "Titanium Dioxide (CI 77891)" | 9,218 | 7.7% |
| The reference itself points a common name to the INCI name | "Water" -> AQUA, "Honey" -> MEL, "Beeswax" -> CERA ALBA | 2,396 | 2.0% |
| A colour label followed by a reference name in brackets | "Red 7 Lake (CI 15850)" -> CI 15850 | 2,295 | 1.9% |
| Several reference names run together without commas | "Water Talc" -> Water + Talc | 1,211 | 1.0% |
| Hand-written alias table (3 entries: Eau, Fragrance, Vitamin E) | "Fragrance" -> PARFUM | 592 | 0.5% |
| One ingredient printed in several languages | "WATER / AQUA / EAU" | 483 | 0.4% |
| Synonym printed in the reference row (INN or pharmacopoeia name, or the synonym list of a cross-referenced entry) | "Purified Water" -> AQUA, "Mineral Oil" -> PARAFFINUM LIQUIDUM | 477 | 0.4% |
| Two different reference names joined by a slash | "Ceramide NS/Ceramide NG" | 28 | 0.0% |

- Hand-written aliases are in `manual_aliases.tsv`, each with its justification. "Water = Aqua" did not need a hand alias: the reference file documents it. "Vitamin E" is linked to Tocopherol because the reference description of Tocopherol names it.
- Every synonym taken from the reference that was actually used is listed in `reference_synonyms_used.tsv`. Every place where run-together names were split is listed in `review_space_splits.tsv`.
- The abbreviations AHA, BHA, PHA and LHA are never matched automatically. "BHA" is a real ingredient name (a preservative) but K-beauty texts mostly use it as shorthand for salicylic acid, so it is left for review.
- **Functions** in `ingredients_master.tsv` are copied from the reference file and exist only for verified ingredients. Candidates have no function, CAS number or other facts: nothing was filled in from memory. No benefits or skin-type claims were added anywhere.

## Products: complete, partial, missing

| Status | Products | Share | What it means |
|---|---:|---:|---|
| complete | 2,117 | 62.4% | A full list was found, it has at least 5 ingredients, and every name is linked |
| partial | 991 | 29.2% | Some ingredients linked, but names are left over or the text is only a highlights list |
| missing | 284 | 8.4% | No text, or no ingredient could be linked |

- Of the 2,117 complete products, **1,996 are linked only to verified ingredients**; the other 121 also contain at least one candidate (an inferred ingredient).
- Partial: 898 have left-over names; 111 are short or highlights-only texts; 7 have only a "Key Ingredients" section. (A product can be in more than one group.)
- **185 partial products would become complete if a person approved the spelling suggestions** for their left-over names.
- Missing: 137 have no ingredient text at all; 112 have text that contains no linkable ingredient (marketing sentences, benefit phrases, patch materials); 35 are contact lenses, whose "material / water content" text is not a cosmetic ingredient list and was skipped on purpose.
- In total 112,174 product-to-ingredient links were made; 5,522 left-over names remain across 918 products.

### Compared with the audit

The audit sorted products into usable / unparseable / missing by whether the text could be split. This step sorts them by whether the names could be linked, so the groups are not the same thing.

| Audit said | Now complete | Now partial | Now missing |
|---|---:|---:|---:|
| usable list | 2,096 | 909 | 5 |
| unparseable | 21 | 82 | 139 |
| missing | 0 | 0 | 140 |

- **103 products the audit called unparseable now have linked ingredients** (21 complete, 82 partial). 7 of them are lists written with spaces instead of commas (the Madeca21-style texts), rebuilt by recognising reference names; 72 are short or highlights-only texts. Across all products, 7 whole lists were rebuilt this way.
- 909 products the audit called usable are now only partial, almost always because some names could not be linked. 5 "usable" products turned out to contain no ingredient at all (benefit phrases only).

### What was removed or repaired on the way (number of products)

| What | Products |
|---|---:|
| "Key Ingredients" section set aside because a full list exists | 399 |
| Highlights or marketing paragraph next to the real list dropped | 266 |
| Marketing or usage sentences removed | 254 |
| "Name: what it does" reduced to the name | 252 |
| Several lists in one text (shades, set items): union kept in first-seen order, flagged `multi_list` | 219 |
| Shade or item labels removed | 113 |
| "Sales restriction: ..." notice removed | 78 |
| "May contain" wrapper removed, colourants kept | 22 |
| Free-gift note removed | 11 |
| Whole list without commas rebuilt from reference names | 7 |
| Sentences only: named ingredients kept, sentence fragments dropped | 101 |
| Long list where fewer than about 4 in 10 names matched (usually machine translation) | 41 |

Percentages, ppm values, asterisks, trailing full stops and "(nano)" are stripped from names; brackets that are part of the name are kept in the supplier spelling. Each product row in `product_ingredients.jsonl` carries its own flags.

## What happened to Water

The reference lists water as AQUA and itself says that "Water" is the same thing. All spellings below now point to one ingredient (handle `aqua`, shown as "Water"), found in **2,639 products**. "Eau" is the only part that needed the hand-written alias.

| Supplier spelling | Times |
|---|---:|
| Water | 2,046 |
| Purified water | 425 |
| WATER / AQUA / EAU | 175 |
| Water(Aqua) | 82 |
| Water (Aqua) | 66 |
| Aqua | 36 |
| Aqua (Water) | 36 |
| Water/Aqua | 27 |
| Water/ EAU | 18 |
| Aqua(Water) | 17 |
| Aqua/Water | 16 |
| Water/Aqua/Eau | 16 |
| Water/Eau | 14 |
| Purified Water (Aqua) | 9 |
| Water\\Aqua\\Eau | 7 |
| Deionized Water | 6 |
| Distilled Water | 5 |
| Water (Glacier Water) | 5 |
| Water(Aqua/Eau) | 3 |
| Brown WATER / AQUA / EAU | 2 |
| ...and 8 more spellings | 11 |

Flower waters, sea water, birch sap and similar are separate ingredients and were not merged into Water.

## The 30 most common ingredients after normalisation

Functions are quoted from the reference file (CosIng), not written by the assistant.

| # | Shown as | INCI name (reference) | Class | Products | Functions (CosIng) |
|---:|---|---|---|---:|---|
| 1 | 1,2-Hexanediol | 1,2-HEXANEDIOL | verified | 2,641 | skin conditioning, solvent |
| 2 | Water | AQUA | verified | 2,639 | solvent |
| 3 | Butylene Glycol | BUTYLENE GLYCOL | verified | 2,354 | fragrance, humectant, skin conditioning, solvent, viscosity controlling |
| 4 | Glycerin | GLYCERIN | verified | 2,219 | denaturant, hair conditioning, humectant, oral care, perfuming, skin conditioning, skin protecting, solvent, viscosity controlling |
| 5 | Ethylhexylglycerin | ETHYLHEXYLGLYCERIN | verified | 2,013 | deodorant, skin conditioning |
| 6 | Sodium Hyaluronate | SODIUM HYALURONATE | verified | 1,311 | humectant, skin conditioning |
| 7 | Niacinamide | NIACINAMIDE | verified | 1,273 | smoothing |
| 8 | Disodium EDTA | DISODIUM EDTA | verified | 1,257 | chelating, viscosity controlling |
| 9 | Tocopherol | TOCOPHEROL | verified | 1,201 | antioxidant, fragrance, skin conditioning - miscellaneous, skin conditioning - occlusive |
| 10 | Panthenol | PANTHENOL | verified | 1,199 | antistatic, hair conditioning, skin conditioning |
| 11 | Adenosine | ADENOSINE | verified | 1,150 | skin conditioning |
| 12 | Propanediol | PROPANEDIOL | verified | 1,095 | solvent, viscosity controlling |
| 13 | Xanthan Gum | XANTHAN GUM | verified | 975 | binding, emulsion stabilising, gel forming, skin conditioning, surfactant - cleansing, surfactant - emulsifying, viscosity controlling |
| 14 | Hydrogenated Lecithin | HYDROGENATED LECITHIN | verified | 949 | skin conditioning, surfactant - emulsifying |
| 15 | Caprylyl Glycol | CAPRYLYL GLYCOL | verified | 935 | deodorant, hair conditioning, skin conditioning, skin conditioning - emollient |
| 16 | Dipropylene Glycol | DIPROPYLENE GLYCOL | verified | 919 | fragrance, perfuming, solvent, viscosity controlling |
| 17 | Caprylic/Capric Triglyceride | CAPRYLIC/CAPRIC TRIGLYCERIDE | verified | 885 | fragrance, perfuming, skin conditioning - occlusive, solvent |
| 18 | Tromethamine | TROMETHAMINE | verified | 850 | buffering, fragrance |
| 19 | Fragrance | PARFUM | verified | 840 | fragrance, perfuming |
| 20 | Carbomer | CARBOMER | verified | 830 | emulsion stabilising, gel forming, viscosity controlling |
| 21 | Centella Asiatica Extract | CENTELLA ASIATICA EXTRACT | verified | 802 | cleansing, skin conditioning, smoothing, soothing, tonic |
| 22 | Allantoin | ALLANTOIN | verified | 760 | skin conditioning, skin protecting, soothing |
| 23 | Titanium Dioxide | TITANIUM DIOXIDE | verified | 748 | colorant, opacifying, uv absorber, uv filter |
| 24 | Ceramide NP | CERAMIDE NP | verified | 727 | hair conditioning, skin conditioning - miscellaneous |
| 25 | Hydrolyzed Hyaluronic Acid | HYDROLYZED HYALURONIC ACID | verified | 710 | hair conditioning, humectant, skin conditioning |
| 26 | Pentylene Glycol | PENTYLENE GLYCOL | verified | 690 | skin conditioning, solvent |
| 27 | Betaine | BETAINE | verified | 636 | hair conditioning, humectant, skin conditioning - humectant |
| 28 | Dimethicone | DIMETHICONE | verified | 626 | antifoaming, skin conditioning, skin conditioning - emollient, skin protecting |
| 29 | Hyaluronic Acid | HYALURONIC ACID | verified | 597 | antistatic, humectant, moisturising, skin conditioning |
| 30 | Hydroxyacetophenone | HYDROXYACETOPHENONE | verified | 597 | antioxidant |

## Sanity check

After the script was finished, **20 products from 20 different brands** were drawn at random (a fixed random seed, one product per brand; now 8 complete, 9 partial, 3 missing; 6 of them were "unparseable" in the audit). For each one the raw supplier text was read against the result: first and last names, order, the number of names against a simple comma count, every left-over name, and what was removed. Short lists were read in full; for long lists the middle was checked by count, not name by name.

- **16 of 20 agreed with the raw text. 4 had a problem (20.0% of the products checked).**
- 2 of the problems were fixed in the script and the products re-run. 2 remain open: these are texts made of marketing sentences, where an ingredient named in the middle of a sentence was not picked up.
- Every problem found was a name that should have been linked and was not. **No name linked to the wrong ingredient was found in this sample.**
- Before this final sample, several dozen other products were read while the script was being written. Those readings found and led to fixes for: a highlights line placed above the real list; shade labels glued to a name; two ingredients run together and swallowed by a colour code in brackets; "BHA" taken for the preservative; a name lost because a disclaimer sentence followed it without a comma; a "Key ingredients" heading above what was really the full list.
- This is a small sample of 3,392 products, checked by the same assistant that wrote the script, not by an independent person. Expect a few percent of products to still have an entry that is wrong or missing, mostly in multi-shade products, machine-translated lists and marketing-style texts.

| Product | Brand | Audit | Now | Result | Note |
|---|---|---|---|---|---|
| `goodal-calming-mineral-filter-sunscreen-50ml` | Goodal | ok | complete | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `tonymoly-luminous-goddess-aura-bb-cream-45g-no-1-bright-beige` | TONYMOLY | unparseable | complete | ok | Space-separated list with no commas: all 49 names recovered in order, including the first one (Water), which an earlier version of the script had lost. |
| `tiptoe-glowit-sorbet-tint-102-pink-sugar-5g` | Tiptoe | ok | complete | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `pyunkangyul-shampoo-dancheong-350ml` | PyunkangYul | ok | complete | ok | Full list followed by marketing paragraphs: paragraphs dropped, 44 names linked. |
| `cosrx-hydrium-green-tea-aqua-soothing-gel-cream-50ml` | Cosrx | ok | complete | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `dr-g-red-blemish-clear-soothing-cream-70ml` | Dr.G | ok | complete | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `innisfree-youth-enhancing-ampoule-with-black-tea-30ml` | Innisfree | ok | complete | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `benton-ac-bha-foam-cleansing-120ml` | benton | ok | complete | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `haruharuwonder-black-rice-bakuchiol-eye-cream-20ml` | haruharuwonder | ok | partial | issue-fixed | Two names cut in half by stray commas in the supplier text ("Zanthoxylum, Piperitum Fruit Extract"; "Wheat, Amino Acids") were left as four unmatched fragments. The script now rejoins such halves when together they are an exact reference name. Two typos remain unmatched, correctly. |
| `espoir-protailor-be-velvet-cover-cushion-no-20-vanilla` | Espoir | ok | partial | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `mary-may-vegan-blackberry-complex-cream-essence-140ml` | Mary&May | ok | partial | ok | Raw text and result agree: same names, same order, headings/notes removed. |
| `sungboon-editorsilk-peptide-egf-intensive-gold-mask-37g-4ea` | SUNGBOON EDITOR | ok | partial | ok | 51 of 52 names linked; "CI 77019" is not in the reference file and is left unmatched. |
| `skin1004-madagascar-centella-ampoule-kit` | Skin1004 | ok | partial | ok | Kit with bracketed item labels: labels removed, union of the lists kept; 3 supplier typos left unmatched. |
| `wakemake-powder-jet-dual-brow-0-75g-08-ash-brown` | WAKEMAKE | ok | partial | ok | Two lists (pencil and powder) joined by a "[Powder]" label: label removed, union kept, mistranslated "Hydrogenated Coco-glycerase" left unmatched. |
| `beautyofjoseon-hanbang-serum-discovery-kit-10ml-4ea` | BeautyOfJoseon | ok | partial | ok | Highlights of four serums, not full lists: partial. Common-name entries (Rice Extract, Barley Extract) are candidates, not verified. |
| `tiam-surprise-b-patch-24-count-pack-of-1` | TIAM | unparseable | missing | issue-fixed | Not an ingredient list (a hydrocolloid patch). Correctly "missing", but a stray bullet character was kept in the unmatched name; now stripped. |
| `cellfusionc-centecassol-ointment-40ml` | CellFusionC | unparseable | missing | ok | Marketing sentence under a "KEY INGREDIENTS" label, no INCI name in it: correctly nothing linked. |
| `vt-cosmetics-tx-toning-toner-200ml` | VT Cosmetics | unparseable | missing | issue-open | Marketing sentences with no commas. Glutathione and Niacinamide are named inside the sentences but were not picked up, so the product is "missing" where "partial (highlights only)" would be more accurate. There is no real list in the text either way. |
| `foodology-coleology-cut-pro-600mg-60capsules` | Foodology | unparseable | partial | ok | A food supplement, not a cosmetic: partial, many names unmatched. Reasonable, but the product probably does not belong in a cosmetic ingredient database. |
| `dr-jart-dermaclear-daily-exfoliating-cleanser-100ml` | Dr.Jart+ | unparseable | partial | issue-open | Marketing sentences only. Cellulose and Salicylic Acid were kept, but "Perlite" (after the words "Formulated with") was not picked up. Status partial, flagged as highlights only, which is right. |

## Biggest remaining problems

1. **Machine-translated lists.** Many texts were translated from Korean by software, giving names such as "polysolbate 60", "setearyl alcohol" or "synthetic fluorofluorophosphate". They cannot be matched safely. They are the main reason 898 products are partial, and some of them recur often enough to be counted as "candidates" although they are really misspellings.
2. **Common names instead of INCI names.** "Green Tea Extract", "Shea Butter", "Olive Oil", "Red Iron Oxide" are real things but not reference names, and the reference does not say which INCI entry they stand for. They are candidates. The most frequent: Red Iron Oxide (110), Black Iron Oxide (70), Green Tea Extract (53), Shea Butter (45), Ethanol (42), Yellow Iron Oxide (41), Iron Oxide Red (38), Macadamia Seed Oil (36), Denatured Alcohol (31), Sunflower Seed Oil (31).
3. **Korean/Japanese colour names.** 55 names such as "red 202" or "yellow 4" (in 70 products) have no entry in the reference and were left unmatched.
4. **Texts that are not ingredient lists.** 112 products have text but no linkable ingredient, and 111 more have only a short or highlights text. These need the real list from the supplier or the packaging.
5. **Multi-shade and set products (219).** The stored result is the union of all lists. It does not say which shade or item contains what.
6. **Supplier lists that are themselves incomplete.** Some "complete" products have a text that visibly starts in the middle of a formula. The script cannot detect that.
7. **Reference age and status.** The copy of CosIng is unofficial and ends in 2023-06-13. 206 linked ingredients have something in the reference's Restriction column (39 of them mention Annex II). That column is copied into `ingredients_master.tsv` as-is; it has **not** been interpreted, and an entry there does not by itself mean a product is non-compliant.
8. **Things matched literally.** A stray word that happens to be a reference name is linked as written (for example "Collagen" or "Gold" inside a sentence). 634 verified ingredients occur in a single product; those are the ones most worth a glance.

Most frequent left-over names (suggestion in brackets where one exists, not applied):

- "acrylate/C10-30 alkyl acrylate crosspolymer" in 56 products (close to ACRYLATES/C10-30 ALKYL ACRYLATE CROSSPOLYMER)
- "capryl glycol" in 25 products (close to CAPRYLYL GLYCOL)
- "triethoxycaprylsilane" in 25 products (close to TRIETHOXYCAPRYLYLSILANE)
- "Atractyloides Japonica Rhizome Extract" in 21 products (close to ATRACTYLODES JAPONICA RHIZOME EXTRACT)
- "C14-22 alcohol" in 20 products (close to C14-22 ALCOHOLS)
- "Glycerine" in 20 products (close to GLYCERIN)
- "thromethamine" in 18 products (close to TROMETHAMINE)
- "yellow 4" in 17 products
- "ammonium acryloyldimethyltaurate/Vpicopolymer" in 16 products (close to AMMONIUM ACRYLOYLDIMETHYLTAURATE/VP COPOLYMER)
- "red 202" in 16 products
- "sorbitansequiolate" in 16 products (close to SORBITAN SESQUIOLEATE)
- "Lippia Citriodora Leaf Extract" in 15 products (close to LIPPIA CITRODORA LEAF EXTRACT)
- "apricot juice" in 14 products
- "ceresine" in 14 products (close to CERESIN)
- "disteadymonium hectorite" in 14 products (close to DISTEARDIMONIUM HECTORITE)
- "hexylaurate" in 14 products (close to HEXYL LAURATE)
- "hydrogeneated polyisobutene" in 14 products (close to HYDROGENATED POLYISOBUTENE)
- "setearyl alcohol" in 14 products (close to CETEARYL ALCOHOL)
- "TECA" in 13 products
- "dimethicon" in 13 products (close to DIMETHICONE)

## Decisions for the store owner

1. **Approve spelling fixes?** `review_unmatched.tsv` lists 842 left-over names with a close reference name. Approving the correct ones would complete about 185 more products. Someone has to look at each: a few suggestions are wrong.
2. **What to do with the 307 candidates?** Options: create them as "unreviewed" ingredient records, map the common names to INCI names by hand (for example Shea Butter), or leave them out until reviewed.
3. **Titanium dioxide: one record or two?** The reference has two entries for the same substance, TITANIUM DIOXIDE (748 products here) and the colour code CI 77891 (18 products; 5 have both). The script keeps whichever the supplier printed first. Say if they should be shown as one ingredient. The same question applies to the iron oxides, which appear both as "Iron Oxides (CI 77491)" (linked to the colour code) and as "Red Iron Oxide" (candidate).
4. **Colour names.** Should a table translating "red 202", "yellow 4" and similar to CI numbers be added? It needs a source you trust; none was invented here.
5. **Display names.** Handles follow the reference name (`aqua`, `parfum`, `mel`); the display name is the most common supplier spelling ("Water", "Fragrance", "Honey"). Confirm that is what the storefront should show.
6. **Multi-shade products.** Is one combined list per product acceptable, or are per-shade lists needed?
7. **Non-cosmetic products.** Contact lenses (35), food supplements, patches and K-pop goods: exclude them from the ingredient database?
8. **The 284 products with no usable list** (137 without any text): ask the supplier, or leave the ingredient section empty on those pages?
9. **Official reference.** If you can download the current CosIng export yourself from the Commission's website, put it in `reference/` and the script can be re-run against it.

## Files in this folder

- `ingredients_master.tsv`: one row per verified or candidate ingredient (3,391 rows): handle, display name, INCI name, CAS number, functions, classification, product count, every supplier spelling mapped to it, source, and the reference's restriction column.
- `product_ingredients.jsonl`: one line per product: id, handle, status, ingredient handles in declared order, unmatched names, flags, and a short hash of the supplier text.
- `review_unmatched.tsv`: left-over names by frequency with the nearest reference name, if any.
- `review_space_splits.tsv`: every run-together text that was split into several names.
- `reference_synonyms_used.tsv`: synonyms and cross-references taken from the reference file.
- `manual_aliases.tsv`: the hand-written aliases and why.
- `reference/`: the downloaded reference file and `SOURCE.md` (where it came from).
- `spotcheck.tsv`: the products checked by hand. `stats.json`: all numbers in this report.
- `normalize.py`, `report_text.py`: the script. Re-run with `python3 -I normalize.py`; same input, same output.
