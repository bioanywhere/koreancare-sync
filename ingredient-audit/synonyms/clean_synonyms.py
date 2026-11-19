#!/usr/bin/env python3
"""Step 7A: turn the raw supplier spellings in `ingredient.synonyms` into a clean "Also listed as" list.

Usage:  python3 clean_synonyms.py backup   # save every record's current synonyms (write-once, never overwritten)
        python3 clean_synonyms.py plan     # backup -> synonyms_clean.jsonl (no network)
        python3 clean_synonyms.py sample   # print before/after for the 30 most-used + 30 other changed records
        python3 clean_synonyms.py load     # write the planned lists; only records whose list differs are sent
        python3 clean_synonyms.py verify   # read back and compare with the plan

Safe to re-run: the plan is always computed from synonyms_backup.jsonl (the raw spellings), never from
what is in Shopify now, so a second run plans the same lists and `load` then sends nothing. Only the
`synonyms` field is ever sent. The backup file is refused if it already exists, so the raw spellings
cannot be overwritten by an already-cleaned copy. The alias files used for product matching are not read
or changed.
"""
import json, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))
BACKUP = os.path.join(HERE, 'synonyms_backup.jsonl')
CLEAN = os.path.join(HERE, 'synonyms_clean.jsonl')
COUNTS = os.path.join(HERE, '..', 'ingredient_counts.tsv')
CAP = 12

READ = '''query($cursor: String) { metaobjects(type: "ingredient", first: 250, after: $cursor) {
  nodes { id handle fields { key value } } pageInfo { hasNextPage endCursor } } }'''
UPDATE = '''mutation($id: ID!, $m: MetaobjectUpdateInput!) {
  metaobjectUpdate(id: $id, metaobject: $m) { metaobject { id handle } userErrors { field message code } } }'''

# A trailing "(...)" that says what the ingredient does or where it comes from: the bracket is removed.
NOTE = re.compile(
    r'agent|conditioning|humectant|emollient|solvent|stabiliz|emulsi|moisturi|antioxidant|adjuster|solubiliz|'
    r'viscosity|thickener|surfactant|occlusive|protectant|chelating|preservative|ingredient|improves?\b|'
    r'strengthen|soothes?\b|derived|\bfrom\b|natural|organic|mineral salt|macromolecule|island|^eu$|'
    r'moisturizing|exfoli|brighten|firming|whitening|elasticity|wrinkle|barrier|^korea', re.I)
HANGUL = re.compile(r'[ᄀ-ᇿ㄰-㆏가-힯぀-ヿ一-鿿]')
AMOUNT = re.compile(r'%|\d\s*(ppm|ppb|ppt|pp\b|p\s*pm|mg|μg|µg|ug|mcg|ml|iu)\b|\d[\d,. ]*\d\s*d(a|alton)?\b|/\s*g\b', re.I)
JUNK = re.compile(r'\bcomplex\b|\btriple\b|\bblend\b|\d\s*step\b|\bbrown water\b', re.I)
ACRONYMS = {'CI', 'BHA', 'AHA', 'PHA', 'LHA', 'FOS', 'PDRN', 'EGF', 'FCF', 'BCA', 'CN', 'MEA', 'DEA', 'PEG', 'PPG',
            'VP', 'DNA', 'RNA', 'NP', 'AP', 'EOP', 'EDTA', 'PCA', 'HCL', 'PVP', 'SH', 'II', 'III', 'IV', 'VI'}
