#!/usr/bin/env python3
"""Refill estimate for every variant: how long one pack lasts and which refill interval to recommend.

    python3 refill/estimate.py            # dry run: totals, and what would change in Shopify
    python3 refill/estimate.py --write    # write the refill.* metafields (variants and products)

Reads pack/data/catalog.jsonl (run pack/export_catalog.py first) and pack/data/final.jsonl (pack/apply_pack.py).

    days = pack size / (amount per use x uses per day)

- Pack size: the pack.* metafields (total ml / g, or single-use pieces). Never the product title.
- Amount per use and uses per week: USAGE below, one row per product type. These are typical-use ASSUMPTIONS
  (model "typical-use-v1"), not measurements and not taken from the brands. Each estimate stores its basis so it can
  be shown to the customer, who can always choose another interval.
- The product's own "How to use" text overrides the default frequency when it states one ("2-3 times a week",
  "morning and evening", "at night").
- recommended interval: the longest subscription interval (INTERVALS, weeks) that still arrives before the pack
  runs out; a pack that lasts less than the shortest interval gets the shortest one.

Future AI Beauty Expert: a per-customer prediction only has to write the same fields (or a customer-level override)
with another `refill.model` value; the theme reads the fields and does not know the formula.
"""
import argparse, collections, html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'ingredient-audit', 'normalized', 'load'))

MODEL = 'typical-use-v1'
INTERVALS = [4, 6, 8, 12]          # weeks; must match the options of the Subscribe & Save plan
# product type -> (amount per use in ml or g, uses per week, wording, subscribe-eligible)
# For single-use products (sheets, pads, patches) the amount per use is in pieces.
USAGE = {
    'Cleanser':             (1.5, 14, 'a small amount, morning and evening', True),
    'Cleansing oil & balm': (3.0, 7, 'two to three pumps or a scoop, every evening', True),
    'Toner':                (2.5, 14, 'a palmful or a soaked cotton pad, morning and evening', True),
    'Essence':              (1.5, 14, 'two to three drops or pumps, morning and evening', True),
    'Serum & ampoule':      (0.5, 14, 'two to three drops, morning and evening', True),
    'Eye care':             (0.15, 14, 'a grain-of-rice amount per eye, morning and evening', True),
    'Cream':                (0.5, 14, 'a pearl-sized amount, morning and evening', True),
    'Lotion & emulsion':    (1.0, 14, 'one to two pumps, morning and evening', True),
    'Face oil':             (0.25, 7, 'two to three drops, once a day', True),
    'Mist':                 (1.0, 14, 'a few sprays, twice a day', True),
    'Sunscreen':            (1.2, 7, 'a quarter teaspoon for the face, every morning', True),
    'Sun stick':            (0.35, 7, 'a few swipes over the face, every day', True),
    'Sun cushion':          (0.4, 7, 'two to three pats of the puff, every day', True),
    'Sleeping mask':        (2.0, 3, 'a thin layer, about three nights a week', True),
    'Wash-off mask':        (5.0, 2, 'an even layer, about twice a week', True),
    'Exfoliator & peel':    (2.0, 2, 'about twice a week', True),
    'Spot care':            (0.1, 7, 'a dab on the spot, once a day while needed', True),
    'Lip care':             (0.05, 21, 'a thin layer, about three times a day', True),
    'Body care':            (6.0, 7, 'once a day', True),
    'Hair care':            (7.0, 4, 'about four washes or uses a week', True),
    'Sheet mask':           (1, 2, 'one sheet, about twice a week', True),
    'Toner pad':            (1, 7, 'one pad a day', True),
    'Patches':              (1, 3, 'one application, about three times a week', True),
    # make-up lasts long and depends on the shade and the look: estimated, but not offered as a refill by default
    'Base makeup':          (0.4, 5, 'one application, about five days a week', False),
    'Primer':               (0.4, 5, 'one application, about five days a week', False),
    'Concealer & setting':  (0.1, 5, 'one application, about five days a week', False),
    'Lip makeup':           (0.03, 5, 'one application, about five days a week', False),
    'Blush & cheek':        (0.02, 5, 'one application, about five days a week', False),
    'Eye & brow makeup':    (0.02, 5, 'one application, about five days a week', False),
}
NO_ESTIMATE = {'Set & kit', 'Colour lenses', 'K-pop album', 'Beauty tools', 'Nails', 'Fragrance', None}
PAD_ML = 2.4            # a soaked pad holds about this much essence: used only when a pad jar states ml but no pad count
PIECE_USE = {'pair': 1, 'patch': 2}   # eye patches are worn two at a time; pairs one pair

