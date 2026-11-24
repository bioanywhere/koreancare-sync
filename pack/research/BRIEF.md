# Pack size research brief

You are researching the net content (capacity) and pack quantity of K-beauty products for the store "beauty plan".
Read your target file `pack/research/targets_N.json` (N is given in your task). Each entry is one product:
`handle`, `title`, `brand`, `type`, `variants` (variant names; shades mostly), `why`:

- `missing`: the store listing states no size. Find the official net content.
- `partial`: the listing gives only a count (e.g. "2ea", "10ea"). Find the net content of ONE item (and what the
  count counts: cushions, ampoules, sheets, patches ...).
- `conflict`: the listing contradicts itself (`catalog_says` shows both values). Find which is right for the
  product as named in the title. If both sizes are real versions of the product, say so in `note` and report the
  one in the TITLE as the answer unless evidence shows the store sells the other.

## Rules
- Use web search and page fetches. Prefer, in this order: the brand's own site (global or Korean), a major
  retailer's product page (Olive Young Global, YesStyle, Stylevana, StyleKorean, Jolse, Sephora, Amazon listing by
  the brand), then INCIDecoder / other databases. Hypercape (the store's supplier, hypercape.com) is also acceptable.
- The size must be for the exact product (same line, same name). Shades of one product share a size; if a variant
  is a different size, report it under `variants`.
- Never guess and never infer from similar products. If you cannot find a page that states the size, set
  `found: false`.
- Copy the size text exactly as the source writes it in `size_text` (e.g. "3.3g / 0.11 oz", "15g x 2 (refill included)").
- Spend at most about 4 searches/fetches per product; then move on.

## Output
Write `pack/research/result_N.json` (same N): a JSON list, one object per product, in the target order:

    {"handle": "...", "found": true,
     "amount": 3.3,            # net content of ONE item, number
     "unit": "g",              # "ml" or "g"
     "items": 1,               # identical items in the pack (2 for "15g x 2", cushion + refill = 2)
     "pieces": null,           # single-use pieces in the whole pack (sheets, pads, patches, ampoules), else null
     "piece_type": null,       # "sheet" | "pad" | "patch" | "pair" | "capsule" | "ampoule" | "piece" | null
     "size_text": "3.3g",      # verbatim from the source
     "source_url": "https://...", "source_type": "brand" | "retailer" | "database" | "supplier",
     "confidence": "high" | "medium",   # high: brand or 2 agreeing sources; medium: one retailer/database
     "variants": null,         # or {"<variant name>": {"amount":..,"unit":..,"items":..}} when sizes differ by variant
     "note": ""}

For kits with different parts, put the parts in `note` (e.g. "toner 150ml + emulsion 50ml + cream 30ml"), set
`amount`/`unit` to null and `found: true` if a source lists them.
For `found: false` give `handle`, `found`, and a short `note` on what you tried.

Write the file with valid JSON (no comments). Do not edit any other file and do not commit. When done, reply with
one line: how many found / not found.
