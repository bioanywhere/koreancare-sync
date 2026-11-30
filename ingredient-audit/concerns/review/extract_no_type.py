#!/usr/bin/env python3
"""Read-only: eligible skin-care products with no skin type, with their text, current concerns and whether the
text mentions skin types at all. Writes no_type.json. Never writes to Shopify."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import build_product_concerns as b
data = b.fetch(); out = b.compute(data)
ANY = re.compile(r'\b(dry|dehydrat\w*|oily|oil[- ]prone|sebum|combination|combo|sensitive|sensiti[sz]ed|normal skin|acne[- ]prone|trouble[- ]prone|all skin types?|every skin type|mature skin|blemish[- ]prone)\b', re.I)
rows = []
for p in data['products']:
    r = out[p['id']]
    if not r['eligible'] or r['types']:
        continue
    d = ((p['details'] or {}).get('value') or '')
    m = ANY.findall(p['title'] + ' ' + d)
    rows.append({'id': p['id'], 'handle': p['handle'], 'title': p['title'], 'concerns': r['concerns'],
                 'tags': sorted(t for t in p['tags'] if t in b.SKINCARE_TAGS), 'details': d[:1500], 'mentions': sorted({x.lower() for x in m})})
json.dump(rows, open(os.path.join(HERE, 'no_type.json'), 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print('eligible products with no skin type:', len(rows))
print('text mentions a skin type word:', sum(1 for r in rows if r['mentions']))
print('of those, only "all skin types":', sum(1 for r in rows if r['mentions'] and all(x.startswith(('all skin','every skin')) for x in r['mentions'])))
print(Counter(x for r in rows for x in r['mentions']).most_common(15))
print('no text at all:', sum(1 for r in rows if not r['details']))
