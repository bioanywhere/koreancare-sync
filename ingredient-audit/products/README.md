# Products on ingredient pages (step 8B)

Each `ingredient` record has two fields that the ingredient page reads:

- `product_count`: how many active online-store products contain the ingredient (always the true number).
- `products`: those products, newest first, at most 128 (Shopify's limit for a list of products).

Shopify does not fill these by itself. They are calculated from every product's `beauty.ingredient_list`.

## When to re-run

After any of these, the numbers and lists on the ingredient pages are out of date until you re-run:

- new products were linked to ingredients (for example after a supplier import was processed),
- products were published, unpublished, archived or deleted,
- an ingredient record was set to draft or merged.

## How

    python3 build_ingredient_products.py plan      # says how many records would change; writes nothing
    python3 build_ingredient_products.py load      # writes only the records that changed
    python3 build_ingredient_products.py verify    # must end with "records whose stored values differ: 0"
    python3 build_ingredient_products.py check salicylic-acid aqua     # optional independent count for some handles

Then, so the A–Z page shows the new counts: `python3 ../index/build_index.py` and put the file into the theme
(see ../index/README.md).

A full run reads about 3,400 products and 3,100 ingredient records and takes a few minutes. Only the two fields
above are written; products are only read. The ingredient pages update at once (no theme change needed).