WEEKLY = re.compile(r'(?:(\d)\s*(?:-|~|to|or)\s*)?(\d)\s*(?:times?|x)\s*(?:a|per|each|every)\s*week|(once|twice)(?:\s*or\s*(twice|three times))?\s*(?:a|per|every)\s*week|every\s*(other|\d)\s*days?|(\d)\s*(?:-|~|to)\s*(\d)\s*times\s*weekly', re.I)
WORD = {'once': 1, 'twice': 2, 'three times': 3}


def how_text(p):
    h = ((p.get('how') or {}).get('value') or '')
    if not h.strip():
        d = p.get('descriptionHtml') or ''
        m = '<p><strong>How to use</strong></p>'
        if m in d:
            h = d.split(m)[-1].split('<p><strong>Ingredients</strong></p>')[0]
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))


def stated_frequency(text, default):
    """(uses per week, wording) when the product's own directions state a frequency, else None."""
    m = WEEKLY.search(text)
    if m:
        if m.group(2):
            lo, hi = int(m.group(1) or m.group(2)), int(m.group(2)); n = (lo + hi) / 2.0
            return n, '%s times a week, as the directions say' % (('%d-%d' % (lo, hi)) if lo != hi else str(hi))
        if m.group(3):
            lo = WORD[m.group(3).lower()]; hi = WORD[m.group(4).lower()] if m.group(4) else lo
            return (lo + hi) / 2.0, '%s a week, as the directions say' % (m.group(3).lower() + (' or ' + m.group(4).lower() if m.group(4) else ''))
        if m.group(5):
            d = 2 if m.group(5).lower() == 'other' else max(1, int(m.group(5)))
            return 7.0 / d, 'every %s, as the directions say' % ('other day' if d == 2 else '%d days' % d)
        if m.group(6):
            lo, hi = int(m.group(6)), int(m.group(7))
            return (lo + hi) / 2.0, '%d-%d times a week, as the directions say' % (lo, hi)
    if default == 14:
        both = re.search(r'morning and (evening|night)|am and pm|twice (a|per) day|day and night|morning (&|/) (evening|night)|am/pm', text, re.I)
        if not both:
            if re.search(r'\b(at night|before bed|bedtime|in the evening|every evening|every night|night ?time)\b', text, re.I) and not re.search(r'morning|\bam\b|daytime', text, re.I):
                return 7, 'once a day in the evening, as the directions say'
            if re.search(r'\b(in the morning|every morning)\b', text, re.I) and not re.search(r'evening|night|\bpm\b', text, re.I):
                return 7, 'once a day in the morning, as the directions say'
    return None


def recommend(days):
    weeks = days / 7.0
    fit = [w for w in INTERVALS if w <= weeks * 1.08]       # 8% slack: a 27-day pack still gets the 4-week plan
    return fit[-1] if fit else INTERVALS[0]


