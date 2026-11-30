#!/usr/bin/env python3
"""Step 10C: label products with skin concerns and skin types, from their ingredients and their own text.

Usage:  python3 build_product_concerns.py run            # compute, then write only what changed
        python3 build_product_concerns.py run --dry-run  # compute and report; writes nothing
        python3 build_product_concerns.py verify         # read back and compare with a fresh calculation
        python3 build_product_concerns.py show HANDLE... # explain the labels of some products (no writes)
Options: --sample N  also print N labelled products per category for reading by eye.

What it writes, per product (nothing else is ever sent):
  beauty.concerns    list of skin_concern records (at most 3)
  beauty.skin_types  list of skin_type records (at most 2)
  tags               concern-<handle> and skin-<handle>, added / removed to match the two lists.
                     Only tags with these two prefixes are touched; all other tags are left alone.
Stale values are cleared (the field is deleted and the tags removed) when a product no longer qualifies.
Works with the direct Admin API token only (see ../normalized/load/shopify_api.py). Safe to re-run.

THE RULE (also in README.md, in plain language)
1. Only skin-care products are labelled: a product needs one of the tags in SKINCARE_TAGS and none in EXCLUDE_TAGS.
2. Ingredient score per concern = sum over the product's linked ingredients that carry that concern of
   position weight x commonness weight.
     position weight: 1.0 for the first 5 linked ingredients on the label, 0.7 for 6-10, 0.4 for 11-20, 0.2 after that
     commonness weight: 0.5 for ingredients found in more than 20% of all products (glycerin, niacinamide ...), else 1.0
3. Text score per concern: 1.5 if the product title contains one of the concern's words, 1.0 if custom.details does.
4. A concern is given when
     a) the product title contains one of the concern's words (the product says so itself), or
     b) the ingredient score alone is at least ALONE (2.0; 3.5 for dryness, which nearly every moisturiser would get), or
     c) custom.details contains one of the words and the ingredient score is at least WITH_DETAILS (0.8; 2.0 for dryness), or
     d) the product has no linked ingredients and custom.details contains two different words of the concern.
   Wash-off cleansers, sun care and sets (TEXT_REQUIRED_TAGS) never get a concern from ingredients alone (no b),
   and get dryness only from their title.
5. The 3 concerns with the highest total (ingredient + text) are kept.
6. Skin types: given when the title names the type, or custom.details says "<type> skin" (stricter wording than
   for titles), or the ingredient score alone is at least TYPE_ALONE (2.5). At most 2 are kept.
"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))

SKINCARE_TAGS = {'skincare', 'serum', 'cream', 'maskpack', 'sheetmask', 'toner', 'lotion', 'pad', 'eyecare', 'washoff', 'patch',
                 'exfoliator', 'mist', 'sleepingmask', 'faceoil', 'ampoule', 'mask', 'spotcare', 'cleansing', 'cleansingfoam',
                 'cleansingoil', 'cleansingwater', 'cleansingpad', 'cleanser', 'cleansinggel', 'suncare', 'suncream', 'sunstick',
                 'bodycare', 'bodywash', 'bodylotion', 'handfoot', 'lipcare', 'skincareset'}
EXCLUDE_TAGS = {'makeup', 'base', 'lip', 'cheek', 'eye', 'brow', 'nail', 'nailcolor', 'haircare', 'shampoo', 'hairessence',
                'hairtreatment', 'hairstyling', 'colorlens', 'regulated-contact-lens', 'kpopgoods', 'beautytools', 'innerbeauty',
                'regulated-supplement', 'oralcare', 'fragrance', 'perfume', 'powder', 'suncushion', 'etc', 'store'}
TEXT_REQUIRED_TAGS = {'cleansing', 'cleansingfoam', 'cleansingoil', 'cleansingwater', 'cleansingpad', 'cleanser', 'cleansinggel',
                      'bodywash', 'suncare', 'suncream', 'sunstick', 'skincareset', 'set', 'bundle'}
POSITION = ((5, 1.0), (10, 0.7), (20, 0.4), (10 ** 6, 0.2))
COMMON_SHARE, COMMON_WEIGHT = 0.20, 0.5
TITLE_POINTS, DETAILS_POINTS = 1.5, 1.0
ALONE, WITH_DETAILS = 2.0, 0.8
MAX_CONCERNS, MAX_TYPES = 3, 2
TYPE_ALONE = 2.5
# Dryness: almost every moisturiser lists humectants and says "moisturising", so the bar is higher.
ALONE_BY_CONCERN = {'dryness': 3.5}
WITH_DETAILS_BY_CONCERN = {'dryness': 2.0}

W = lambda *words: re.compile(r'(?<![a-z])(?:' + '|'.join(words) + r')', re.I)
CONCERN_WORDS = {
    'dryness': W(r'dry skin', r'dryness', r'dehydrat\w*', r'moist\w*', r'hydra(?!colloid)\w*', r'nourish\w*', r'hyalu\w*'),
    'dullness-and-uneven-tone': W(r'brighten\w*', r'radian\w+', r'glow\w*', r'dull\w*', r'uneven (?:skin )?tone', r'even(?:s|ing)? (?:out )?(?:the )?(?:skin )?tone', r'luminous', r'vita(?:min)?[ -]?c(?![a-z])', r'whitening', r'tone[- ]up'),
    'dark-spots': W(r'dark spots?', r'hyper-?pigment\w*', r'pigmentation', r'melasma', r'freckles?', r'discolou?ration\w*', r'age spots?', r'dark[- ]spot\w*'),
    'fine-lines-and-loss-of-firmness': W(r'wrinkles?', r'fine lines?', r'firm\w*', r'elasticity', r'lifting', r'anti-?ag(?:e)?ing', r'retinol', r'retinal', r'peptides?', r'collagen', r'bakuchiol'),
    'blemish-prone-skin': W(r'acne', r'blemish\w*', r'trouble\w*', r'pimples?', r'breakouts?', r'spot patch\w*', r'master patch', r'tea ?tree', r'\bac[ -]'),
    'excess-oil-and-visible-pores': W(r'pores?', r'sebum', r'oil[ -]control', r'oily', r'excess oil', r'shine', r'blackheads?', r'whiteheads?', r'mattif\w+'),
    'redness-and-sensitivity': W(r'sooth\w*', r'calm\w*', r'redness', r'sensitiv\w+', r'irritat\w+', r'cica\w*', r'centella', r'madeca\w*', r'mugwort', r'heartleaf'),
    'rough-texture': W(r'exfoliat\w*', r'peeling', r'dead skin(?: cells)?', r'rough\w*', r'skin texture', r'uneven texture', r'aha', r'bha', r'pha', r'lha', r'scrub', r'keratin'),
    'weakened-skin-barrier': W(r'[a-z]*barrier', r'ceramides?', r'cera(?=[a-z])'),
}
TYPE_WORDS_DETAILS = {
    'dry': W(r'dry skin', r'dry,? (?:and |or )?(?:sensitive|rough|dehydrated|flaky|tight)\w* skin', r'(?:very|extremely) dry', r'dehydrated skin'),
    'oily': W(r'oily skin', r'oily,? (?:and |or )?\w+ skin', r'oily (?:and|or|to) '),
    'combination': W(r'combination skin', r'combination (?:and|or|to) \w+ skin', r'combo skin'),
    'sensitive': W(r'sensitive skin', r'sensitive,? (?:and |or )?\w+ skin', r'sensitized skin', r'easily irritated skin'),
    'normal': W(r'normal skin', r'normal to \w+ skin'),
}
TYPE_WORDS = {
    'dry': W(r'dry skin', r'dry,? (?:and |or )?(?:sensitive|rough|dehydrated|flaky|tight)\w* skin', r'(?:for|very|extremely) dry', r'dehydrated skin', r'dry (?:and|to) '),
    'oily': W(r'oily skin', r'oily', r'excess sebum', r'sebum control', r'oil[ -]control'),
    'combination': W(r'combination skin', r'combination', r'combo skin'),
    'sensitive': W(r'sensitive skin', r'sensitive', r'sensitized', r'easily irritated', r'hypoallergenic', r'low[- ]irritat\w+'),
    'normal': W(r'normal skin', r'normal to', r'to normal'),
}
NEGATION = re.compile(r'(?:non|not|no|without|free of|free from)[- ]$', re.I)
# "apply to clean, dry skin" is a usage instruction, not a statement about dry skin: removed before matching.
USAGE = re.compile(r'(?:clean(?:sed)?,?(?: and| &)? |on(?:to)? (?:a |your )?|with |completely |thoroughly |towel[- ]|pat(?:ted)? (?:it |skin )?)dry(?: (?:skin|face|hands|cotton pad))?', re.I)

Q_ING = '''query($cursor: String) { metaobjects(type: "ingredient", first: 150, after: $cursor) { nodes { id handle
  name: field(key: "name") { value } c: field(key: "concerns") { value } t: field(key: "skin_types") { value }
  n: field(key: "product_count") { value } } pageInfo { hasNextPage endCursor } } }'''
Q_REF = '''query($type: String!, $cursor: String) { metaobjects(type: $type, first: 50, after: $cursor) {
  nodes { id handle displayName } pageInfo { hasNextPage endCursor } } }'''
Q_PROD = '''query($cursor: String) { products(first: 100, after: $cursor) { nodes { id handle title status tags onlineStoreUrl
  details: metafield(namespace: "custom", key: "details") { value }
  il: metafield(namespace: "beauty", key: "ingredient_list") { value }
  st: metafield(namespace: "beauty", key: "ingredient_status") { value }
  bc: metafield(namespace: "beauty", key: "concerns") { value }
  bt: metafield(namespace: "beauty", key: "skin_types") { value }
  } pageInfo { hasNextPage endCursor } } }'''


def fetch():
    cache = os.environ.get('BP_CONCERNS_CACHE')      # only for tuning the rule offline
    if cache and os.path.exists(cache):
        return json.load(open(cache))
    from shopify_api import paginate
    data = {'ingredients': list(paginate(Q_ING, ['metaobjects'])),
            'concerns': list(paginate(Q_REF, ['metaobjects'], {'type': 'skin_concern'})),
            'types': list(paginate(Q_REF, ['metaobjects'], {'type': 'skin_type'})),
            'products': list(paginate(Q_PROD, ['products']))}
    if cache:
        json.dump(data, open(cache, 'w'))
    return data


def hits(rx, text):
    """Distinct matched words in text, ignoring matches right after 'non-', 'no ', 'without ' ..."""
    out = set()
    for m in rx.finditer(text or ''):
        if NEGATION.search(text[max(0, m.start() - 10):m.start()]):
            continue
        out.add(m.group(0).lower())
    return out


def pos_weight(i):
    for limit, w in POSITION:
        if i < limit:
            return w


def compute(data):
    cid = {n['id']: n['handle'] for n in data['concerns']}
    tid = {n['id']: n['handle'] for n in data['types']}
    live = [p for p in data['products'] if p['status'] == 'ACTIVE']
    total = max(1, len(live))
    ing = {}
    for n in data['ingredients']:
        cs = [cid[x] for x in json.loads((n['c'] or {}).get('value') or '[]') if x in cid]
        ts = [tid[x] for x in json.loads((n['t'] or {}).get('value') or '[]') if x in tid]
        if cs or ts:
            share = int((n['n'] or {}).get('value') or 0) / total
            ing[n['id']] = {'name': (n['name'] or {}).get('value') or n['handle'], 'concerns': cs, 'types': ts,
                            'w': COMMON_WEIGHT if share > COMMON_SHARE else 1.0}
    out = {}
    for p in data['products']:
        tags = set(p['tags'])
        res = {'concerns': [], 'types': [], 'why': {}, 'eligible': False}
        out[p['id']] = res
        if p['status'] != 'ACTIVE' or not (tags & SKINCARE_TAGS) or (tags & EXCLUDE_TAGS):
            continue
        res['eligible'] = True
        text_required = bool(tags & TEXT_REQUIRED_TAGS)
        linked = json.loads((p['il'] or {}).get('value') or '[]')
        title, details = p['title'], USAGE.sub(' ', (p['details'] or {}).get('value') or '')
        for kind, words, cap in (('concerns', CONCERN_WORDS, MAX_CONCERNS), ('types', TYPE_WORDS, MAX_TYPES)):
            score = {k: 0.0 for k in words}; parts = {k: [] for k in words}
            for i, gid in enumerate(linked):
                g = ing.get(gid)
                if not g:
                    continue
                for k in g[kind]:
                    s = pos_weight(i) * g['w']
                    score[k] += s; parts[k].append('%s #%d %.2f' % (g['name'], i + 1, s))
            chosen = []
            for k, rx in words.items():
                th = hits(rx, title)
                dh = hits(rx if kind == 'concerns' else TYPE_WORDS_DETAILS[k], details)
                text = (TITLE_POINTS if th else 0) + (DETAILS_POINTS if dh else 0)
                if kind == 'types':
                    ok = bool(th) or bool(dh) or (score[k] >= TYPE_ALONE and not text_required)
                else:
                    alone = ALONE_BY_CONCERN.get(k, ALONE); with_details = WITH_DETAILS_BY_CONCERN.get(k, WITH_DETAILS)
                    ok = bool(th)
                    if not ok and not text_required and score[k] >= alone: ok = True
                    if not ok and dh and score[k] >= with_details and not (text_required and k == 'dryness'): ok = True
                    if not ok and not linked and len(dh) >= 2 and not (text_required and k == 'dryness'): ok = True
                if ok:
                    chosen.append((score[k] + text, k))
                if score[k] or text:
                    res['why'][k] = {'ingredients': round(score[k], 2), 'title': sorted(th), 'details': sorted(dh)[:4],
                                     'from': parts[k][:6], 'given': ok}
            chosen.sort(key=lambda x: (-x[0], x[1]))
            res[kind] = [k for _, k in chosen[:cap]]
    # Labels approved by a person (review/manual_labels.json). They are kept every night: for concerns and for skin
    # types separately, the rule's own labels win when it finds any, otherwise the approved ones are used.
    manual = load_manual()
    for p in data['products']:
        r, m = out[p['id']], manual.get(p['handle'])
        if not m or not r['eligible']:
            continue
        mc = [c for c in m.get('concerns', []) if c in CONCERN_WORDS][:MAX_CONCERNS]
        mt = [t for t in m.get('skin_types', []) if t in TYPE_WORDS][:MAX_TYPES]
        if mc and not r['concerns']:
            r['concerns'] = mc; r['manual'] = True       # approved concerns fill an empty list only
        if mt and not r['types']:
            r['types'] = mt; r['manual'] = True          # approved skin types fill an empty list only
    return out


def load_manual():
    path = os.path.join(HERE, 'review', 'manual_labels.json')
    try:
        return {k: v for k, v in json.load(open(path)).items() if isinstance(v, dict)}
    except (OSError, ValueError):
        return {}


def report(data, out, sample=0):
    from collections import Counter
    prods = {p['id']: p for p in data['products']}
    elig = [i for i, r in out.items() if r['eligible']]
    print('products read: %d, skin-care products eligible for labels: %d' % (len(prods), len(elig)))
    cc = Counter(c for i in elig for c in out[i]['concerns']); tc = Counter(t for i in elig for t in out[i]['types'])
    print('products per concern:')
    for k in CONCERN_WORDS: print('  %-34s %5d' % (k, cc[k]))
    print('products per skin type:')
    for k in TYPE_WORDS: print('  %-34s %5d' % (k, tc[k]))
    nc = Counter(len(out[i]['concerns']) for i in elig); nt = Counter(len(out[i]['types']) for i in elig)
    print('eligible products by number of concerns:', dict(sorted(nc.items())))
    print('eligible products by number of skin types:', dict(sorted(nt.items())))
    print('eligible products with no concern and no skin type: %d' % sum(1 for i in elig if not out[i]['concerns'] and not out[i]['types']))
    print('eligible products labelled from the approved list (review/manual_labels.json): %d' % sum(1 for i in elig if out[i].get('manual')))
    miss = [i for i in elig if not json.loads((prods[i]['il'] or {}).get('value') or '[]')]
    print('eligible products without linked ingredients (text only): %d, of which labelled: %d' % (
        len(miss), sum(1 for i in miss if out[i]['concerns'] or out[i]['types'])))
    if sample:
        import random
        random.seed(7); bytag = {}
        for i in elig:
            for t in prods[i]['tags']: bytag.setdefault(t, []).append(i)
        for t in sorted(bytag):
            for i in random.sample(bytag[t], min(sample, len(bytag[t]))):
                explain(prods[i], out[i], short=True)


def explain(p, r, short=False):
    print('%s | tags %s | status %s' % (p['title'][:90], ','.join(p['tags']), (p['st'] or {}).get('value')))
    print('   -> concerns: %s | skin types: %s' % (', '.join(r['concerns']) or '-', ', '.join(r['types']) or '-'))
    if not short:
        for k, w in r['why'].items():
            print('      %-32s given=%-5s ingredients %.2f title %s details %s  %s' % (k, w['given'], w['ingredients'], w['title'], w['details'], '; '.join(w['from'])))
    else:
        print('      ' + ' ; '.join('%s%s i%.1f%s%s' % ('*' if w['given'] else '', k[:14], w['ingredients'], ' T' if w['title'] else '', ' D' if w['details'] else '') for k, w in r['why'].items()))


def plan(data, out):
    """Per product: desired metafield values and tag changes, compared with what is stored now."""
    cid = {n['handle']: n['id'] for n in data['concerns']}; tid = {n['handle']: n['id'] for n in data['types']}
    changes = []
    for p in data['products']:
        r = out[p['id']]
        want_c = [cid[c] for c in r['concerns']]; want_t = [tid[t] for t in r['types']]
        cur_c = json.loads((p['bc'] or {}).get('value') or '[]'); cur_t = json.loads((p['bt'] or {}).get('value') or '[]')
        want_tags = {'concern-' + c for c in r['concerns']} | {'skin-' + t for t in r['types']}
        cur_tags = {t for t in p['tags'] if t.startswith('concern-') or t.startswith('skin-')}
        ch = {'id': p['id'], 'handle': p['handle'], 'set': [], 'delete': [], 'add': sorted(want_tags - cur_tags), 'remove': sorted(cur_tags - want_tags)}
        for key, want, cur in (('concerns', want_c, cur_c), ('skin_types', want_t, cur_t)):
            if want != cur:
                (ch['set'] if want else ch['delete']).append((key, want))
        if ch['set'] or ch['delete'] or ch['add'] or ch['remove']:
            changes.append(ch)
    return changes


def guard(tags):
    assert all(t.startswith('concern-') or t.startswith('skin-') for t in tags), tags


def write(changes):
    from shopify_api import gql
    SET = '''mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { metafields { id } userErrors { field message code } } }'''
    DEL = '''mutation($m: [MetafieldIdentifierInput!]!) { metafieldsDelete(metafields: $m) { deletedMetafields { key } userErrors { field message } } }'''
    sets = [{'ownerId': c['id'], 'namespace': 'beauty', 'key': k, 'type': 'list.metaobject_reference', 'value': json.dumps(v)}
            for c in changes for k, v in c['set']]
    dels = [{'ownerId': c['id'], 'namespace': 'beauty', 'key': k} for c in changes for k, _ in c['delete']]
    for i in range(0, len(sets), 25):
        r = gql(SET, {'m': sets[i:i + 25]})['metafieldsSet']; assert not r['userErrors'], r['userErrors']
    for i in range(0, len(dels), 25):
        r = gql(DEL, {'m': dels[i:i + 25]})['metafieldsDelete']; assert not r['userErrors'], r['userErrors']
    tagged = [c for c in changes if c['add'] or c['remove']]
    for i in range(0, len(tagged), 10):
        parts, var, decl = [], {}, []
        for n, c in enumerate(tagged[i:i + 10]):
            guard(c['add']); guard(c['remove'])
            var['id%d' % n] = c['id']; decl.append('$id%d: ID!' % n)
            if c['add']:
                var['a%d' % n] = c['add']; decl.append('$a%d: [String!]!' % n)
                parts.append('a%d: tagsAdd(id: $id%d, tags: $a%d) { userErrors { message } }' % (n, n, n))
            if c['remove']:
                var['r%d' % n] = c['remove']; decl.append('$r%d: [String!]!' % n)
                parts.append('r%d: tagsRemove(id: $id%d, tags: $r%d) { userErrors { message } }' % (n, n, n))
        r = gql('mutation(%s) { %s }' % (', '.join(decl), ' '.join(parts)), var)
        errs = [v['userErrors'] for v in r.values() if v['userErrors']]
        assert not errs, errs
    print('written: %d metafield values set, %d cleared, %d products with tag changes' % (len(sets), len(dels), len(tagged)))


def main():
    args = sys.argv[1:]
    mode = args[0] if args else 'run'
    dry = '--dry-run' in args
    sample = int(args[args.index('--sample') + 1]) if '--sample' in args else 0
    data = fetch(); out = compute(data)
    if mode == 'show':
        byh = {p['handle']: p for p in data['products']}
        for h in [a for a in args[1:] if not a.startswith('--')]:
            explain(byh[h], out[byh[h]['id']])
        return
    report(data, out, sample)
    changes = plan(data, out)
    n_set = sum(len(c['set']) for c in changes); n_del = sum(len(c['delete']) for c in changes)
    print('differences from what is stored: %d products (%d field values to set, %d to clear, %d tags to add, %d to remove)' % (
        len(changes), n_set, n_del, sum(len(c['add']) for c in changes), sum(len(c['remove']) for c in changes)))
    if mode == 'verify':
        print('products whose stored labels or tags differ: %d' % len(changes))
        sys.exit(1 if changes else 0)
    if dry:
        print('dry run: nothing written'); return
    if changes:
        write(changes)
        with open(os.path.join(HERE, 'last_run.log'), 'a') as f:
            f.write('%s\tproducts_changed=%d\tset=%d\tcleared=%d\n' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), len(changes), n_set, n_del))
    else:
        print('nothing to write')


if __name__ == '__main__':
    main()
