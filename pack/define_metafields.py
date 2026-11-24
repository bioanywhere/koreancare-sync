#!/usr/bin/env python3
"""Create the pack.* metafield definitions (variant and product). Re-runnable: existing ones are left alone.

    python3 pack/define_metafields.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql  # noqa: E402

PIECES = ['sheet', 'pad', 'patch', 'pair', 'capsule', 'ampoule', 'stick', 'piece']
choices = lambda vals: [{'name': 'choices', 'value': __import__('json').dumps(vals)}]
VARIANT = [
    ('amount', 'Pack: net content per item', 'number_decimal', 'Net content of ONE item, in the unit of pack.unit. 25 for "25 g x 10 sheets".', None),
    ('unit', 'Pack: unit', 'single_line_text_field', 'Unit of pack.amount and pack.total.', choices(['ml', 'g'])),
    ('items', 'Pack: items in pack', 'number_integer', 'How many identical items the pack holds (bottles, tubes, pouches, sheets with their own net content). 1 for a single product.', None),
    ('total', 'Pack: total net content', 'number_decimal', 'Total net content of the pack: amount x items, or the sum of the parts of a kit.', None),
    ('pieces', 'Pack: single-use pieces', 'number_integer', 'Single-use pieces in the whole pack (sheets, pads, patches, capsules). Empty for products used by amount.', None),
    ('piece_type', 'Pack: piece type', 'single_line_text_field', 'What pack.pieces counts.', choices(PIECES)),
    ('packaging', 'Pack: packaging', 'single_line_text_field', 'single = one item; multipack = several identical items; kit = different items sold together; refill-included = item plus its refill.', choices(['single', 'multipack', 'kit', 'refill-included'])),
    ('label', 'Pack: size label', 'single_line_text_field', 'Standard wording of the size, e.g. "25 g x 10 sheets (250 g)".', None),
    ('source', 'Pack: source', 'single_line_text_field', 'Where the size comes from: option, variant, title, description (the store listing) or research (a web source, see pack.source_url).', choices(['option', 'variant', 'title', 'description', 'research'])),
    ('source_text', 'Pack: source text', 'single_line_text_field', 'The size exactly as the source writes it.', None),
    ('source_url', 'Pack: source page', 'url', 'Page that states the size, for researched sizes.', None),
    ('confidence', 'Pack: confidence', 'single_line_text_field', 'high = stated by the listing without contradiction, or by the brand / two sources; medium = one retailer or database, or taken from the description.', choices(['high', 'medium'])),
]
PRODUCT = [
    ('label', 'Pack: size', 'single_line_text_field', 'Size of the product. One label when every variant has the same size, otherwise the range.', None),
    ('unit', 'Pack: unit', 'single_line_text_field', 'Unit of pack.total (when all variants share it).', choices(['ml', 'g'])),
    ('total', 'Pack: total net content', 'number_decimal', 'Total net content, when every variant has the same. See the variants otherwise.', None),
    ('pieces', 'Pack: single-use pieces', 'number_integer', 'Single-use pieces in the pack, when every variant has the same.', None),
    ('piece_type', 'Pack: piece type', 'single_line_text_field', 'What pack.pieces counts.', choices(PIECES)),
    ('uniform', 'Pack: same size for all variants', 'boolean', 'True when every variant has the same pack data.', None),
    ('status', 'Pack: audit status', 'single_line_text_field', 'complete = every variant has a size; partial = some do; unknown = no size found; not-applicable = product type without net content.', choices(['complete', 'partial', 'unknown', 'not-applicable'])),
]
M = '''mutation($d: MetafieldDefinitionInput!) { metafieldDefinitionCreate(definition: $d) {
  createdDefinition { id } userErrors { code message } } }'''

def main():
    made = kept = 0
    for owner, defs in (('PRODUCTVARIANT', VARIANT), ('PRODUCT', PRODUCT)):
        for key, name, typ, desc, val in defs:
            d = {'namespace': 'pack', 'key': key, 'name': name, 'type': typ, 'description': desc, 'ownerType': owner,
                 'access': {'storefront': 'PUBLIC_READ'}}
            if val:
                d['validations'] = val
            r = gql(M, {'d': d})['metafieldDefinitionCreate']
            if r['userErrors']:
                if any(e['code'] == 'TAKEN' for e in r['userErrors']):
                    kept += 1
                else:
                    print('ERROR', owner, key, r['userErrors']); return 1
            else:
                made += 1
    print('definitions created: %d, already there: %d' % (made, kept))

if __name__ == '__main__':
    sys.exit(main())
