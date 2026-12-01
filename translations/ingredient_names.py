"""Spanish common names of the ingredients (Ingredients A–Z and ingredient pages on /es).

The INCI name is the official name of a cosmetic ingredient in the EU and Latin America and is never translated, so
it stays everywhere (product ingredient lists keep it, as on the label). The Spanish common name is extra: it is
stored in the ingredient's `name_es` field and shown on Spanish pages above the INCI name.

Source: translations/ingredient_names_es.json  {"<ingredient name as in Shopify>": "<Spanish name or empty>"}.
An empty value means there is no established Spanish name: the page shows the INCI name only.

  python3 translations/ingredient_names.py shopify [--dry-run]  -> writes name_es on the ingredient entries (only differences)
  python3 translations/ingredient_names.py asset                -> writes assets/bp-ingredients-index-es.json in a clone
                                                                    of koreancare-theme (KC_THEME_DIR, default ../koreancare-theme)
                                                                    {handle: Spanish name}; commit it there
  python3 translations/ingredient_names.py missing              -> active ingredients with no entry in the JSON yet
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ingredient-audit', 'normalized', 'load'))
SRC = os.path.join(HERE, 'ingredient_names_es.json')
THEME = os.environ.get('KC_THEME_DIR', os.path.join(HERE, '..', '..', 'koreancare-theme'))
READ = '''query($cursor: String) { metaobjects(type: "ingredient", first: 250, after: $cursor) {
  nodes { id handle capabilities { publishable { status } } name: field(key: "name") { value } name_es: field(key: "name_es") { value } }
  pageInfo { hasNextPage endCursor } } }'''


def entries():
    from shopify_api import paginate
    out = []
    for n in paginate(READ, ['metaobjects']):
        out.append({'id': n['id'], 'handle': n['handle'], 'active': n['capabilities']['publishable']['status'] == 'ACTIVE',
                    'name': ' '.join(((n['name'] or {}).get('value') or n['handle']).split()),
                    'es': ((n['name_es'] or {}).get('value') or '').strip()})
    return out


def shopify(dry=False):
    from shopify_api import gql
    names = json.load(open(SRC))
    todo = [(e['id'], names[e['name']].strip()) for e in entries() if e['name'] in names and names[e['name']].strip() != e['es']]
    print('ingredient entries to update:', len(todo))
    if dry: return
    ok = bad = 0
    for i in range(0, len(todo), 25):
        ch = todo[i:i + 25]
        q = 'mutation{' + ''.join('m%d:metaobjectUpdate(id:%s,metaobject:{fields:[{key:"name_es",value:%s}]}){userErrors{message}}'
                                  % (j, json.dumps(mid), json.dumps(v, ensure_ascii=False)) for j, (mid, v) in enumerate(ch)) + '}'
        r = gql(q)
        for j in range(len(ch)):
            m = r.get('m%d' % j)
            if m is None or m['userErrors']: bad += 1; print('error', ch[j][0], m and m['userErrors'])
            else: ok += 1
    print('written:', ok, 'failed:', bad)


def asset():
    es = {e['handle']: e['es'] for e in entries() if e['active'] and e['es']}
    path = os.path.join(THEME, 'assets', 'bp-ingredients-index-es.json')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join('%s:%s' % (json.dumps(h), json.dumps(v, ensure_ascii=False)) for h, v in sorted(es.items())) + '\n}\n')
    print('wrote', path, len(es), 'Spanish names')


def missing():
    names = json.load(open(SRC))
    miss = [e['name'] for e in entries() if e['active'] and e['name'] not in names]
    print(len(miss), 'active ingredients without an entry in ingredient_names_es.json'); [print(' ', m) for m in miss[:50]]


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'shopify': shopify(dry='--dry-run' in sys.argv)
    else: {'asset': asset, 'missing': missing}[a]()
