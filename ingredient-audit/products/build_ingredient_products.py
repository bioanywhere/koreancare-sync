#!/usr/bin/env python3
"""Step 8B: fill `product_count` and `products` on every ingredient record (the reverse of beauty.ingredient_list).

Usage:  python3 build_ingredient_products.py plan      # read everything, say what would change, write nothing
        python3 build_ingredient_products.py load      # write the records whose values changed
        python3 build_ingredient_products.py verify    # read back and compare with a fresh calculation
        python3 build_ingredient_products.py check HANDLE [HANDLE ...]
                                                       # independent cross-check through Shopify's own "referenced by" list

What counts: a product that is ACTIVE and published to the Online Store, and whose beauty.ingredient_list
contains the ingredient. "Published to the Online Store" is read from the product's onlineStoreUrl, which Shopify
leaves empty for products that are not on that channel (the access token used here may not read publications). product_count is always the true number. `products` holds the newest of them
(by the product's creation date, newest first), at most LIMIT = 128, which is Shopify's maximum for a list of
product references. Ingredient records that are not ACTIVE (drafts, merged records) get no count and no list.

Safe to re-run: only records whose count or list differs from what is stored are written, and only these two
fields are ever sent. Products are only read. Re-run it after new products have been linked to ingredients,
or after products were published, unpublished, archived or deleted.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))
from shopify_api import gql, paginate

LIMIT = 128          # maximum length of a list.product_reference value (shopify.dev "Metafield limits": lists hold at most 128 items)
BATCH = 10           # records per write call

PRODUCTS = '''query($cursor: String) { products(first: 150, after: $cursor, sortKey: ID) {
  nodes { id status createdAt onlineStoreUrl
          il: metafield(namespace: "beauty", key: "ingredient_list") { value } }
  pageInfo { hasNextPage endCursor } } }'''
INGREDIENTS = '''query($cursor: String) { metaobjects(type: "ingredient", first: 250, after: $cursor) {
  nodes { id handle capabilities { publishable { status } }
          pc: field(key: "product_count") { value } pr: field(key: "products") { value } }
  pageInfo { hasNextPage endCursor } } }'''
REFS = '''query($handle: MetaobjectHandleInput!, $cursor: String) { metaobjectByHandle(handle: $handle) {
  pc: field(key: "product_count") { value } pr: field(key: "products") { value }
  referencedBy(first: 250, after: $cursor) { nodes { key namespace referencer { __typename ... on Product { id status onlineStoreUrl } } }
    pageInfo { hasNextPage endCursor } } } }'''


def read_products():
    """-> (ingredient gid -> [product gid, newest first], stats)"""
    prods = []; stats = {'products': 0, 'eligible': 0, 'with_list': 0, 'links': 0}
    for p in paginate(PRODUCTS, ['products']):
        stats['products'] += 1
        ids = json.loads((p['il'] or {}).get('value') or '[]')
        if ids: stats['with_list'] += 1
        if p['status'] != 'ACTIVE' or not p['onlineStoreUrl']: continue
        stats['eligible'] += 1
        prods.append((p['createdAt'], int(p['id'].rsplit('/', 1)[1]), p['id'], ids))
    prods.sort(reverse=True)                                  # newest first; ties by higher id
    inv = {}
    for _, _, pid, ids in prods:
        for g in dict.fromkeys(ids):                          # a product counts once per ingredient
            inv.setdefault(g, []).append(pid); stats['links'] += 1
    return inv, stats


def read_ingredients():
    out = []
    for n in paginate(INGREDIENTS, ['metaobjects']):
        out.append({'id': n['id'], 'handle': n['handle'], 'active': n['capabilities']['publishable']['status'] == 'ACTIVE',
                    'count': (n['pc'] or {}).get('value'), 'products': json.loads((n['pr'] or {}).get('value') or '[]')})
    return out


def diff():
    inv, stats = read_products(); ings = read_ingredients(); changes = []; summary = {'active': 0, 'inactive': 0, 'with_products': 0, 'over_limit': 0, 'max': 0}
    known = {i['id'] for i in ings}
    stats['links_to_unknown_records'] = sum(len(v) for k, v in inv.items() if k not in known)
    for i in ings:
        if i['active']:
            summary['active'] += 1
            all_p = inv.get(i['id'], []); want_count = str(len(all_p)); want_list = all_p[:LIMIT]
            if all_p: summary['with_products'] += 1
            if len(all_p) > LIMIT: summary['over_limit'] += 1
            summary['max'] = max(summary['max'], len(all_p))
        else:
            summary['inactive'] += 1; want_count = None; want_list = []
        if (i['count'] or None) != want_count or i['products'] != want_list:
            changes.append((i, want_count, want_list))
    return changes, stats, summary


def write(changes):
    done = 0
    for s in range(0, len(changes), BATCH):
        part = changes[s:s + BATCH]; decl = []; body = []; var = {}
        for n, (i, c, l) in enumerate(part):
            decl.append('$id%d: ID!, $f%d: [MetaobjectFieldInput!]!' % (n, n))
            body.append('m%d: metaobjectUpdate(id: $id%d, metaobject: {fields: $f%d}) { metaobject { handle } userErrors { field message code } }' % (n, n, n))
            var['id%d' % n] = i['id']
            var['f%d' % n] = [{'key': 'product_count', 'value': c if c is not None else ''}, {'key': 'products', 'value': json.dumps(l)}]
        d = gql('mutation(%s) { %s }' % (', '.join(decl), ' '.join(body)), var)
        for n, (i, c, l) in enumerate(part):
            r = d['m%d' % n]
            if r['userErrors']: raise RuntimeError('%s: %s' % (i['handle'], r['userErrors']))
            assert r['metaobject']['handle'] == i['handle']
            done += 1
        if (s // BATCH) % 25 == 0: sys.stderr.write('  %d / %d written\n' % (done, len(changes)))
    return done


def check(handles):
    ok = True
    for h in handles:
        cursor = None; seen = set(); m = None
        while True:
            m = gql(REFS, {'handle': {'type': 'ingredient', 'handle': h}, 'cursor': cursor})['metaobjectByHandle']
            if m is None: break
            for n in m['referencedBy']['nodes']:
                r = n['referencer']
                if r['__typename'] == 'Product' and n['namespace'] == 'beauty' and n['key'] == 'ingredient_list' and r['status'] == 'ACTIVE' and r['onlineStoreUrl']:
                    seen.add(r['id'])
            if not m['referencedBy']['pageInfo']['hasNextPage']: break
            cursor = m['referencedBy']['pageInfo']['endCursor']
        if m is None: print('%s: no such record' % h); ok = False; continue
        stored = (m['pc'] or {}).get('value'); lst = json.loads((m['pr'] or {}).get('value') or '[]')
        good = stored == str(len(seen)) and set(lst) <= seen and len(lst) == min(len(seen), LIMIT) and len(set(lst)) == len(lst)
        ok = ok and good
        print('%-45s product_count %s, counted independently %d, list holds %d  %s' % (h, stored, len(seen), len(lst), 'OK' if good else 'MISMATCH'))
    return ok


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode == 'check': sys.exit(0 if check(sys.argv[2:]) else 1)
    if mode not in ('plan', 'load', 'verify'): sys.exit(__doc__)
    changes, stats, summary = diff()
    print('products read: %(products)d (%(with_list)d with an ingredient list); active and in the online store: %(eligible)d; '
          'links counted: %(links)d; links to records that no longer exist: %(links_to_unknown_records)d' % stats)
    print('ingredient records: %(active)d active (%(with_products)d with at least one product, %(over_limit)d above the list limit, '
          'largest %(max)d), %(inactive)d not active' % summary)
    print('records whose stored values differ: %d' % len(changes))
    if mode == 'load' and changes:
        print('written: %d' % write(changes))
    if mode == 'verify': sys.exit(1 if changes else 0)
