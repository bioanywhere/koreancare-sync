"""Spanish version of the Seoul & Soul page: registers the Spanish translation of the shop metafield bp_seoul.content
(JSON) from translations/seoul_es.json. Texts are matched by JSON path, then by English text, so the translation
survives seoul-soul/build_content.py rewriting the content; new English texts stay English and are reported.
  python3 translations/seoul_es.py [--dry-run]       (run after build_content.py; idempotent)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql
T = json.load(open(os.path.join(HERE, 'seoul_es.json')))
SKIP = {'id', 'photo', 'photos', 'url', 'href', 'link', 'handle', 'collection', 'hangul', 'license', 'license_url', 'src', 'slug', 'source', 'sources',
        'file', 'image', 'author', 'credit', 'creator', 'ko', 'korean', 'col', 'path', 'key', 'tags', 'href2'}
mf = gql('{shop{metafield(namespace:"bp_seoul",key:"content"){id value}}}')['shop']['metafield']
data, missing = json.loads(mf['value']), []
def walk(x, p):
    if isinstance(x, dict): return {k: (v if k in SKIP else walk(v, p + [k])) for k, v in x.items()}
    if isinstance(x, list): return [walk(v, p + [i]) for i, v in enumerate(x)]
    if isinstance(x, str) and any(c.isalpha() for c in x) and not x.startswith(('/', 'http')):
        es = T['by_path'].get(json.dumps(p, ensure_ascii=False)) or T['by_en'].get(x)
        if es is None: missing.append(x[:60])
        return es or x
    return x
es = json.dumps(walk(data, []), ensure_ascii=False, separators=(',', ':'))
c = gql('query($i:ID!){translatableResource(resourceId:$i){translatableContent{key digest} translations(locale:"es"){value outdated}}}', {'i': mf['id']})['translatableResource']
cur = (c['translations'] or [{}])[0]
print('texts without Spanish:', len(missing), missing[:5])
if cur.get('value') == es and not cur.get('outdated'): print('Spanish already up to date'); sys.exit()
if '--dry-run' in sys.argv: print('would write'); sys.exit()
r = gql('mutation($i:ID!,$t:[TranslationInput!]!){translationsRegister(resourceId:$i,translations:$t){userErrors{message}}}',
        {'i': mf['id'], 't': [{'locale': 'es', 'key': 'value', 'value': es, 'translatableContentDigest': c['translatableContent'][0]['digest']}]})
print('written:', r['translationsRegister']['userErrors'] or 'ok')
