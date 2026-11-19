#!/usr/bin/env python3
"""Step 1+2: find products whose "About this product" text is empty and gather what is known about them.

Usage: python3 gather_facts.py            # writes targets.jsonl (one line per product, all the facts)

Read-only. A product is a target when the About text, computed exactly like blocks/bp-product-info.liquid
(common.split_description), has no words. Products that already have beauty.description_ai are still
listed (so the file is the full picture); write_descriptions / the loader decide what is new.
"""
import json, os, sys
from common import HERE, split_description
from shopify_api import gql, paginate

LIST = '''query($cursor: String) { products(first: 100, after: $cursor) { nodes {
  id handle title status tags descriptionHtml
  ai: metafield(namespace: "beauty", key: "description_ai") { value }
} pageInfo { hasNextPage endCursor } } }'''
DETAIL = '''query($ids: [ID!]!) { nodes(ids: $ids) { ... on Product {
  id productType vendor
  options { name values }
  variants(first: 50) { nodes { title } }
  status_mf: metafield(namespace: "beauty", key: "ingredient_status") { value }
  unmatched: metafield(namespace: "beauty", key: "ingredients_unmatched") { value }
  c_ing: metafield(namespace: "custom", key: "ingredients") { value }
  c_how: metafield(namespace: "custom", key: "how_to_use") { value }
  c_det: metafield(namespace: "custom", key: "details") { value }
  list: metafield(namespace: "beauty", key: "ingredient_list") { references(first: 200) { nodes { ... on Metaobject {
    handle name: field(key: "name") { value } functions: field(key: "functions") { references(first: 10) { nodes { ... on Metaobject { n: field(key: "name") { value } } } } }
    description: field(key: "description") { value } } } } }
} } }'''


def main():
    targets = []
    total = 0
    for p in paginate(LIST, ['products']):
        total += 1
        about, how, ing = split_description(p['descriptionHtml'])
        if about:
            continue
        targets.append({'id': p['id'], 'handle': p['handle'], 'title': p['title'], 'status': p['status'],
                        'tags': p['tags'], 'how_to_use': how, 'ingredients_in_description': ing,
                        'existing_ai': (p['ai'] or {}).get('value')})
    by_id = {t['id']: t for t in targets}
    ids = list(by_id)
    for i in range(0, len(ids), 5):
        for n in gql(DETAIL, {'ids': ids[i:i + 5]})['nodes']:
            t = by_id[n['id']]
            t['options'] = [{'name': o['name'], 'values': o['values']} for o in n['options']]
            t['variants'] = [v['title'] for v in n['variants']['nodes']]
            t['ingredient_status'] = (n['status_mf'] or {}).get('value')
            t['ingredients_unmatched'] = json.loads((n['unmatched'] or {}).get('value') or '[]')
            t['custom_ingredients'] = (n['c_ing'] or {}).get('value') or ''
            t['custom_how_to_use'] = (n['c_how'] or {}).get('value') or ''
            t['custom_details'] = (n['c_det'] or {}).get('value') or ''
            t['ingredient_list'] = []
            for m in ((n['list'] or {}).get('references') or {}).get('nodes', []):
                t['ingredient_list'].append({
                    'name': (m['name'] or {}).get('value'),
                    'functions': [f['n']['value'] for f in ((m['functions'] or {}).get('references') or {}).get('nodes', []) if f.get('n')],
                    'description': (m['description'] or {}).get('value') or ''})
    with open(os.path.join(HERE, 'targets.jsonl'), 'w', encoding='utf-8') as f:
        for t in targets:
            f.write(json.dumps(t, ensure_ascii=False) + '\n')
    print('%d products read, %d with no About text -> targets.jsonl' % (total, len(targets)))


if __name__ == '__main__':
    main()
