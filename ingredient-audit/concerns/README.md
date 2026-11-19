# Skin concerns and skin types on products (step 10C)

Each skin-care product can carry two lists that the storefront reads:

- `beauty.concerns`: up to 3 skin concerns (records of type `skin_concern`)
- `beauty.skin_types`: up to 2 skin types (records of type `skin_type`)

and matching tags `concern-<handle>` / `skin-<handle>`. The 14 collections under "Skin" in the main menu are
smart collections on exactly these tags, so a product appears in a collection as soon as it has the tag.

Shopify does not fill any of this by itself. `build_product_concerns.py` calculates it from the product's linked
ingredients (`beauty.ingredient_list`), its title, its tags and `custom.details`.

## When to re-run

- after new or changed products were linked to ingredients (the daily sync in `../sync/`): run it right after
  the sync, as the last step
- after an ingredient's concerns or skin types were changed (`../enrichment/load_enrichment.py load`)
- after the rule in the script was changed

## How

    python3 build_product_concerns.py run --dry-run   # shows the numbers and what would change; writes nothing
    python3 build_product_concerns.py run             # writes only the products that changed
    python3 build_product_concerns.py verify          # must end with "products whose stored labels or tags differ: 0"
    python3 build_product_concerns.py show <product-handle> ...   # explains why a product got its labels
    python3 build_product_concerns.py run --dry-run --sample 2    # also prints 2 products per category to read

It needs only the direct Admin API token (the same helper as the other scripts, `../normalized/load/shopify_api.py`).
A run reads about 3,400 products and 3,100 ingredient records (about two minutes) and then writes only the
differences. Running it twice in a row writes nothing the second time. It never sends anything except the two
fields and tags with the two prefixes; products that no longer qualify get the fields cleared and the tags removed.
Each run that wrote something adds a line to `last_run.log`.

## The rule, in plain language

1. **Only skin care is labelled.** A product needs a skin-care category tag (skincare, serum, cream, toner,
   maskpack, cleansing, suncare, bodycare, lipcare ...) and must not have a tag for make-up, hair, nails,
   contact lenses, supplements, tools, fragrance or K-pop goods. 2,557 of 3,401 products qualify today.
2. **Ingredient score.** For every concern, add up the product's ingredients that are linked to that concern.
   An ingredient counts 1.0 if it is among the first 5 linked ingredients on the label, 0.7 for places 6 to 10,
   0.4 for places 11 to 20 and 0.2 after that. Ingredients found in more than 20% of all products (glycerin,
   niacinamide, panthenol, sodium hyaluronate, adenosine ...) count half.
3. **A concern is given when**
   - the product **title** names it ("Brightening", "Pore", "Cica", "Barrier", "Retinol" ...), or
   - the ingredients alone score at least 2.0 (3.5 for dryness), or
   - the product's own description (`custom.details`) mentions it **and** the ingredients score at least 0.8
     (2.0 for dryness), or
   - the product has no linked ingredients and its description uses two different words for the concern.
4. **Cleansers, sun care and sets** never get a concern from ingredients alone, and get "Dryness" only from
   their title (a cleansing oil is full of plant oils without being a product for dry skin; a set mixes
   several ingredient lists).
5. **At most 3 concerns** are kept: the ones with the highest total of ingredient score and text.
6. **Skin types** come mostly from the product's own words: the title names the type, or the description says
   "dry skin", "oily skin", "sensitive skin", "combination skin", "normal skin" (not in a usage sentence such as
   "apply to clean, dry skin"). Ingredients alone need a score of 2.5. At most 2 are kept.

The word lists and all thresholds are at the top of the script.

## Changing the result for one product

There is no manual override. Tags `concern-*` and `skin-*` set by hand are removed at the next run. To change
a label, change the rule or the ingredient's links, then run again.
