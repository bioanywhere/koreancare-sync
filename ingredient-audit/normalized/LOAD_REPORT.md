# Loading ingredients into Shopify (step 4): done

Date: 2026-11-19. The load ran through Shopify's Admin API directly (the owner supplied an access token; the
token is injected by the session's network proxy and is not in any file or script). The earlier attempt
through the Shopify connector had been blocked; that is no longer relevant.

## What is now in the store

| | In Shopify | In the prepared files |
|---|---:|---:|
| `ingredient_function` records | 73 | 73 |
| `ingredient` records (all "verified") | 3,081 | 3,081 |
| Products with the four `beauty.*` fields set | 3,392 | 3,392 |
| Products marked complete / partial / missing | 1,999 / 1,104 / 289 | 1,999 / 1,104 / 289 |
| Product-to-ingredient links | 109,679 | 109,679 |

Candidates (353 names) got no record; on a product their names are in `ingredients_unmatched`.

Each ingredient record has only reference-backed fields: name, INCI name, supplier spellings (as synonyms),
CAS number, functions, source link, verification status "verified", last reviewed 2026-11-19, and, for the 203
ingredients where the reference has a restriction text, that text copied as-is behind a sentence saying it comes
from an unofficial 2023 copy of the EU CosIng inventory and has not been interpreted. Description, concerns,
skin types, cautions, "pairs well with" and "use with care with" are empty on every record.

## How it ran

1. **Small trial first**: 13 functions, 5 ingredients (cellulose gum, glutathione, niacinamide, titanium dioxide,
   tranexamic acid) and 2 products (a Madeca21 ampoule and a COSRX patch) went through the whole pipeline and were
   read back: every field and both products matched the source files (`load/out/verify_summary_sample.json`).
2. **Full load**, one Shopify bulk job per step. Errors are counted per line from Shopify's own result file:

| Bulk job | Lines sent | Lines in result | Lines with errors |
|---|---:|---:|---:|
| Functions | 73 | 73 | 0 |
| Ingredients | 3,081 | 3,081 | 0 |
| Long-list trial (2 products) | 2 | 2 | 1 (expected, see below) |
| Products | 3,392 | 3,392 | 0 |

Records are written "create or update by handle", so running any step again is safe and creates no duplicates.
The only writes made were ingredient / function records and the four `beauty.*` product fields. No product title,
tag, vendor, status, price, variant or `custom.*` field was sent, nothing was deleted, and orders, customers,
discounts and inventory were not touched (the loader refuses to send anything else; see `guard()` in
`load/load_shopify.py`).

## Long lists: what Shopify accepts

- **Linked ingredient lists: no problem.** The 12 products with more than 128 verified ingredients (largest 161)
  were all accepted in full and in order. Nothing was shortened.
- **Unmatched-name lists: Shopify's limit is 128 entries** (its message: "Value has more than 128 elements").
  Three products are over it. For these the first 128 names are stored in their original order and the rest are
  left out of Shopify. All three were already "partial", so their status did not change. The names left out are
  listed in `load/truncated_unmatched.tsv`, and the full lists remain in `load/product_ingredients_final.jsonl`.

| Product (handle) | Unmatched names | Stored | Left out |
|---|---:|---:|---:|
| su-m37-losecsumma-emulsion-130ml | 141 | 128 | 13 |
| su-m37-losecsumma-lumiere-sun-protector-spf50-pa-50ml | 137 | 128 | 9 |
| su-m37-losecsumma-skin-softener-150ml | 134 | 128 | 6 |

  During the trial the first of these was rejected as a whole (Shopify writes a product's four fields together
  or not at all), so nothing half-written was left; it was then written correctly in the full run.
- **Text length: no problem.** The longest unmatched name is 99 characters, the longest synonym 97, the longest
  ingredient name 97, the longest CAS value 126. Shopify accepted all of them; nothing was cut.

## Verification after the load (read back from Shopify)

`load/verify_load.py` read back every record and every product and compared them with the source files
(result in `load/out/verify_summary.json`):

- 73 of 73 function records and 3,081 of 3,081 ingredient records exist; **every field of every record matches**
  the master file, and the fields that must stay empty are empty. No extra records exist.
- All 3,392 products: the four fields match `product_ingredients_final.jsonl`, including the **order** of the
  linked ingredients. Mismatches: **0** (the three shortened unmatched lists are compared against their first 128 names).
- Status counts in Shopify equal the source file: 1,999 complete, 1,104 partial, 289 missing.

**Spot check of 14 products** across 13 brands (details with the linked names and the original supplier text in
`load/out/spotcheck_load.md`): su:m37 (the 161-ingredient eye cream and the 141-unmatched emulsion), Neogen and
Etude House (both "missing"), Sulwhasoo, The History of Whoo, COSRX, Madeca21, Centellian24, Jumiso, Missha,
Haruharu Wonder, Red Cookies and a 148-ingredient bundle.

- In all 14 the linked names and their order are identical to the source file, and the status matches.
- Against the original `custom.ingredients` text: every linked ingredient was found in the supplier text of its
  product (for example 161 of 161 and 148 of 148).
