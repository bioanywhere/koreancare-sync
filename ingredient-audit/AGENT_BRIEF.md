# Ingredient audit: brief for one chunk

You are running one chunk of a READ-ONLY ingredient audit for the Shopify store "Beauty Planner"
(vhy00t-a5.myshopify.com), about 3,400 K-beauty products dropshipped from a supplier called Hypercape.
This is step 1 toward a structured ingredient database. Progress lives in this repository
(/home/user/hammockpreneur) under `ingredient-audit/`, on the branch that is already checked out.

## Hard rules
- Do not change anything in the Shopify store. Use only `mcp__Shopify__graphql_query`
  (load it with ToolSearch `select:mcp__Shopify__graphql_query`). Never call a mutation. Never pass `store`.
- Do not ask the user anything. If blocked, append what happened (with the date) to
  `ingredient-audit/BLOCKED.md`, commit, push, and stop.
- Stay on the current git branch. Do not create branches or pull requests.

## State
`ingredient-audit/state.json`: {"cursor": <string or null>, "products_done": <int>, "finished": <bool>}.
If it is missing, start with cursor null and products_done 0. If finished is true, do nothing and say so.

## This chunk: up to 400 products, in pages of 50
Query (tool top-level `first` = 50, top-level `after` = the cursor, omitted when null):

    query($first:Int!,$after:String){ products(first:$first, after:$after, sortKey:ID){ nodes{ id handle title tags ingredients: metafield(namespace:"custom", key:"ingredients"){ value } } pageInfo{ hasNextPage endCursor } } }

The ingredient text usually starts with a header line "Full Ingredients" followed by a comma-separated
list of cosmetic ingredient (INCI) names. Titles look like "[Brand] Product name".

For each page, append one JSON line per product to `ingredient-audit/parsed/products.jsonl`:

    {"id": "...", "handle": "...", "brand": "<text inside the leading [ ] of the title>", "tags": [...], "status": "ok" | "missing" | "unparseable", "raw": "<ingredient text exactly as returned, or null>", "ingredients": ["name 1", "name 2", ...]}

Parsing rules: drop the "Full Ingredients" header; split on commas that are NOT inside parentheses and
not between digits (keep "1,2-Hexanediol" and "Caprylic/Capric Triglyceride" whole); trim whitespace;
keep the supplier's spelling and order exactly; do not correct, translate, merge or invent names.
status is "missing" when there is no ingredient text, "unparseable" when the text is not an ingredient
list (keep raw, leave ingredients empty). Copy text exactly from the tool output. Write valid JSON
(a small script that takes your lines and validates them with a JSON parser is a good idea).

After each page, update state.json with the new endCursor and products_done, then `git commit`.
At the end of the chunk, `git push -u origin HEAD` (retry up to 4 times with backoff on network errors).

## When hasNextPage is false (audit complete)
Write a script (Python or jq) that reads products.jsonl and produces:
- `ingredient-audit/ingredient_counts.tsv`: every distinct ingredient name (compared case-insensitively,
  whitespace-collapsed) with the number of products it appears in, most common first.
- `ingredient-audit/REPORT.md` for a non-technical store owner: products read; how many have a usable
  list, how many are missing or unparseable (break missing down by tag and by brand, top 15 each);
  number of distinct names; the 40 most common ingredients with counts; how many names appear once;
  list length (min, median, max); and a section "Likely duplicates and messy names" with concrete
  examples the script detects mechanically (names differing only by case, punctuation or spacing;
  names containing Water/Aqua/Eau; entries over 80 characters; entries with digits and "%";
  entries that look like marketing text). Take every count from the script, not from memory.
  State plainly that names were transcribed by an AI assistant and may contain occasional copying
  errors, and that no names were normalised.
Commit the script too, set finished to true in state.json, commit and push.

## Report back
Two or three sentences: products processed this chunk, total so far, finished or not, and any problems.
