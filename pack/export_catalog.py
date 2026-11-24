#!/usr/bin/env python3
"""Read every product and variant from Shopify into pack/data/catalog.jsonl (one product per line).

    python3 pack/export_catalog.py

Fields kept: what the capacity audit reads (titles, variant options, SKU, weight, description, type, tags, the
supplier's custom.* text fields and the pack.* and refill.* metafields already stored). Read-only.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'ingredient-audit', 'normalized', 'load'))
from shopify_api import paginate  # noqa: E402

Q = '''query($cursor: String) { products(first: 15, after: $cursor) { pageInfo { hasNextPage endCursor } nodes {
  id handle title status vendor productType tags descriptionHtml
  options { name values }
  kind: metafield(namespace: "beauty", key: "product_type") { value }
  how: metafield(namespace: "custom", key: "how_to_use") { value }
  pack: metafields(namespace: "pack", first: 20) { nodes { key value } }
  refill: metafields(namespace: "refill", first: 20) { nodes { key value } }
  variants(first: 100) { nodes { id title sku price barcode selectedOptions { name value }
    inventoryItem { measurement { weight { value unit } } }
    pack: metafields(namespace: "pack", first: 20) { nodes { key value } }
    refill: metafields(namespace: "refill", first: 20) { nodes { key value } } } } } } }'''

def main():
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    n = v = 0
    out = os.path.join(HERE, 'data', 'catalog.jsonl')
    with open(out + '.tmp', 'w', encoding='utf-8') as f:      # the old export stays in place if the read fails
        for p in paginate(Q, ['products']):
            p['variants'] = p['variants']['nodes']
            f.write(json.dumps(p, ensure_ascii=False) + '\n'); n += 1; v += len(p['variants'])
    os.replace(out + '.tmp', out)
    print('products: %d, variants: %d' % (n, v))

if __name__ == '__main__':
    main()
