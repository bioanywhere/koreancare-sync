#!/usr/bin/env python3
"""AI-written product descriptions (product metafield beauty.description_ai).

Usage:  python3 descriptions.py check     # validate product_descriptions.jsonl against targets.jsonl, no network
        python3 descriptions.py load      # write changed values to Shopify (metafieldsSet, 25 per call)
        python3 descriptions.py verify    # read back and compare; also proves no product with supplier text has one

Files:  targets.jsonl               the facts per product, written by gather_facts.py (run that first)
        product_descriptions.jsonl  one line per product: id, handle, title, facts_used, description

Safe to re-run. Only the metafield beauty.description_ai is ever written; descriptionHtml, titles, tags and the
custom.* supplier fields are never sent. A value is written only when it differs from what is stored. `load`
refuses to write to a product that is not in targets.jsonl (= whose supplier About text is not empty), and it
re-reads the product's description right before writing, so a product that has received supplier text in the
meantime is skipped. `verify` lists such products; the theme does not show the AI text for them anyway.
"""
import json, os, re, sys
from common import HERE, read_jsonl, split_description

DESCS = os.path.join(HERE, 'product_descriptions.jsonl')
TARGETS = os.path.join(HERE, 'targets.jsonl')
MAX_WORDS, MAX_SENTENCES = 60, 3

# Wording that must not appear (medical / drug framing, invented qualities, protection claims).
BANNED = re.compile(r'\b(treat\w*|cure\w*|heal(s|ing|ed)?|prevent\w*|anti-?inflammator\w*|inflammat\w*|acne|eczema|'
                    r'psoriasis|rosacea|dermatitis|infection\w*|disease\w*|wound\w*|antibacterial|antiseptic|medic(al|ine|ated)\w*|'
                    r'therap\w*|clinical\w*|proven|stud(y|ies)|sunburn|cancer|anti-?age?ing|wrinkle\w*|repair\w*|'
                    r'whiten\w*|bleach\w*|dermatolog\w*|hypoallergenic|non-?comedogenic|award\w*|best-?sell\w*|'
                    r'all skin types|cruelty|clean beauty|natural(ly)?|organic|safe|gentle formula|lightweight|'
                    r'protect\w*|block\w*|broad.spectrum|waterproof|long-?(lasting|wear\w*)|full coverage|coverage|'
                    r'luxur\w*|amazing|perfect\w*|miracle|guarantee\w*|effective\w*|soothes?|calms?|brightens?|firms?|'
                    r'hydrates?|nourish\w*|rejuvenat\w*|plump\w*)\b', re.I)
TITLE_ONLY = re.compile(r'\b(vegan)\b', re.I)          # allowed only when the title or a tag says it
NO_BENEFIT = re.compile(r'often chosen|commonly used|chosen for|used in products for|helps?\b|good for|ideal', re.I)