def estimate(kind, mf, text):
    """mf: the variant's pack fields. Returns the refill fields, or None when no estimate is possible."""
    if kind in NO_ESTIMATE or kind not in USAGE or mf.get('packaging') == 'kit':
        return None
    dose, per_week, wording, eligible = USAGE[kind]
    total, pieces, ptype = mf.get('total'), mf.get('pieces'), mf.get('piece_type')
    conf = 'medium'
    piece_kind = kind in ('Sheet mask', 'Toner pad', 'Patches')
    stated = stated_frequency(text, per_week)
    if stated:
        per_week, wording = stated[0], ((wording.split(',')[0] + ', ' + stated[1]) if ',' in wording else stated[1])
    if piece_kind or (pieces and ptype in ('sheet', 'pad', 'patch', 'pair', 'capsule', 'ampoule') and kind != 'Cleanser'):
        if not piece_kind:
            # e.g. an ampoule kit or a patch sold under another type: one piece per use at the type's frequency
            dose = 1; wording = 'one %s per use, %s' % (ptype, wording.split(', ', 1)[-1])
        dose_unit = 'piece'
        if pieces:
            n = pieces
        elif kind == 'Sheet mask' or ptype == 'sheet':
            n = mf.get('items') or 1                       # "25 ml" sheet mask: one sheet per item
        elif kind == 'Toner pad' and total:
            n = round(total / PAD_ML); conf = 'low'        # pad count not stated: estimated from the essence volume
        else:
            return None
        dose = PIECE_USE.get(ptype, 1) if kind == 'Patches' else dose
        if kind == 'Patches' and ptype == 'patch' and 'spot' in (mf.get('title') or '').lower():
            return None                                    # spot patches are used as needed
        uses = n / float(dose)
    else:
        if not total or mf.get('unit') not in ('ml', 'g'):
            return None
        dose_unit = mf['unit']
        uses = total / dose
    days = int(round(uses / (per_week / 7.0)))
    if days < 3:
        return None
    if mf.get('confidence') == 'medium' and conf != 'low':
        conf = 'medium'
    if not eligible or days > 400:
        conf = 'low'
    weeks = recommend(days)
    long_lasting = days > INTERVALS[-1] * 7 * 1.5           # lasts much longer than the longest interval
    basis = 'Typical use: %s. Based on %s%s.' % (
        wording, ('%g %s' % (mf['total'], mf['unit'])) if dose_unit != 'piece' else ('%d %s%s' % (n, {'piece': 'piece'}.get(ptype, ptype or 'piece'), '' if n == 1 else ('es' if (ptype or '').endswith('ch') else 's'))),
        '' if conf != 'low' or eligible else ' (make-up use varies a lot)')
    return {'days': days, 'weeks': weeks, 'uses_per_week': round(per_week, 2), 'dose': dose, 'dose_unit': dose_unit,
            'basis': basis[:250], 'confidence': conf, 'eligible': bool(eligible and not long_lasting and days >= 10), 'model': MODEL}


VKEYS = ['days', 'weeks', 'uses_per_week', 'dose', 'dose_unit', 'basis', 'confidence', 'eligible', 'model']
PKEYS = ['days', 'weeks', 'eligible', 'basis', 'confidence', 'model']
TYPES = {'days': 'number_integer', 'weeks': 'number_integer', 'uses_per_week': 'number_decimal', 'dose': 'number_decimal', 'eligible': 'boolean'}
DEFS = {
    'days': ('Refill: estimated days a pack lasts', 'Estimated number of days one pack lasts with typical use.'),
    'weeks': ('Refill: recommended interval (weeks)', 'Recommended refill interval in weeks: the longest subscription interval that arrives before the pack runs out.'),
    'uses_per_week': ('Refill: uses per week', 'Uses per week assumed by the estimate.'),
    'dose': ('Refill: amount per use', 'Amount per use assumed by the estimate, in refill.dose_unit.'),
    'dose_unit': ('Refill: unit of the amount per use', 'ml, g or piece.'),
    'basis': ('Refill: basis of the estimate', 'Plain-language basis of the estimate, shown to customers.'),
    'confidence': ('Refill: confidence', 'medium = typical-use assumption on a known pack size; low = pack size or use is uncertain.'),
    'eligible': ('Refill: suggest a subscription', 'True when a recurring refill makes sense for this product (a consumable that runs out within the subscription intervals).'),
    'model': ('Refill: model', 'Which model produced the estimate (typical-use-v1 today; a per-customer AI model later).'),
}


