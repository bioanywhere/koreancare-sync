# How to use text check (Nov 2026)

`audit_howto.py` reads every product's How to use text exactly as the product page does (after the "How to use"
heading, up to "Ingredients") and sorts it: directions / directions mixed with a warnings block / warnings only /
ingredient list / web junk / foreign text / empty / no directions / no How to use at all. `fix_howto.py` holds the
hand-checked fixes.

Applied 2026-11-23 with the Admin API (22 products):
- warnings split out of the directions into the "Caution" block (just before How to use): 13 products
- directions rewritten where the supplier text was cut off, a copy of the marketing text, a storage note or a
  description of the product: Mary&May eye cream, Sulwhasoo Overnight Vitalizing Mask, Round Lab Dokdo Pad, COSRX
  The Retinol 0.3 Cream (directions as on The Retinol 0.1 Cream)
- leftover marketing fragments removed in front of the directions: Aestura foaming cleanser and cleansing milk, Purito
  oat cleanser, Rovectin cream (skin-type line moved to the description)
- Haruharu black rice oil: ingredient list and Key Ingredients block moved out of the directions
- theme: assets/bp-howto.css keeps the supplier's line breaks (white-space: pre-line), so steps show one per line
  (332 products have steps on separate lines inside one paragraph)

Result: 3,101 products show directions, 18 short ones the word list does not recognise (checked by hand, fine),
282 products have no How to use from the supplier (nothing to show).

Backups of every description before the change: howto_backup.jsonl, howto_backup_2.jsonl.
