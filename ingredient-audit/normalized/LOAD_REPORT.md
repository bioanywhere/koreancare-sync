# Loading ingredients into Shopify (step 4): stopped before any store change

Date: 2026-11-19. **Nothing was written to the store.** No ingredient or function records exist and no
product was touched (ingredient: 0 records, ingredient_function: 0 records, all four `beauty.*`
product metafields: 0 values; checked in Shopify before stopping).

## Why it stopped

The load has to go through Shopify's bulk path (about 3,100 records and 110,000 product-to-ingredient
links). That path has three steps; the third is refused by the Shopify connector used in this session.

| Step | Result |
|---|---|
| 1. `stagedUploadsCreate` (ask Shopify for an upload address) | worked |
| 2. Upload the generated file with curl to `shopify-staged-uploads.storage.googleapis.com` | worked, HTTP 201 (the proxy allows the host) |
| 3. `bulkOperationRunMutation` (tell Shopify to run the file) | **refused by the connector, not by Shopify** |

Exact error text for step 3:

    The bulkOperationRunMutation mutation was refused by the setup-mcp server's safety policy.
    Reason: Bulk mutation operations are blocked — they can execute arbitrary mutations, bypassing the blocklist.
    {"blocked":true,"matched":"bulkOperationRunMutation","category":"destructive"}

This is a fixed policy of the connector, so retrying does not help, and it was not worked around.
The only other route through this connector is one hand-built call per record, which was ruled out
(too slow, costly and error-prone). The only thing that reached Shopify is a 3.6 KB temporary upload
of 13 test function lines; it was never run and Shopify discards such uploads by itself.

## What the owner needs to decide

The practical alternative is a **private Admin API access token** (a custom app in the Shopify admin
with the scopes `write_metaobjects`, `read_metaobjects`, `write_products`, `read_products`), which only
the owner can create. With it, the scripts in `load/` can run the same bulk load directly, and can also
read the bulk result file, which this connector hides. The token should be given as a session secret,
not pasted into chat or committed.

## What is ready (offline work, committed)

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

Numbers that would be loaded (from `load/decisions_stats.json`):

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

## Things not yet tested, to check when the load runs

- 12 products have more than 128 verified ingredients (largest: 161) and 3 have more than 128 unmatched names.
  Shopify limits the length of list fields; whether these fit could not be tested.
- Some supplier spellings that would be stored as synonyms are supplier mistakes
  (for example "citronilide (CI 77891)"). They are copied as they are.
- The planned 5-ingredient / 2-product trial (`load/sample.json`) did not run, so no read-back comparison exists.

## Files in `load/`

- `apply_owner_decisions.py` -> `ingredients_master_final.tsv`, `product_ingredients_final.jsonl`,
  `colourant_merges.tsv`, `decisions_stats.json`
- `build_load_files.py`: writes the bulk JSONL files (functions, ingredients, products) and the mutation text
- `upload_staged.py`: uploads a file to a staged-upload address (tested, works)
- `sample.json`: the trial sample; `out/functions.jsonl`: the 73 function lines, ready