SMALL = {'de', 'du', 'of', 'and', 'et'}
# A second common name in brackets is kept only when it is one of these (reviewed by hand); otherwise the
# first (most used) bracket spelling wins and later ones, mostly typos or wrong plants, are dropped.
SECOND_COMMON_OK = {'chamomile', 'rosehip', 'marsh parsley', 'matricaria', 'sea buckthorn'}
# Reviewed by hand (2026-11-19): entries that survive the rules but are not alternative names.
# record name -> entries (compared with key(), so case and spacing do not matter)
MANUAL_DROP = {
    'Titanium Dioxide': ['citronilide', 'itanium Dioxide'],
    'Tocopherol': ['Vitamine E'],
    'Tocopheryl Acetate': ['Vitamin E'],
    'Sodium Ascorbyl Phosphate': ['Vitamin C'],
    'Ascorbic Acid': ['Pure Vitamin C'],
    'Camellia Japonica Seed Oil': ['Plant-derived oils'],
    'CI 77491': ['ultramarine'],
    'CI 77492': ['red iron oxide', 'yellow oxide'],
    'Dextrin': ['Sevenberry Concentrated Powder'],
    'Propylene Glycol': ['Mango Flavor'],
    'Zinc Oxide': ['Oligosaccharide Mixture Powder'],
    'Rosmarinus Officinalis Leaf Extract': ['Infusion'],
    'Lactobacillus': ['fermentation extract', 'lactinfermentates'],
    'Lactobacillus/Centella Asiatica Extract Ferment Filtrate': ['Fermented Centella'],
    'Polydextrose': ['Dietary Fiber'],
    'Hydrolyzed Extensin': ['Carrot Collagen'],
    'Sh-Oligopeptide-1': ['EGF Liposome'],
    'Panax Ginseng Root Extract': ['Wild Simulated Ginseng'],
    'Glucosyl Stevioside': ['Stevioside'],
    'Hydrogenated Polydecene': ['C6-20 Olefin', 'C6-14 Olefin'],
    'Caprylyl/Capryl Glucoside': ['Alkylpolyglucoside'],
    'Coco-Glucoside': ['Alkylpolyglucoside'],
    'Sea Salt': ['Pink Salt'],
    'Oryza Sativa Extract': ['Black Rice'],
    'Glycine Max Seed Extract': ['Glycine Max (Soy bean) Phytoplacenta Extract'],
    'Polygonum Cuspidatum Extract': ['Polygonum Cuspidatum (Wormwood) Extract', 'Polygonum cuspidatum (Bitter Grass) Extract',
                                     'Polygonum cuspidatum (Blue Lotus) Extract', 'Polygonum cuspidatum (Safflower) Extract'],
    'Nasturtium Officinale Extract': ['nasturtium officinale (blue lotus) extract', 'nasturtium officinale (plate flower) extract'],
    'Nasturtium Officinale Flower Extract': ['nasturtium officinale (blue lotus) flower extract'],
    'Helianthus Annuus (Bitter Grass) Extract': ['Helianthus Annuus (Kirayata) Extract'],
    'Carthamus Tinctorius (Safflower) Seed Oil': ['Carthamus Tinctorius (Sunflower) Seed Oil'],
    'Lycium Chinense Fruit Extract': ['Lycium Chinense (Golgi Berry) Fruit Extract'],
    'Citrus Grandis (Grapefruit) Seed Extract': ['Citrus Grandis (Graprfruit) Seed Extract'],
    'Helianthus Annuus (Sunflower) Seed Wax': ['Helianthus Annuus (Suniower) Seed Wax'],
}
MANUAL_DROP = {k.lower(): v for k, v in MANUAL_DROP.items()}
REWRITE = {'EthylAscorbyl Ether': 'Ethyl Ascorbyl Ether',
           'Aronia Melanocarpa (Black ChokeBerry) Fruit Extract': 'Aronia Melanocarpa (Black Chokeberry) Fruit Extract'}
CI_CODE = re.compile(r'^CI \d{5}(:\d)?$')


def key(s):
    """Comparison key: case, spaces, hyphens and punctuation removed; 'Cl 77891' reads as 'CI 77891'."""
    s = unicodedata.normalize('NFKC', s).lower()
    s = re.sub(r'\bcl(?=\s*\d{5})', 'ci', s)
    s = re.sub(r'\bno\.?\s*(?=\d)', '', s)                          # 'Yellow No. 4' = 'Yellow 4'
    return ''.join(c for c in s if c.isalnum())