# Ingredient words a description may use -> pattern that must be found in the product's own data
# (ingredient text, linked ingredient names, title, or the supplier's How to use text).
VOCAB = {
    'niacinamide': 'niacinamide', 'retinol': 'retinol', 'retinal': 'retinal', 'bakuchiol': 'bakuchiol',
    'vitamin c': r'ascorb|vitamin c|vita[ -]?c', 'ascorbic acid': 'ascorbic acid', 'ascorbyl glucoside': 'ascorbyl glucoside',
    'vitamin b12': 'cyanocobalamin', 'cyanocobalamin': 'cyanocobalamin', 'vitamin b5': r'panthenol|b5',
    'hyaluron': 'hyaluron', 'hyaluronic acid': 'hyaluron', 'sodium hyaluronate': 'sodium hyaluronate', 'hydrolyzed collagen': 'hydrolyzed collagen', 'ceramides': 'ceramide', 'peptides': 'peptide', 'oils': r'\boil\b', 'collagen': 'collagen', 'ceramide': r'ceramide|\bcera', 'peptide': 'peptide',
    'panthenol': 'panthenol', 'allantoin': 'allantoin', 'adenosine': 'adenosine', 'betaine': 'betaine',
    'centella': 'centella', 'cica': 'cica', 'squalane': 'squalane', 'shea': r'shea|butyrospermum', 'glycerin': 'glycerin',
    'urea': r'\burea\b', 'salicylic': 'salicylic', 'glycolic': 'glycolic', 'lactic acid': 'lactic acid',
    'gluconolactone': 'gluconolactone', 'kojic': 'kojic', 'tranexamic': 'tranexamic', 'azelaic': 'azelaic',
    'arbutin': 'arbutin', 'caffeine': 'caffeine', 'honey': r'\bhoney\b', 'beeswax': 'beeswax', 'propolis': 'propolis',
    'ginseng': 'ginseng', 'tocopherol': 'tocopherol', 'fragrance': r'fragrance|parfum', 'alcohol': r'alcohol denat|denatured alcohol',
    'soybean': r'soja|soybean', 'jojoba': 'jojoba', 'olive': r'olea europaea|olive', 'macadamia': 'macadamia',
    'sunflower': r'helianthus|sunflower', 'almond': r'amygdalus|almond', 'avocado': r'persea|avocado',
    'meadowfoam': r'limnanthes|meadowfoam', 'grape': r'vitis vinifera|grape', 'camellia': 'camellia japonica',
    'green tea': 'camellia sinensis', 'tea tree': r'tea tree|melaleuca', 'heartleaf': r'houttuynia|heartleaf',
    'chamomile': r'chamomilla|chamomile', 'laver': 'porphyra', 'catnip': 'nepeta', 'mung bean': 'phaseolus radiatus',
    'noni': r'noni|morinda', 'lemon': r'citrus limon|lemon', 'turmeric': r'curcuma|turmeric|tumeric',
    'pdrn': r'pdrn|sodium dna', 'sodium dna': 'sodium dna', 'bamboo': r'bambusa|bamboo', 'rice': r'oryza|\brice\b',
    'charcoal': 'charcoal', 'black salt': 'black salt', 'sea salt': 'sea salt', 'talc': r'\btalc\b',
    'dimethicone': 'dimethicone', 'propanediol': 'propanediol', 'butylene glycol': 'butylene glycol',
    'dipropylene glycol': 'dipropylene glycol', 'cholesterol': 'cholesterol', 'sponge': 'hydrolyzed sponge',
    'astragalus': 'astragalus membranaceus', 'orchid': 'orchid', 'ethylhexyl stearate': 'ethylhexyl stearate',
    'ethylhexyl palmitate': 'ethylhexyl palmitate', 'isopropyl myristate': 'isopropyl myristate',
    'diisostearyl malate': 'diisostearyl malate', 'cocamidopropyl betaine': 'cocamidopropyl betaine',
    'potassium cocoyl glycinate': 'potassium cocoyl glycinate', 'coco-glucoside': 'coco-glucoside',
    'decyl glucoside': 'decyl glucoside', 'disodium cocoyl glutamate': 'disodium cocoyl glutamate',
    'olefin sulfonate': 'olefin sulfonate', 'laureth sulfosuccinate': 'laureth sulfosuccinate',
    'myristic': 'myristic acid', 'stearic': 'stearic acid', 'caprylic/capric triglyceride': 'caprylic/capric triglyceride',
    'kiwi': 'kiwi', 'jericho rose': 'jericho rose', 'red bean': 'red bean', 'chrysanthemum': 'chrysanthemum',
    'polymacon': 'polymacon', 'hema': r'\bhema\b', 'spicule': 'spicule', 'wax': r'wax|ceresin',
    'seaweed': r'undaria|laminaria|ecklonia|porphyra', 'glutathio': 'glutathio', 'plant extracts': 'extract',
    'zinc': 'zinc', 'snail': 'snail', 'mugwort': 'artemisia', 'licorice': 'glycyrrhiza', 'aloe': 'aloe',
    'coconut': 'coco', 'argan': 'argania', 'vitamin e': 'tocopher', 'vitamin a': r'retin|vita-a', 'probiotic': r'lactobacillus|bifida',
    'galactomyces': 'galactomyces', 'bifida': 'bifida', 'bean': r'\bbean\b|soja|phaseolus', 'azulene': 'azulene',
    'exosome': r'exosome|vesicle', 'paraben': 'paraben', 'silicone': 'siloxane|methicone', 'mica': r'\bmica\b',
}
WORDS_OK = set('one two three four five six seven eight nine ten'.split())


