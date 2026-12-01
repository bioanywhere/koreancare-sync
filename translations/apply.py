"""Register Spanish translations from a JSON list [{id, key, digest, es_new}, ...] (output of the retranslation work).
Skips items whose current Spanish already equals es_new. Batches 25 resources per request.
  python3 translations/apply.py FILE.json [--dry-run]
"""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql
items = [x for x in json.load(open(sys.argv[1])) if x.get('es_new') and x.get('es_new') != x.get('es')]
by = collections.defaultdict(list)
for x in items: by[x['id']].append({'locale': 'es', 'key': x['key'], 'value': x['es_new'], 'translatableContentDigest': x['digest']})
print('resources', len(by), 'texts', len(items))
if '--dry-run' in sys.argv: sys.exit()
ids, ok, bad = list(by), 0, []
for i in range(0, len(ids), 25):
    ch = ids[i:i + 25]
    q = 'mutation(' + ','.join('$t%d:[TranslationInput!]!' % j for j in range(len(ch))) + '){' + ''.join(
        'm%d:translationsRegister(resourceId:%s,translations:$t%d){userErrors{field message}}' % (j, json.dumps(r), j) for j, r in enumerate(ch)) + '}'
    r = gql(q, {'t%d' % j: by[rid] for j, rid in enumerate(ch)})
    for j, rid in enumerate(ch):
        m = r.get('m%d' % j)
        if m and not m['userErrors']: ok += 1
        else: bad.append((rid, m and m['userErrors']))
print('saved', ok, 'failed', len(bad)); [print(' ', b) for b in bad[:20]]