def tidy(s):
    """Character-level cleaning only: invisible characters, odd hyphens and slashes, stray symbols, spacing."""
    s = unicodedata.normalize('NFKC', s)
    s = ''.join(c for c in s if unicodedata.category(c) not in ('Cc', 'Cf', 'Co', 'Cn') or c == ' ')
    s = re.sub(r'[‐-―−]', '-', s).replace('⁄', '/').replace('\\', '/')
    s = re.sub(r'[※!#*•·\[\]{}<>|~^_"=;]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'^[\s+\-,.:/&]+', '', s)
    s = re.sub(r'[\s+\-,:/&]+$', '', s)
    s = re.sub(r'(?<=[A-Za-z]{3})\((?=[A-Za-z])', ' (', s)          # "Papaya(Fruit)" -> "Papaya (Fruit)"
    s = re.sub(r'\)(?=[A-Za-z]{2})', ') ', s)                        # "(Jojoba)Seed" -> "(Jojoba) Seed"
    s = re.sub(r'\(\s+', '(', s); s = re.sub(r'\s+\)', ')', s)
    s = re.sub(r'\s*/\s*', '/', s) if s.count(' / ') == 0 else s     # "Acrylate/ Sodium" -> "Acrylate/Sodium"
    s = re.sub(r'(?<=[A-Za-z])- (?=[a-z])', '', s)                   # "Auran- tium" -> "Aurantium"
    s = re.sub(r'\bC[Il]\s?(?=\d{5}\b)', 'CI ', s)                   # "CI77891", "Cl 77891" -> "CI 77891"
    return re.sub(r'\s+', ' ', s).strip()


def recase(s):
    """ALL-CAPS and all-lowercase entries get normal capitals; mixed-case entries are left as the supplier wrote them."""
    letters = [c for c in s if c.isalpha()]
    if not letters: return s
    def cap(w):
        m = re.match(r"^((?:[\W\d_])*)([^\W\d_](?:[^\W\d_]|')*)(.*)$", w)
        if not m: return w
        pre, word, post = m.groups()
        if word.upper() in ACRONYMS: return pre + word.upper() + post
        if word.lower() in SMALL: return pre + word.lower() + post
        return pre + word[0].upper() + word[1:].lower() + (cap(post[1:]).join([post[0], '']) if post[:1] in '-/(' and len(post) > 1 else post)
    if all(c.isupper() for c in letters):
        if all(w.strip('()').upper() in ACRONYMS or not re.search(r'[A-Za-z]{2}', w) for w in re.split(r'[ \-/]', s)): return s
        return ' '.join(cap(w) for w in s.split(' '))
    if all(c.islower() for c in letters):
        return ' '.join(cap(w) if w[:1].isascii() else w for w in s.split(' '))
    return s


def balanced(s):
    d = 0
    for c in s:
        if c == '(': d += 1
        elif c == ')':
            d -= 1
            if d < 0: return False
    return d == 0


def split_trailing(s):
    """'Base (Alt)' -> ('Base', 'Alt'); nested brackets inside Alt are allowed. None if no trailing bracket."""
    if not s.endswith(')'): return None
    d = 0
    for i in range(len(s) - 1, -1, -1):
        if s[i] == ')': d += 1
        elif s[i] == '(':
            d -= 1
            if d == 0:
                base = s[:i].strip()
                return (base, s[i + 1:-1].strip()) if base else None
    return None


def rejoin_split_words(s, vocab):
    """'Solanum Me longena' -> 'Solanum Melongena' when the joined word is a word of the record's own name."""
    toks = s.split(' ')
    out = []; i = 0
    while i < len(toks):
        joined = False
        for n in (3, 2):
            if i + n <= len(toks):
                j = ''.join(toks[i:i + n])
                if j.lower() in vocab and not all(t.lower() in vocab for t in toks[i:i + n]):
                    out.append(j if not j.isupper() and not j.islower() else j); i += n; joined = True; break
        if not joined:
            out.append(toks[i]); i += 1
    return ' '.join(out)


def badness(s):
    """Lower is a more normal spelling. Used only to choose between variants that compare equal."""
    letters = [c for c in s if c.isalpha()]
    odd_case = 1 if letters and (all(c.isupper() for c in letters) and len(letters) > 4 and not CI_CODE.match(s)) else 0
    lower = 1 if letters and all(c.islower() for c in letters) else 0
    return (odd_case * 2 + lower + len(re.findall(r' [-/,.]|[-,.] |\w\(|\)\w', s)) * 2, s.count(' ') * -0)


def clean_record(name, inci, raw, other_names):
    """Returns (after, dropped) where dropped is a list of {entry, reason}."""
    name_k, inci_k = key(name), key(inci or '')
    vocab = {w.lower() for w in re.findall(r'[A-Za-z]{5,}', name + ' ' + (inci or ''))}
    kept = []      # [key, text, key without bracket content]
    manual = {key(x) for x in MANUAL_DROP.get(name.lower(), [])}
    name_parts = {key(m) for m in re.findall(r'\(([^()]*)\)', name)} | {key(re.sub(r'\s*\([^()]*\)\s*$', '', name))} - {name_k, ''}
    dropped = []

    def offer(text, src, promoted=False):
        text = recase(REWRITE.get(text, text)); k = key(text)
        if k in manual: dropped.append({'entry': src, 'reason': 'reviewed by hand: not an alternative name (%s)' % text}); return
        if k in name_parts: dropped.append({'entry': src, 'reason': 'already part of the name'}); return
        nb = key(re.sub(r'\([^()]*\)', '', text))
        inner = [m.strip().lower() for m in re.findall(r'\(([^()]*)\)', text)]
        if inner and nb != k:
            for item in kept:
                if item[2] == nb and item[0] != k and not (set(inner) & SECOND_COMMON_OK):
                    dropped.append({'entry': src, 'reason': 'bracket variant of an earlier entry (typo or different plant name)'}); return
        if k == name_k: dropped.append({'entry': src, 'reason': 'same as the name'}); return
        if inci_k and k == inci_k: dropped.append({'entry': src, 'reason': 'same as the INCI name'}); return
        if re.search(r'CI \d{5}', text) and not CI_CODE.match(text):
            dropped.append({'entry': src, 'reason': 'mixes a colour code with other text'}); return
        if sum(c.isalpha() for c in text) < 3 and not CI_CODE.match(text):
            dropped.append({'entry': src, 'reason': 'fewer than 3 letters'}); return
        if promoted and k in other_names:
            dropped.append({'entry': src, 'reason': 'bracket names a different ingredient record (%s); not listed as a synonym' % text}); return
        for item in kept:
            if item[0] == k:
                if badness(text) < badness(item[1]): item[1] = text
                dropped.append({'entry': src, 'reason': 'same as an earlier entry'}); return
        kept.append([k, text, nb if inner else None])

    for src in raw:
        if HANGUL.search(src): dropped.append({'entry': src, 'reason': 'contains Korean text'}); continue
        s = tidy(src)
        if not s: dropped.append({'entry': src, 'reason': 'nothing left after cleaning'}); continue
        if not balanced(s): dropped.append({'entry': src, 'reason': 'unbalanced brackets'}); continue
        s = rejoin_split_words(s, vocab)
        if s.startswith('(') and s.endswith(')') and balanced(s[1:-1]): s = s[1:-1].strip()   # "(Water/Aqua)"
        s = re.sub(r'^\([^()]*\)\s*', '', s)                                                  # "(1step) Aqua/Water"
        if key(s) in (name_k, inci_k) or key(re.sub(r'\([^()]*\)', '', s)) == name_k and any(
                key(m) and key(m) in name_k for m in re.findall(r'\(([^()]*)\)', s)):
            offer(s if key(s) in (name_k, inci_k) else name, src); continue
        if JUNK.search(s): dropped.append({'entry': src, 'reason': 'marketing or product-step wording'}); continue
        parts = [p.strip() for p in s.split('/')]
        if len(parts) > 1 and any(key(p) in (name_k, inci_k) for p in parts) and all(
                not split_trailing(p) or key(split_trailing(p)[0]) in (name_k, inci_k) or key(split_trailing(p)[1]) in (name_k, inci_k) for p in parts):
            # "Water/Aqua/Eau": the same ingredient in several languages; each part is its own entry
            for p in parts:
                sp = split_trailing(p)
                for q in (sp if sp else (p,)):
                    if balanced(q): offer(tidy(q), src)
            continue
        alt = None
        # peel trailing brackets: notes and amounts are removed, a real alternative name is split off
        while True:
            sp = split_trailing(s)
            if not sp: break
            base, inner = sp
            if AMOUNT.search(inner) or not re.search(r'[A-Za-z]{3}', inner) and not CI_CODE.match(tidy(inner)):
                dropped.append({'entry': src, 'reason': 'bracket with an amount or code removed: (%s)' % inner}); s = base; continue
            if NOTE.search(inner) or ',' in inner:
                dropped.append({'entry': src, 'reason': 'bracket with a function/marketing note removed: (%s)' % inner}); s = base; continue
            if key(base) in (name_k, inci_k) or key(inner) in (name_k, inci_k) or CI_CODE.match(tidy(inner)) or CI_CODE.match(base) \
                    or any(item[0] == key(base) for item in kept):
                alt = tidy(inner); s = base
            break
        if AMOUNT.search(s) and not split_trailing(s):
            dropped.append({'entry': src, 'reason': 'contains a percentage or amount'}); continue
        offer(s, src)
        for a in ([p.strip() for p in alt.split('/')] if alt and any(key(p) in (name_k, inci_k) for p in alt.split('/')) else [alt] if alt else []):
            offer(a, src, promoted=True)
    after = [item[1] for item in kept]
    for t in after[CAP:]: dropped.append({'entry': t, 'reason': 'over the limit of %d entries' % CAP})
    return after[:CAP], dropped


def fetch():
    from shopify_api import paginate
    for n in paginate(READ, ['metaobjects']):
        f = {x['key']: x['value'] for x in n['fields']}
        yield {'id': n['id'], 'handle': n['handle'], 'name': f.get('name') or '', 'inci_name': f.get('inci_name') or '',
               'synonyms': json.loads(f.get('synonyms') or '[]')}


def read_jsonl(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def backup():
    if os.path.exists(BACKUP):
        print('backup already exists (%d records); not overwritten' % len(read_jsonl(BACKUP))); return
    rows = sorted(fetch(), key=lambda r: r['handle'])
    with open(BACKUP, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('backup written: %d records, %d synonym entries' % (len(rows), sum(len(r['synonyms']) for r in rows)))


def plan():
    rows = read_jsonl(BACKUP)
    names = {}
    for r in rows:
        for v in (r['name'], r['inci_name']):
            if v: names.setdefault(key(v), set()).add(r['handle'])
    out = []
    for r in rows:
        others = {k for k, hs in names.items() if hs - {r['handle']}}
        after, dropped = clean_record(r['name'], r['inci_name'], r['synonyms'], others)
        out.append({'handle': r['handle'], 'name': r['name'], 'before': r['synonyms'], 'after': after, 'dropped': dropped})
    with open(CLEAN, 'w', encoding='utf-8') as f:
        for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
    ch = sum(1 for o in out if o['before'] != o['after'])
    print('planned %d records: %d change, %d stay; entries %d -> %d' % (
        len(out), ch, len(out) - ch, sum(len(o['before']) for o in out), sum(len(o['after']) for o in out)))
    return out


def sample():
    rows = {o['handle']: o for o in read_jsonl(CLEAN)}
    by_name = {o['name']: o for o in rows.values()}
    top = []
    for line in list(open(COUNTS, encoding='utf-8'))[1:]:
        n = line.split('\t')[0]
        if n in by_name: top.append(by_name[n])
        if len(top) == 30: break
    rest = [o for o in rows.values() if o['before'] != o['after'] and o not in top]
    step = max(1, len(rest) // 30)
    for o in top + rest[::step][:30]:
        print('== %s (%s)' % (o['name'], o['handle']))
        print('   before:', ' | '.join(o['before'])); print('   after: ', ' | '.join(o['after']) or '(empty)')


def load():
    from shopify_api import gql
    want = {o['handle']: o['after'] for o in read_jsonl(CLEAN)}
    sent = same = 0
    for r in fetch():
        if r['handle'] not in want or r['synonyms'] == want[r['handle']]:
            same += 1; continue
        res = gql(UPDATE, {'id': r['id'], 'm': {'fields': [{'key': 'synonyms', 'value': json.dumps(want[r['handle']], ensure_ascii=False)}]}})['metaobjectUpdate']
        assert not res['userErrors'], (r['handle'], res['userErrors'])
        assert res['metaobject']['handle'] == r['handle']
        sent += 1
    print('updated %d records, left %d untouched (already as planned)' % (sent, same))


def verify():
    want = {o['handle']: o['after'] for o in read_jsonl(CLEAN)}
    got = {r['handle']: r['synonyms'] for r in fetch()}
    diff = [h for h in want if got.get(h) != want[h]]
    print('records in Shopify: %d, in plan: %d, different from plan: %d %s' % (len(got), len(want), len(diff), diff[:10]))
    return not diff and len(got) == len(want)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    if mode == 'backup': backup()
    elif mode == 'plan': plan()
    elif mode == 'sample': sample()
    elif mode == 'load': load()
    elif mode == 'verify': sys.exit(0 if verify() else 1)
    else: sys.exit('unknown mode')