def raw_ingredients(t):
    raw = t.get('custom_ingredients') or t.get('ingredients_in_description') or ''
    return re.sub(r'^\s*Full Ingredients\s*', '', raw)


def ing_parts(t):
    return [p.strip() for p in re.split(r',(?!\d)|\n', raw_ingredients(t)) if p.strip()]


def source_text(t):
    """Everything a description may draw on, lower case."""
    linked = ' ; '.join(i['name'] or '' for i in t.get('ingredient_list', []))
    return ' \n '.join([t['title'], ' '.join(t['tags']), ' '.join(t.get('variants', [])), raw_ingredients(t), linked,
                        ' '.join(t.get('ingredients_unmatched', [])), t.get('how_to_use', ''), t.get('custom_how_to_use', '')]).lower()


def numbers(s):
    """Numbers in a text, both as written ("3,497", "1.5") and as their single digit groups ("1,2,3" -> 1, 2, 3)."""
    out = set()
    for m in re.findall(r'\d+(?:[.,]\d+)*', s):
        out.add(m.lstrip('0') or '0')
        out.update(g.lstrip('0') or '0' for g in re.split(r'[.,]', m))
    return out


def mentions(desc, t):
    """Ingredient words used in the description: (word, found?, position in the label list or None, list length)."""
    src = source_text(t); parts = ing_parts(t); low = desc.lower(); out = []
    for word, pat in VOCAB.items():
        if not re.search(r'(?<![a-z])' + re.escape(word) + (r'(?![a-z])' if len(word) < 10 else ''), low):
            continue
        found = re.search(pat, src) is not None
        pos = next((k + 1 for k, p in enumerate(parts) if re.search(pat, p.lower())), None)
        out.append((word, found, pos, len(parts)))
    return out


def check(descs, targets):
    problems = []; seen = set()
    for n, d in enumerate(descs, 1):
        def bad(msg): problems.append('line %d %s: %s' % (n, d.get('handle'), msg))
        t = targets.get(d['id'])
        if d['id'] in seen: bad('duplicate id')
        seen.add(d['id'])
        if not t:
            bad('not in targets.jsonl (the product has supplier About text or no longer exists)'); continue
        if t['handle'] != d['handle'] or t['title'] != d['title']: bad('handle or title differs from targets.jsonl')
        desc = d['description']
        if desc != desc.strip() or '\n' in desc or '<' in desc: bad('must be one plain line without HTML')
        if len(desc.split()) > MAX_WORDS: bad('longer than %d words (%d)' % (MAX_WORDS, len(desc.split())))
        if len(re.findall(r'[.!?]["\']?(\s|$)', re.sub(r'\b(No|ver|Ver|Dr|vs)\.', r'\1', desc))) > MAX_SENTENCES:
            bad('more than %d sentences' % MAX_SENTENCES)
        src = source_text(t)
        own = desc      # shade and version names are quoted from the product, so they are not judged as wording
        for v in sorted(t.get('variants', []), key=len, reverse=True):
            own = own.replace(v, ' ')
        for m in BANNED.finditer(own):
            bad('banned wording: %r' % m.group(0))
        for m in TITLE_ONLY.finditer(desc):
            if m.group(0).lower() not in (t['title'] + ' ' + ' '.join(t['tags'])).lower(): bad('%r is not in the title or tags' % m.group(0))
        regulated = bool({'colorlens', 'innerbeauty'} & set(t['tags']))
        if (regulated or 'kpopgoods' in t['tags']) and NO_BENEFIT.search(desc): bad('benefit wording on a regulated / non-cosmetic product')
        allowed = numbers(src) | {str(len(t.get('variants', [])))}
        for num in numbers(desc) - allowed:
            bad('number %s is not in the title, variants, ingredient text or directions' % num)
        for word, found, pos, total in mentions(desc, t):
            if not found: bad('ingredient word %r is not in this product\'s data' % word)
    return problems


