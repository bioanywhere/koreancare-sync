"""Dump translatable content (English, digest, current Spanish) of given resource types to JSON (for retranslation)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql
def dump(t):
    out, after = [], None
    while True:
        r = gql('query($t:TranslatableResourceType!,$a:String){translatableResources(first:250,resourceType:$t,after:$a){pageInfo{hasNextPage endCursor} nodes{resourceId translatableContent{key value digest} translations(locale:"es"){key value outdated}}}}', {'t': t, 'a': after})['translatableResources']
        for n in r['nodes']:
            es = {x['key']: x['value'] for x in n['translations']}
            for c in n['translatableContent']:
                if c['value'] and c['key'] != 'handle':
                    out.append({'id': n['resourceId'], 'key': c['key'], 'digest': c['digest'], 'en': c['value'], 'es': es.get(c['key'])})
        if not r['pageInfo']['hasNextPage']: return out
        after = r['pageInfo']['endCursor']
if __name__ == '__main__':
    d = sys.argv[1]
    for t in sys.argv[2:]:
        x = dump(t); json.dump(x, open(os.path.join(d, t + '.json'), 'w'), ensure_ascii=False, indent=0); print(t, len(x), sum(len(i['en']) for i in x))
