#!/usr/bin/env python3
"""Read-only: list the eligible skin-care products that build_product_concerns.py leaves with no concern and no
skin type, with what a reviewer needs to label them by hand (title, type tags, the product's own text, the first
ingredients, and the near-misses of the rule). Writes unlabelled.json next to this file. Never writes to Shopify.
Usage: python3 extract_unlabelled.py   (set BP_CONCERNS_CACHE=/path/cache.json to reuse a download)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import build_product_concerns as b

data = b.fetch(); out = b.compute(data)
names = {n['id']: (n['name'] or {}).get('value') or n['handle'] for n in data['ingredients']}
rows = []
for p in data['products']:
    r = out[p['id']]
    if not r['eligible'] or r['concerns'] or r['types']:
        continue
    linked = json.loads((p['il'] or {}).get('value') or '[]')
    details = ((p['details'] or {}).get('value') or '').strip()
    near = {k: v['ingredients'] for k, v in r['why'].items() if v['ingredients'] or v['title'] or v['details']}
    rows.append({'id': p['id'], 'handle': p['handle'], 'title': p['title'],
                 'tags': sorted(t for t in p['tags'] if not t.startswith(('concern-', 'skin-', 'bp-'))),
                 'details': details[:900], 'ingredients': [names.get(g, '?') for g in linked[:15]],
                 'n_ingredients': len(linked), 'near_miss': near})
rows.sort(key=lambda x: (x['tags'], x['title']))
json.dump(rows, open(os.path.join(HERE, 'unlabelled.json'), 'w'), ensure_ascii=False, indent=1)
print('unlabelled eligible products: %d' % len(rows))
from collections import Counter
print(Counter(t for r in rows for t in r['tags'] if t in b.SKINCARE_TAGS).most_common(20))
print('without linked ingredients: %d; with no product text: %d' % (sum(1 for r in rows if not r['n_ingredients']), sum(1 for r in rows if not r['details'])))
