# Routines

Two scripts in this folder.

| Script | What it does | Writes to Shopify |
|---|---|---|
| `build_routine_review.py` | The classifier. Sorts every product into a kind (cleanser, toner, essence, sheet mask ...) from its title and supplier tags and writes `routine_products.csv` and the review files. | no |
| `apply_routine_tags.py` | Turns the classifier's kinds into our own `bp-` tags (steps, sub-steps, kinds, makeup groups, hair & body, "also", starter sets), plans the tag changes, writes the chip counts, and can apply them. | only with `--write` |

The tag scheme, the collections built on it and the theme that reads it are described in `IMPLEMENTATION.md`.

## Classify and tag new products

New Hypercape imports arrive with supplier tags only. Until they get `bp-` tags they are in no routine collection
(the product page label falls back to the old supplier-tag mapping, so it still shows a step). To tag them:

    # 1. dry run straight from Shopify (direct Admin API token): prints what would change
    python3 ingredient-audit/routines/apply_routine_tags.py apply

    # 2. write the bp- tag changes (tagsAdd; tagsRemove only for bp- tags that are no longer right)
    python3 ingredient-audit/routines/apply_routine_tags.py apply --write

    # 3. refresh the "For my skin" chip counts (shop metafield bp_routine.counts, read by the theme)
    python3 ingredient-audit/routines/apply_routine_tags.py counts --write

Both live modes read every product (id, handle, title, tags, status) with `../normalized/load/shopify_api.py`,
classify each with `build_routine_review.detect_type` plus the rules in `apply_routine_tags.py`, and compare with
the product's current `bp-` tags. The run is re-runnable: products that already carry the right tags are not
touched. It refuses to write if a product would end up in two main steps (or a step and Weekly care) or if an
active skin-care product would get no step.

Rules that keep the store safe:

- Only tags starting with `bp-` are ever added or removed. Supplier tags are never touched.
- Only ACTIVE products are tagged. Drafts (for example the PapaRecipe draft) are left exactly as they are and are
  picked up by the next run after they are activated.
- Duplicate listings are tagged like any other product (nothing is merged, hidden or deleted).

Suggested daily order, after the ingredient sync (`../sync/sync.py run --activate-drafts`), so that drafts it
activates are tagged the same day: `apply --write`, then `counts --write`.

## While the direct API token is broken

`apply` and `counts` need the direct Admin API token (it returns 401 at the moment). Without it:

    # plan from a classifier run (routine_products.csv), no network
    python3 ingredient-audit/routines/build_routine_review.py /path/to/snapshot.json
    python3 ingredient-audit/routines/apply_routine_tags.py plan --batches /tmp/routine-batches

`plan` writes `routine_tag_plan.csv` (every product: kind, planned `bp-` tags, tags to add and remove) and
`routine_counts.json` (the metafield value), prints totals and the invariant check, and with `--batches` writes
GraphQL mutation files (aliased `tagsAdd` / `tagsRemove`, 45 per file) that can be sent through the Shopify
connector one by one. The counts JSON goes into the shop metafield `bp_routine.counts` (type `json`) with
`metafieldsSet`.

## Files

| File | What |
|---|---|
| `routine_products.csv` | classifier output, one row per product |
| `routine_tag_plan.csv` | planned `bp-` tags per product and the diff against the tags read |
| `routine_counts.json` | products per routine collection and per "For my skin" concern (the theme metafield) |
| `ROUTINE_REVIEW.md` | the review that led to the redesign |
| `IMPLEMENTATION.md` | what was built: tags, collections, menu, theme |
