# Ingredient sync (step 9)

One command keeps the ingredient data in Shopify current while the supplier (Hypercape) keeps adding and changing
products. It needs only shell access and the Admin API token that the network proxy injects (the token is in no
file; scripts send the placeholder header value `proxy-injected`).

    python3 ingredient-audit/sync/sync.py run --activate-drafts     # the daily run
    python3 ingredient-audit/sync/sync.py run --dry-run             # read and plan only; writes nothing to Shopify
    python3 ingredient-audit/sync/sync.py run --full                # look at every product, not only recently updated ones
    python3 ingredient-audit/sync/sync.py run --recompute           # also re-check products whose text did not change
    python3 ingredient-audit/sync/sync.py selftest                  # read-only proof that the rules still reproduce the stored data
    python3 ingredient-audit/sync/sync.py mark-index-uploaded       # after the A-Z file was put into the theme

Exit status 0 = no errors, 1 = at least one error (details in `last_run.md` and on screen).

## What a run does

1. **Finds products that need work.** A product needs work when `beauty.ingredients_source_hash` is missing or is
   not the hash of its current source text. Source text = `custom.ingredients`; only when that is empty, the text
   under the "Ingredients" heading of the description. Normally only products updated since the last good run are
   read (15 minutes overlap); the first run, `--full`, and automatically one run every 7 days read all products.
2. **Parses and matches** the text with the existing rules, imported from the earlier steps and not copied:
   `normalized/normalize.py` (parser, CosIng copy, `manual_aliases.tsv`), `load/apply_owner_decisions.py`
   (colourant merges CI 77891 / 77947 / 77480 and "CI 77491/Iron Oxide Red"; AHA, BHA, PHA, LHA stay unmatched;
   candidates and plain colour names such as "Red 202" get no record) and `load/build_load_files.py` (field
   formats, the 128-entry limit of the unmatched list). Contact lenses (`colorlens`) are not parsed, as before.
3. **Creates `ingredient` records** only for CosIng-verified ingredients that have none: ACTIVE, verification
   status "verified", INCI name, CAS number, functions, source link, restriction note and today's review date as
   in step 4; description, concerns and editorial status empty. The name is the INCI name written the step-8 way
   ("PEG-10 Dimethicone"); supplier additions in brackets are not copied into names. A function record is
   created if CosIng names a function no record exists for. Everything created is logged in `new_ingredients.tsv`.
   Existing records are not edited (apart from point 6), so a new supplier spelling is not added to "Also listed as".
4. **Writes the four product fields** (`ingredient_list`, `ingredients_unmatched`, `ingredient_status`,
   `ingredients_source_hash`) for products whose values differ. A list that became empty is removed from the
   product (the old loader left stale values). Before/after values of every written product go to `changes.jsonl`.
5. **`--activate-drafts`**: for DRAFT products in the supplier's shape (vendor `vhy00t-a5`, title starts with
   "["): adds the internal tags for regulated items, sets the status to ACTIVE, and tries to publish to the Online
   Store. Tag rule, read off the 44 products tagged before: category tag `colorlens` gets `regulated` +
   `regulated-contact-lens`; `innerbeauty` gets `regulated` + `regulated-supplement`. Without the flag drafts are
   only counted.
6. **Refreshes `product_count` / `products`** on ingredient records (`products/build_ingredient_products.py`,
   only records whose values changed are written).
7. **Rebuilds the A-Z file** `index/bp-ingredients-index.json` and reports "theme index asset is stale by N
   entries" (compared with `theme_index_uploaded.json`, the copy last put into the theme).
8. **Reports**: `last_run.md` (overwritten), one line appended to `runs.log`, `state.json` (time of the last good
   scan; only advanced when a run had no errors), `needs_publish.tsv` (ACTIVE products not on the Online Store).

Nothing is ever deleted except a product's own stale `beauty.*` list value. Titles, descriptions, vendors, prices,
inventory, collections, menus and the `custom.*` supplier fields are never written. Orders, customers and
discounts are never read.

## What it cannot do with the token alone

| Task | Why | What to do |
|---|---|---|
| Publish a product to the Online Store | The token lacks the `write_publications` scope (Shopify answers "Access denied for publishablePublish"; it also lacks `read_publications`). Setting ACTIVE and tagging work. | Products end up ACTIVE but invisible and are listed in `needs_publish.tsv` and `last_run.md`. Publish them in the admin (Products > select > "Include in sales channels") or in a session with the Shopify connector: `publicationUpdate(id: "gid://shopify/Publication/217905037383", input: {publishablesToAdd: [...]})`, at most 50 ids per call. Then run the sync again so the counts include them. If the scope is ever added to the token, the sync publishes by itself. |
| Put the A-Z file into the theme | The token has no theme scope. | In a session with the connector: run the generated `theme_index_patch.sh` with the theme tool on theme `gid://shopify/OnlineStoreTheme/161928380487` (it changes only the lines that differ and saves only if the result is byte-identical to the local file), or the full `index/chunks/part-NN.sh`; commit the theme; then `sync.py mark-index-uploaded` and commit that. Or upload the file in the admin (Online Store > Themes > Edit code > Assets). That theme is the live theme: a committed file reaches visitors only when the theme is published. Until then only the small numbers on the A-Z page are behind; ingredient pages and product pages are always current. |

## Recovering

- **A run stopped half-way or reported errors**: run it again. Products whose hash was not written are picked up
  again; record creation is "create or update by handle", so nothing is duplicated. `state.json` is not advanced
  by a failed run. If in doubt, `run --full`.
- **A product got wrong values**: `changes.jsonl` has its values before and after (ingredient ids before, handles
  after). If the supplier text is right and the rules are wrong, fix the rule or add an alias (with a note) in
  `normalized/manual_aliases.tsv`, check with `selftest` what else that changes, then `run --recompute`.
- **`selftest` reports differences** although no rule was changed: stop and look; something edited the reference
  files or the stored data. It must report 0 (it did on 2026-11-19: 3,401 products).
- **State file lost or wrong**: delete `state.json`; the next run scans everything.
- **`ModuleNotFoundError: requests`**: `pip install requests`.
- **A wrongly created ingredient record**: set it to draft in the admin (Content > Metaobjects); the sync never
  deletes records. It will warn when a product still links to a record that is not active.

## First run, 2026-11-19

- Backlog: 9 supplier drafts, none with a hash; plus 3 active products with no `custom.ingredients` but an
  ingredient list in the description (the step-1 audit read only `custom.ingredients`; all other 3,389 hashes
  were up to date). `selftest` beforehand: recomputed values equal the stored ones for all 3,389.
- 12 products written (8 complete, 2 partial, 2 missing), 3 new records (Dimethylimidazolidinone Rice Starch,
  Myristyl Nicotinate, Stearyl Heptanoate), 9 drafts set to ACTIVE (one in a first test, 8 by the run), no
  regulated items among them. Publishing was done through the Shopify connector because the token cannot.
- Counts refreshed on 58 + 164 ingredient records; A-Z file (3,084 entries) saved into the theme, not published.
- The run with `--only 9187956162631` in `runs.log` / `changes.jsonl` was a test of the clearing of stale lists
  (test values written to one product and removed again by the sync seconds later).