def facts_used(d, t):
    """Plain record of where the statements come from (stored in the file, not in Shopify)."""
    facts = ['title', 'tags: ' + ', '.join(x for x in t['tags'])]
    desc = d['description'].lower()
    if len(t.get('variants', [])) > 1 or any(v.lower() in desc for v in t.get('variants', []) if v not in ('Default Title', 'Default')):
        facts.append('variant names')
    ms = mentions(d['description'], t)
    if ms:
        facts.append('ingredient_status: %s' % t.get('ingredient_status'))
        facts.append('ingredients mentioned: ' + '; '.join(
            '%s (%s)' % (w, ('no. %d of %d in the list' % (pos, total)) if pos else 'from title or directions') for w, f, pos, total in ms))
    how = (t.get('how_to_use') or t.get('custom_how_to_use') or '').lower()
    if how and re.search(r'appl|massag|rins|swip|wip|spray|shak|left on|worn|lather|pat|used|goes on|directions|supplier', desc):
        facts.append('supplier How to use text')
    return facts


READ = '''query($ids: [ID!]!) { nodes(ids: $ids) { ... on Product { id handle descriptionHtml
  ai: metafield(namespace: "beauty", key: "description_ai") { value } } } }'''
SET = '''mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) {
  metafields { id } userErrors { field message code } } }'''
ALL = '''query($cursor: String) { products(first: 100, after: $cursor) { nodes { id handle descriptionHtml
  ai: metafield(namespace: "beauty", key: "description_ai") { value } } pageInfo { hasNextPage endCursor } } }'''


def load(descs):
    from shopify_api import gql
    live = {}
    ids = [d['id'] for d in descs]
    for i in range(0, len(ids), 50):
        for n in gql(READ, {'ids': ids[i:i + 50]})['nodes']:
            if n: live[n['id']] = n
    todo = []; same = skipped = 0
    for d in descs:
        n = live.get(d['id'])
        if not n or split_description(n['descriptionHtml'])[0]:
            skipped += 1; print('  skipped (gone, or has supplier text now): %s' % d['handle']); continue
        if ((n['ai'] or {}).get('value') or '') == d['description']:
            same += 1; continue
        todo.append({'ownerId': d['id'], 'namespace': 'beauty', 'key': 'description_ai',
                     'type': 'multi_line_text_field', 'value': d['description']})
    for i in range(0, len(todo), 25):
        r = gql(SET, {'m': todo[i:i + 25]})['metafieldsSet']
        assert not r['userErrors'], r['userErrors']
        assert len(r['metafields']) == len(todo[i:i + 25])
    print('written %d, already up to date %d, skipped %d' % (len(todo), same, skipped))


def verify(descs):
    from shopify_api import paginate
    want = {d['id']: d['description'] for d in descs}
    have = wrong = with_supplier = stray = blank_no_ai = total = 0; bad = []
    for p in paginate(ALL, ['products']):
        total += 1
        v = (p['ai'] or {}).get('value')
        about = split_description(p['descriptionHtml'])[0]
        if v:
            have += 1
            if about: with_supplier += 1; bad.append('has supplier text AND an AI description: ' + p['handle'])
            if p['id'] not in want: stray += 1; bad.append('AI description not in the file: ' + p['handle'])
            elif want[p['id']] != v: wrong += 1; bad.append('differs from the file: ' + p['handle'])
        elif p['id'] in want and not about:
            wrong += 1; bad.append('missing in Shopify: ' + p['handle'])
        elif not about:
            blank_no_ai += 1; bad.append('no About text and no AI description (new product? run gather_facts.py): ' + p['handle'])
    print('%d products; %d have beauty.description_ai; %d differ from or are missing against the file; '
          '%d not in the file; %d on products with supplier About text; %d with no About text and no AI description'
          % (total, have, wrong, stray, with_supplier, blank_no_ai))
    for b in bad[:40]: print('  ' + b)
    return not (wrong or stray or with_supplier)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'check'
    descs = read_jsonl(DESCS); targets = {t['id']: t for t in read_jsonl(TARGETS)}
    problems = check(descs, targets)
    todo = [t for i, t in targets.items() if i not in {d['id'] for d in descs}]
    print('%d descriptions, %d targets without one, %d problems' % (len(descs), len(todo), len(problems)))
    for p in problems: print('  ' + p)
    for t in todo[:50]: print('  no description yet: %s | %s' % (t['handle'], t['title']))
    if problems: sys.exit(1)
    if mode == 'load': load(descs)
    if mode == 'verify': sys.exit(0 if verify(descs) else 1)
