#!/usr/bin/env python3
"""Tag every subscribe-eligible product `bp-refill` (and remove the tag where it no longer applies).

    python3 refill/tag_eligible.py [--write]

Why a tag: selling plans belong to the Shopify Subscriptions app, and only that app (or the Shopify admin) may add
products to its plan. The tag lets the owner filter the product picker in the app ("Tagged with bp-refill") and
add the right products in a few clicks. Reads refill/data/refill.jsonl and pack/data/catalog.jsonl.
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'ingredient-audit', 'normalized', 'load'))
TAG = 'bp-refill'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    want = {json.loads(l)['product_id'] for l in open(os.path.join(HERE, 'data', 'refill.jsonl')) if (json.loads(l)['refill'] or {}).get('eligible')}
    have = {p['id'] for p in map(json.loads, open(os.path.join(ROOT, 'pack', 'data', 'catalog.jsonl'))) if TAG in p['tags']}
    add, rem = sorted(want - have), sorted(have - want)
    print('eligible products: %d | to tag: %d | to untag: %d' % (len(want), len(add), len(rem)))
    if not a.write:
        print('dry run (add --write)'); return
    from shopify_api import gql
    for op, ids in (('tagsAdd', add), ('tagsRemove', rem)):
        for i in range(0, len(ids), 40):
            q = 'mutation { ' + ' '.join('a%d: %s(id: "%s", tags: ["%s"]) { userErrors { message } }' % (k, op, pid, TAG) for k, pid in enumerate(ids[i:i + 40])) + ' }'
            d = gql(q)
            bad = [v for v in d.values() if v['userErrors']]
            if bad:
                print('ERROR', bad[:2])
    print('done')

if __name__ == '__main__':
    main()
