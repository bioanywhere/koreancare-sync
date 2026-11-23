# Supplier descriptions with blocks under the wrong headings (Nov 2026)

`find_misplaced.py` scans every product description (storefront export) and reads each paragraph on its own content
(ingredient list / directions / warnings). `fix_misplaced.py` holds the hand-checked repair for each case found and
computes the ingredient metafields with the sync's own parser and matcher (sync/sync.py `Rules`).

Applied 2026-11-23 through the Shopify connector (the direct Admin token was returning 401):
- 17 product descriptions repaired: directions moved under "How to use", warnings moved into a "Caution" block just
  before "How to use" (shown in the About text), ingredient lists moved under "Ingredients", and another shop's
  pasted web listing removed from one product (Blithe Patting Splash Mask).
- custom.ingredients / custom.how_to_use set to the corrected text (custom.how_to_use removed where the supplier gave
  only warnings).
- 6 products that showed no ingredients now link them: Abib Heartleaf Calming Toner (23), theSAEM Cell Renew Bio
  Eye Cream (38, partial), theSAEM Iceland Aqua Gel Cream (57, partial), COSRX Propolis Honey Overnight Mask (22),
  Blithe Patting Splash Mask (23), Unleashia Luv Hug Velvet Tint (26).
- 3 ingredient records created (CosIng-verified): Eryngium Maritimum Callus Culture Filtrate, Mesembryanthemum
  Crystallinum Extract, Sorbitan Tristearate (logged in sync/new_ingredients.tsv).

`backup.jsonl` has every description and custom.* value as it was before; writing those back undoes the repair.
`plan.jsonl` has what was written.

Not fixable from the supplier data: 198 cosmetic products have no ingredient list anywhere in their description, and
207 products have no directions at all (43 descriptions are almost empty).
