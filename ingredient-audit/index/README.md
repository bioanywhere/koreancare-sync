# Ingredients A–Z index (step 7B)

The page https://<store>/pages/ingredients-a-z lists every active `ingredient` entry and links to
`/pages/ingredients/<handle>`. Liquid cannot comfortably page through 3,081 metaobject entries, so the list is
a small data file in the theme that a script on the page reads.

| Piece | Where |
|---|---|
| Data file | theme `assets/bp-ingredients-index.json` (copy in this folder: `bp-ingredients-index.json`) |
| Section (markup, script, all texts as settings) | theme `sections/bp-ingredient-index.liquid` |
| Styles | theme `assets/bp-product.css` (classes `.bp-idx*`, plus `.bp-ing__back` for the link on ingredient pages) |
| Template | theme `templates/page.ingredients-index.json` |
| Page | "Ingredients A–Z", handle `ingredients-a-z`, template suffix `ingredients-index` |
| Menu | `beauty-planner-main` > Ingredients > "All ingredients A–Z" (last child) |
| Link on ingredient pages | `sections/bp-ingredient.liquid`, settings "Link to the A–Z index" and "A–Z index page" |

## Data file format

One entry per line, sorted by name:

    {"count":3081,"described":200,"items":[
    ["1,2-Hexanediol","",1,2641],
    ["Abelmoschus Esculentus (Okra) Fruit Extract","abelmoschus-esculentus-fruit-extract",0,2],
    ["Abies Sibirica Oil","",0,4],
    ...
    ]}

- 1st element: the name shown.
- 2nd element: the handle. Left out (or `""`) when it is simply the name in lower case with every run of
  other characters turned into `-`; the page script rebuilds it the same way.
- 3rd element `1`: the entry has a description (shown in a heavier weight in the list); `0` when it has none
  but a 4th element follows.
- 4th element: number of products that contain the ingredient (the record's `product_count`), shown as a small
  number after the name. Run `../products/build_ingredient_products.py load` first so the counts are current.

## When ingredients change (added, renamed, description added)

The page does not update by itself. To refresh it:

1. `python3 build_index.py` reads all active entries from Shopify (read-only) and rewrites
   `bp-ingredients-index.json` and `chunks/part-NN.sh`.
2. Put the new file into the theme as `assets/bp-ingredients-index.json`. Either
   - upload it in the Shopify admin (Online Store > Themes > Edit code > Assets > replace the file), or
   - with the theme tool, run each `chunks/part-NN.sh` in order (each is under the tool's 65,536-character
     limit; `--limit 28000` cuts smaller chunks). The last chunk prints the entry count; it must equal the
     number `build_index.py` printed. `wc -c` of the theme file must equal the size of the local file.
3. Save (commit) the theme and publish it.

`chunks/` is generated and not kept in git.

## Behaviour of the page

- Default view is letter A. Only one letter, or the search results (first 150), is drawn at a time.
- Search matches anywhere in the name, ignores case, and also ignores spaces, hyphens and punctuation
  ("sodiumhyaluronate" finds "Sodium Hyaluronate", "1 2 hexanediol" finds "1,2-Hexanediol"). `?q=niacin` in the address pre-fills the search; `#C` opens a letter.
- Names that start with a digit or another character are under "#".
- Without JavaScript the page shows the heading, the search box and a link to the store search.
