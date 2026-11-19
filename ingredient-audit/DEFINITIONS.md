# Shopify definitions for the ingredient database (created 2026-11-19)

Metaobject definitions
- ingredient            gid://shopify/MetaobjectDefinition/41247670343
- ingredient_function   gid://shopify/MetaobjectDefinition/41247572039
- skin_concern          gid://shopify/MetaobjectDefinition/41247604807
- skin_type             gid://shopify/MetaobjectDefinition/41247637575

Ingredient fields: name, inci_name, synonyms, cas_number, functions, description, concerns,
skin_types, cautions, regulatory_notes, source_urls, verification_status
(verified | inferred | unreviewed), last_reviewed, pairs_well_with, use_with_care_with.

Product metafield definitions (namespace `beauty`)
- ingredient_list          list.metaobject_reference -> ingredient (declared order)
- ingredients_unmatched    list.single_line_text_field
- ingredient_status        complete | partial | missing
- ingredients_source_hash  single_line_text_field

Supplier fields left untouched: custom.ingredients, custom.details, custom.how_to_use.
Step 6 added `editorial_status` (none | ai_draft | reviewed) to ingredient; 9 skin_concern and 5 skin_type records; 200 AI-drafted descriptions (see enrichment/ENRICHMENT_REPORT.md).
Step 7: `synonyms` now holds a cleaned display list (raw supplier spellings are in synonyms/synonyms_backup.jsonl; see synonyms/SYNONYMS_REPORT.md); A–Z index page at /pages/ingredients-a-z (see index/README.md).
Loaded 2026-11-19: 73 ingredient_function and 3,081 ingredient records; all 3,392 products linked (see normalized/LOAD_REPORT.md).
Step 8: `name` corrected on 85 ingredient records (handles unchanged; see names/NAMES_REPORT.md). Two fields added to ingredient: `product_count` (number_integer, true number of active online-store products containing the ingredient) and `products` (list.product_reference, the newest of them, at most 128 = Shopify's list limit). Both are filled by products/build_ingredient_products.py and must be refreshed after new products are linked (see products/README.md and products/PRODUCTS_REPORT.md).
Step 9: `sync/sync.py run` keeps all of the above current for new and changed supplier products (see sync/README.md; daily unattended run: sync/SCHEDULED_PROMPT.md). The source text for the hash is custom.ingredients, or the description's Ingredients part when that is empty.
Step 10: `editorial_status` has a fourth choice, `ai_source_checked` (checked by AI against public references; `reviewed` stays for a human). 348 ingredients carry it (the 200 of step 6 plus 148 more); their references are appended to `source_urls` after the CosIng link (see review/REVIEW_REPORT.md). Two product metafield definitions were added: `beauty.concerns` (list.metaobject_reference -> skin_concern, gid://shopify/MetafieldDefinition/577088323655) and `beauty.skin_types` (list.metaobject_reference -> skin_type, gid://shopify/MetafieldDefinition/577088356423), filled together with the tags `concern-<handle>` / `skin-<handle>` by concerns/build_product_concerns.py. 14 smart collections on those tags (`skin-concern-<handle>`, `skin-type-<handle>`) and a "Skin" item in the main menu (see concerns/CONCERNS_REPORT.md).
Step 11: product metafield definition `beauty.description_ai` (multi_line_text_field, "AI-written description", gid://shopify/MetafieldDefinition/577159790663, storefront access PUBLIC_READ): a short factual description written by AI for the 251 products whose supplier description has no "About" text. Filled by descriptions/descriptions.py from descriptions/product_descriptions.jsonl; shown by blocks/bp-product-info.liquid only when the supplier About text is empty, and used by snippets/meta-tags.liquid for the meta description of those products (theme saved, not published). Supplier fields are untouched (see descriptions/DESCRIPTIONS_REPORT.md).
