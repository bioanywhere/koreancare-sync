"""Remove the Spanish translation of one key on a list of resources: python3 translations/remove.py IDS.json KEY"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql
ids, key, bad = json.load(open(sys.argv[1])), sys.argv[2], 0
for i in range(0, len(ids), 25):
    ch = ids[i:i + 25]
    r = gql('mutation{' + ''.join('m%d:translationsRemove(resourceId:%s,translationKeys:[%s],locales:["es"]){userErrors{message}}' % (j, json.dumps(x), json.dumps(key)) for j, x in enumerate(ch)) + '}')
    bad += sum(1 for j in range(len(ch)) if not r.get('m%d' % j) or r['m%d' % j]['userErrors'])
print('removed', len(ids) - bad, 'failed', bad)