def fmt(k, v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if TYPES.get(k) == 'number_integer':
        return str(int(v))
    if TYPES.get(k) == 'number_decimal':
        return ('%.4f' % float(v)).rstrip('0').rstrip('.')
    return str(v)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); ap.add_argument('--define', action='store_true'); a = ap.parse_args()
    pack = collections.defaultdict(dict)
    for line in open(os.path.join(ROOT, 'pack', 'data', 'final.jsonl'), encoding='utf-8'):
        r = json.loads(line); pack[r['variant_id']] = dict(r['mf'], title=r['title'])
    rows, have, prod = [], {}, {}
    for line in open(os.path.join(ROOT, 'pack', 'data', 'catalog.jsonl'), encoding='utf-8'):
        p = json.loads(line)
        kind = (p.get('kind') or {}).get('value')
        text = how_text(p)
        have[p['id']] = {n['key']: n['value'] for n in (p.get('refill') or {'nodes': []})['nodes']}
        ests = []
        for v in p['variants']:
            have[v['id']] = {n['key']: n['value'] for n in (v.get('refill') or {'nodes': []})['nodes']}
            e = estimate(kind, pack.get(v['id'], {}), text)
            ests.append(e)
            rows.append({'product_id': p['id'], 'variant_id': v['id'], 'handle': p['handle'], 'title': p['title'], 'variant': v['title'], 'kind': kind,
                         'pack': pack.get(v['id'], {}).get('label'), 'refill': e})
        got = [e for e in ests if e]
        if got and len(got) == len(ests) and len({(e['days'], e['weeks'], e['eligible']) for e in got}) == 1:
            prod[p['id']] = {k: got[0][k] for k in PKEYS}
        elif got:
            prod[p['id']] = {'eligible': any(e['eligible'] for e in got), 'model': MODEL}
        else:
            prod[p['id']] = {}
    with open(os.path.join(HERE, 'data', 'refill.jsonl'), 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    est = [r for r in rows if r['refill']]
    print('variants: %d | with an estimate: %d | subscribe-eligible: %d (%d products)' % (
        len(rows), len(est), sum(1 for r in est if r['refill']['eligible']), len({r['product_id'] for r in est if r['refill']['eligible']})))
    print('recommended interval (eligible):', dict(sorted(collections.Counter(r['refill']['weeks'] for r in est if r['refill']['eligible']).items())))
    print('confidence:', dict(collections.Counter(r['refill']['confidence'] for r in est)))

    if a.define:
        from shopify_api import gql
        made = 0
        for owner, keys in (('PRODUCTVARIANT', VKEYS), ('PRODUCT', PKEYS)):
            for k in keys:
                d = {'namespace': 'refill', 'key': k, 'name': DEFS[k][0], 'description': DEFS[k][1], 'type': TYPES.get(k, 'single_line_text_field'),
                     'ownerType': owner, 'access': {'storefront': 'PUBLIC_READ'}}
                r = gql('mutation($d: MetafieldDefinitionInput!) { metafieldDefinitionCreate(definition: $d) { userErrors { code message } } }', {'d': d})['metafieldDefinitionCreate']
                bad = [e for e in r['userErrors'] if e['code'] != 'TAKEN']
                if bad:
                    print('ERROR', owner, k, bad); return 1
                made += not r['userErrors']
        print('definitions created: %d' % made)

    sets, dels = [], []
    for owner, mf, keys in [(r['variant_id'], r['refill'] or {}, VKEYS) for r in rows] + [(pid, m, PKEYS) for pid, m in prod.items()]:
        cur = have.get(owner, {})
        for k in keys:
            if k in mf:
                val = fmt(k, mf[k])
                same = cur.get(k) == val or (k in cur and TYPES.get(k) == 'number_decimal' and float(cur[k]) == float(val))
                if not same:
                    sets.append({'ownerId': owner, 'namespace': 'refill', 'key': k, 'type': TYPES.get(k, 'single_line_text_field'), 'value': val})
            elif k in cur:
                dels.append({'ownerId': owner, 'namespace': 'refill', 'key': k})
    print('metafields to set: %d, to delete: %d' % (len(sets), len(dels)))
    if not a.write:
        print('dry run: nothing written (add --write)'); return 0
    from shopify_api import gql
    errs = 0
    for i in range(0, len(sets), 25):
        d = gql('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }', {'m': sets[i:i + 25]})
        if d['metafieldsSet']['userErrors']:
            errs += 1; print('ERROR', d['metafieldsSet']['userErrors'][:2])
    for i in range(0, len(dels), 25):
        d = gql('mutation($m: [MetafieldIdentifierInput!]!) { metafieldsDelete(metafields: $m) { userErrors { field message } } }', {'m': dels[i:i + 25]})
        if d['metafieldsDelete']['userErrors']:
            errs += 1
    print('written. batches with errors: %d' % errs)
    return 0

if __name__ == '__main__':
    sys.exit(main())
