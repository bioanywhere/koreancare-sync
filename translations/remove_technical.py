"""Remove Spanish translations of technical metafields (codes, hashes, brand names, raw supplier data).
Translate & Adapt machine-translated them ("single" -> "soltero", ingredient_status "partial" -> ...), which breaks
theme logic that compares the values on Spanish pages. Brand names stay as written.
  python3 translations/remove_technical.py [--dry-run]     (idempotent; run nightly)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql
TECH = {'beauty.ingredient_status', 'beauty.ingredients_source_hash', 'beauty.ingredients_unmatched', 'beauty.brand',
        'pack.source', 'pack.confidence', 'pack.source_text', 'pack.packaging', 'pack.piece_type', 'pack.unit', 'pack.source_url', 'pack.label'}
dry = '--dry-run' in sys.argv
todo, after = [], None
while True:
    r = gql('query($a:String){translatableResources(first:250,resourceType:METAFIELD,after:$a){pageInfo{hasNextPage endCursor} nodes{resourceId translations(locale:"es"){key}}}}', {'a': after})['translatableResources']
    todo += [n['resourceId'] for n in r['nodes'] if n['translations']]
    if not r['pageInfo']['hasNextPage']: break
    after = r['pageInfo']['endCursor']
rm = []
for i in range(0, len(todo), 250):
    r = gql('query($i:[ID!]!){nodes(ids:$i){... on Metafield{id namespace key}}}', {'i': todo[i:i + 250]})
    rm += [n['id'] for n in r['nodes'] if n and '%s.%s' % (n['namespace'], n['key']) in TECH]
print('metafields with Spanish translations:', len(todo), 'technical to clear:', len(rm))
if dry: sys.exit()
bad = 0
for i in range(0, len(rm), 25):
    ch = rm[i:i + 25]
    q = 'mutation{' + ''.join('m%d:translationsRemove(resourceId:"%s",translationKeys:["value"],locales:["es"]){userErrors{message}}' % (j, x) for j, x in enumerate(ch)) + '}'
    r = gql(q)
    bad += sum(1 for j in range(len(ch)) if not r.get('m%d' % j) or r['m%d' % j]['userErrors'])
print('cleared:', len(rm) - bad, 'failed:', bad)
