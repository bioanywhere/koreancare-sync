# Pack data: capacity, quantity and packaging of every variant

Structured size data for every product variant, stored in Shopify metafields (namespace `pack`). It is the data
foundation for refill estimates, routine subscriptions and replenishment recommendations: those features read
`pack.total` / `pack.unit` / `pack.pieces`, never the product title.

## Metafields

On each **variant** (the source of truth):

| Key | Type | Meaning | Example: "25g*10ea" sheet mask |
|---|---|---|---|
| `pack.amount` | decimal | net content of ONE item | 25 |
| `pack.unit` | text (`ml`, `g`) | unit of amount and total | g |
| `pack.items` | integer | identical items in the pack | 10 |
| `pack.total` | decimal | total net content (amount x items, or the sum of a kit's parts) | 250 |
| `pack.pieces` | integer | single-use pieces in the whole pack | 10 |
| `pack.piece_type` | text | `sheet`, `pad`, `patch`, `pair`, `capsule`, `ampoule`, `stick`, `piece` | sheet |
| `pack.packaging` | text | `single`, `multipack`, `kit`, `refill-included` | multipack |
| `pack.label` | text | standard wording | 25 g x 10 sheets (250 g) |
| `pack.source` | text | `option`, `variant`, `title`, `description` (the listing) or `research` | option |
| `pack.source_text` | text | the size exactly as the source writes it | 25g*10ea |
| `pack.source_url` | url | page that states the size (researched sizes only) | |
| `pack.confidence` | text | `high` or `medium` | high |

A pad jar "165ml. 75 pads" is amount 165, items 1, total 165, pieces 75. A product with no net content but a count
("10 sheets", "2 lenses") has pieces only. Fields that do not apply are left empty.

On each **product** (a summary for themes and reports): `pack.label`, `pack.unit`, `pack.total`, `pack.pieces`,
`pack.piece_type` (filled when every variant has the same size), `pack.uniform` (boolean) and `pack.status`:
`complete` (every variant has a size), `partial`, `unknown` (no size found), `not-applicable` (K-pop albums, tools,
nails: no net content).

All definitions are readable by the storefront (theme Liquid: `variant.metafields.pack.total.value`).

## Where the values come from

1. The variant's `SIZE` option, 2. its other option values, 3. the product title, 4. an explicit statement in the
description ("Volume: 50ml"). The first source that states a size wins; agreeing sources fill each other in
("10ea" + "25g" in the title). `parse_pack.py` reads the texts; its test list documents every shape handled.
5. Web research (`research/`), only where the listing states no size, states only a count, or contradicts itself
(SIZE option vs title). Each researched size has a source URL and the size text copied from the page; see
`research/BRIEF.md` for the rules. A researched size never replaces a clear size from the listing.

Confidence is `medium` for: sizes taken from the description, converted from oz, read from a typo unit, pads/patches
written as "150ml*60ea" (read as one 150 ml jar of 60), every researched size that does not come from the brand or the supplier (retailer and database pages), and count-only records.

Known supplier quirks handled: "100hl / 300hL / 700dL" are VT Reedle Shot strengths, not sizes; numbers in product
names ("Atobarrier 365 Capsule Toner", "Glow 333 Capsule Cream") are not counts; the weight of a tool is not net
content. Variant shipping weights are 0 for the whole catalogue (the supplier does not send them); `pack` does not
replace shipping weight.

## Run

    python3 pack/export_catalog.py        # read all products and variants (and the pack.* values now in Shopify)
    python3 pack/audit_pack.py            # parse; writes data/audit.jsonl, prints what needs research
    python3 pack/apply_pack.py            # dry run: totals and the diff against Shopify
    python3 pack/apply_pack.py --write    # write the diff (only namespace pack)
    python3 pack/define_metafields.py     # once: create the definitions

Re-runnable. For new supplier imports run the first four after the daily ingredient sync: unchanged values are
skipped. `data/final.jsonl` has one row per variant; `data/report.json` the totals; `REVIEW.md` the open cases.
`overrides.json` holds hand corrections (handle -> rule, with the reason).
