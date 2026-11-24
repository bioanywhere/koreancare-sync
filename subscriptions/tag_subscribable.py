#!/usr/bin/env python3
"""Keep the tag `bp-subscribe` on exactly the products that have a subscription plan, and make sure the smart
collection "Subscribe & save" (handle subscribe-and-save, rule: tag = bp-subscribe) exists and is published.

    python3 subscriptions/tag_subscribable.py [--write]

Shopify has no collection rule for "has a selling plan", and plans are added to products by hand in the
Subscriptions app, so this tag is how the storefront collection follows the plan. Run it after adding or removing
products in the plan (and in the daily refresh). Also reports eligible products (tag bp-refill) not yet in the plan.
"""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql, paginate  # noqa: E402
TAG, HANDLE = 'bp-subscribe', 'subscribe-and-save'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    add, rem, on, eligible_off = [], [], 0, 0
    for p in paginate('query($cursor:String){ products(first:250, after:$cursor){ pageInfo{hasNextPage endCursor} nodes{ id tags status sellingPlanGroupsCount{count} } } }', ['products']):
        has = p['sellingPlanGroupsCount']['count'] > 0 and p['status'] == 'ACTIVE'
        on += has
        if has and TAG not in p['tags']: add.append(p['id'])
        if not has and TAG in p['tags']: rem.append(p['id'])
        if not has and 'bp-refill' in p['tags']: eligible_off += 1
    print('products with a subscription plan: %d | to tag: %d | to untag: %d | eligible (bp-refill) but not in the plan: %d' % (on, len(add), len(rem), eligible_off))
    if not a.write:
        print('dry run (add --write)'); return
    for op, ids in (('tagsAdd', add), ('tagsRemove', rem)):
        for i in range(0, len(ids), 40):
            gql('mutation { ' + ' '.join('a%d: %s(id: "%s", tags: ["%s"]) { userErrors { message } }' % (k, op, pid, TAG) for k, pid in enumerate(ids[i:i + 40])) + ' }')
    c = gql('query($q:String!){ collections(first:1, query:$q){ nodes{ id handle } } }', {'q': 'handle:' + HANDLE})['collections']['nodes']
    if not c:
        d = gql('''mutation($i: CollectionInput!){ collectionCreate(input:$i){ collection{ id handle } userErrors{ message } } }''',
                {'i': {'title': 'Subscribe & save', 'handle': HANDLE,
                       'descriptionHtml': '<p>Products you can receive automatically on your own schedule, at a subscriber price. Pause, skip or cancel any time from your account.</p>',
                       'ruleSet': {'appliedDisjunctively': False, 'rules': [{'column': 'TAG', 'relation': 'EQUALS', 'condition': TAG}]}}})['collectionCreate']
        if d['userErrors']:
            print('ERROR', d['userErrors']); return
        cid = d['collection']['id']
        pubs = gql('{ publications(first: 20){ nodes{ id name } } }')['publications']['nodes']
        store = [p['id'] for p in pubs if p['name'] == 'Online Store']
        if store:
            r = gql('mutation($id:ID!,$in:[PublicationInput!]!){ publishablePublish(id:$id, input:$in){ userErrors{ message } } }', {'id': cid, 'in': [{'publicationId': store[0]}]})
            print('collection created and published:', cid, r['publishablePublish']['userErrors'])
    else:
        print('collection exists:', c[0]['id'])
    print('done')

if __name__ == '__main__':
    main()