- Order against the original text: 10 products fully in order. Four show 1 to 4 out-of-order pairs in an automatic
  text search (Whoo cushion 1, Centellian24 eye cream 1, Missha mascara 3, the bundle 4). These are products whose
  text contains several ingredient lists (shades, steps, bundle items) where a repeated ingredient is linked once
  at its first position, or where a short name is found inside a longer one. The stored order is the one prepared
  in step 3; the load did not change it.
- The two "missing" products have no linked ingredients, as intended.

## Things to know (not errors of the load)

- **Unmatched names are stored as cleaned in step 3**, not character-for-character as the supplier wrote them
  (for example "TECAsoide™" is stored as "TECAsoideTM"), and their order within `ingredients_unmatched` is the
  step-3 order, which is not always the order in the supplier text. Only `ingredient_list` promises declared order.
- Some unmatched entries are fragments of headings in the supplier text (for example "CURLING & LENGTHENING
  Isododecane" or "Hydrogenated" on a Missha mascara). They were loaded as prepared; cleaning them is a data task.
- 25 "missing" products have unmatched names but no linked ingredient; the other 264 have neither list
  (an empty list is simply not set in Shopify).
- Shopify shows the vendor of every product as "vhy00t-a5", so "brand" in the spot check is taken from the product title.
- Supplier spelling mistakes are kept as synonyms as they are (for example "citronilide (CI 77891)").
- If a later re-run finds a product whose list has become empty, the loader does not clear the old value (it
  never deletes). That cannot have happened in this first load, but matters for future updates.

## Owner decisions that shaped the data (unchanged from the preparation run)

Owner decisions applied by `load/apply_owner_decisions.py` (step-3 files are unchanged; results are in `load/`):

- **Colourant merges** (full justification in `load/colourant_merges.tsv`). A colour code was merged into
  the chemical name only when the two reference rows name each other and carry the identical CAS number:
  - CI 77891 -> Titanium Dioxide (now 761 products)
  - CI 77947 -> Zinc Oxide (109 products)
  - CI 77480 -> Gold (49 products)
  - The candidate "CI 77491/Iron Oxide Red" (5 products) -> CI 77491, because the supplier text itself
    prints the code. This is not a reference equivalence; say if it should be undone.
- **Iron oxides were NOT merged.** The reference describes CI 77491 / 77492 / 77499 only as "Diiron
  trioxide; Ferric oxide", "Iron oxide" and "Triiron tetraoxide". It never says red, yellow or black, and has
  no entry called "Iron Oxides". So "Red Iron Oxide" (110 products), "Black Iron Oxide" (70), "Yellow Iron
  Oxide" (41) and similar stay candidates. "Iron Oxides (CI 77491)" was already linked to the code in step 3.
- Also looked at and left as two records for the owner: Ultramarines / CI 77007 (different CAS lists),
  Acid Yellow 23 / CI 19140 (same CAS, but a dye name rather than a chemical name), Pigment Red 57:1 / CI 15850
  (different salts).
- AHA, BHA, PHA, LHA: still unmatched (checked by the script).
- Plain colour names ("red 202", "yellow 4"): 47 names in 63 products are now candidates.
- Candidates get no Shopify record; on a product their names go to `ingredients_unmatched`.

Numbers prepared for loading (from `load/decisions_stats.json`):

| | Count |
|---|---:|
| Verified ingredients (records to create) | 3,081 |
| Functions (records to create) | 73 |
| Candidates (not loaded) | 353 |
| Product-to-ingredient links | 109,679 |
| Products complete / partial / missing | 1,999 / 1,104 / 289 |
| Products with at least one unmatched or candidate name | 1,038 |

- Status differs from step 3 (2,117 / 991 / 284) because of decision 4: 118 products that were complete
  only thanks to candidates are now partial, and 5 products whose only linked names were candidates are now missing.
- "NOT REPORTED" in the reference's function column is not turned into a function record.

## Files in `load/`

- `apply_owner_decisions.py` -> `ingredients_master_final.tsv`, `product_ingredients_final.jsonl`,
  `colourant_merges.tsv`, `decisions_stats.json`
- `build_load_files.py`: builds the lines for each step (functions, ingredients, products) from those files
- `shopify_api.py`: small Admin API client; watches Shopify's rate-limit status and waits when needed
- `load_shopify.py`: runs one step as a bulk job, downloads Shopify's result file and counts errors per line
- `verify_load.py`: reads everything back and compares; also writes the spot check
- `shopify_ids.tsv`: handle -> Shopify ID for every record, read back from Shopify (nothing typed by hand)
- `truncated_unmatched.tsv`: the three products whose unmatched list was shortened, with the names left out
- `out/`: the files sent, Shopify's result files, per-step summaries, `verify_summary.json`, `spotcheck_load.md`
- `upload_staged.py`: from the earlier attempt, no longer used

To repeat: `python3 load_shopify.py functions`, `... ingredients`, `... products`, then `python3 verify_load.py`.
