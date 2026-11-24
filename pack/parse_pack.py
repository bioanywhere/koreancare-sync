#!/usr/bin/env python3
"""Read a size text ("150ml", "25g*10ea", "165ml. 75 pads", "50ml x 2", "(10 pcs)") into structured pack data.

parse(text, kind) -> dict or None

    amount      net content of ONE item, as a number (25 for "25g*10ea"; 165 for "165ml. 75 pads")
    unit        'ml' or 'g' (mg is converted to g; oz and fl oz are converted only when no metric amount is given)
    items       how many identical items the pack holds (bottles, tubes, pouches ...), 1 when not stated
    pieces      how many single-use pieces the whole pack holds (sheets, pads, patches, pairs, capsules ...), or None
    piece_type  'sheet' | 'pad' | 'patch' | 'pair' | 'capsule' | 'stick' | 'piece' | None
    total       total net content of the pack in `unit` (amount x items), or None when no amount is known
    parts       for kits written as "150ml+50ml+30ml": the list of amounts (total is their sum)
    notes       list of flags: 'typo-unit', 'oz-converted', 'refill', 'kit', 'ambiguous'

`kind` is the product type (beauty.product_type). It decides what a bare "10ea" means: single-use products
(sheet masks, patches, pads, lenses) count pieces; everything else counts items.
"""
import re

NUM = r'(\d+(?:[.,]\d+)?)'
# unit spellings seen in the catalogue, including the supplier's typos (nl and mll stand for ml).
# "100hl" / "300hL" / "700dL" are NOT sizes: they are the strength of VT Reedle Shot products
VOL = {'ml': 'ml', 'mll': 'ml', 'nl': 'ml', 'cc': 'ml'}
TYPO = {'mll', 'nl'}
WT = {'g': 'g', 'gr': 'g', 'gm': 'g', 'mg': 'mg', 'kg': 'kg'}
OZ = {'fl.oz': 29.5735, 'fl oz': 29.5735, 'floz': 29.5735, 'fl. oz': 29.5735, 'oz': 28.3495}
PIECE = {'sheet': 'sheet', 'sheets': 'sheet', 'pad': 'pad', 'pads': 'pad', 'patch': 'patch', 'patches': 'patch',
         'pair': 'pair', 'pairs': 'pair', 'capsule': 'capsule', 'capsules': 'capsule', 'pill': 'capsule',
         'pills': 'capsule', 'tablet': 'capsule', 'tablets': 'capsule', 'stick': 'stick', 'sticks': 'stick',
         'packet': 'piece', 'packets': 'piece', 'pc': 'piece', 'pcs': 'piece', 'p': 'piece', 'pieces': 'piece',
         'piece': 'piece', 'ea': 'ea', 'each': 'ea', 'count': 'piece', 'ct': 'piece', 'masks': 'sheet', 'mask': 'sheet'}
# product types sold as single-use pieces: a bare count is pieces, not bottles
PIECE_KINDS = {'Sheet mask': 'sheet', 'Patches': 'patch', 'Toner pad': 'pad', 'Colour lenses': 'piece',
               'Nails': 'piece', 'Beauty tools': 'piece', 'K-pop album': 'piece',
               # pseudo-kinds the audit passes when the product title itself says what the pieces are
               '_patch': 'patch', '_pad': 'pad', '_sheet': 'sheet'}

AMOUNT = re.compile(NUM + r'\s*(fl\.?\s?oz|mll|ml|nl|cc|kg|mg|gr|gm|g|oz)(?:(?![a-z])|(?=x\s*\d))', re.I)
COUNT = re.compile(NUM + r'\s*(sheets?|pads?|patch(?:es)?|pairs?|capsules?|pills?|tablets?|sticks?|packets?|pieces?|pcs|pc|masks?|each|ea|count|ct|p)(?![a-z])', re.I)
TIMES = re.compile(r'[*x×]\s*(\d+)(?![\d.,]*\s*(?:ml|g|mg|oz|%))', re.I)   # "*2", "x 3" not followed by a unit


def num(s):
    return float(s.replace(',', '.'))


def parse(text, kind=None):
    if not text:
        return None
    t = ' ' + text.strip().lower().replace('×', 'x') + ' '
    t = re.sub(r'(?<=\d)\s+(?=ml\b|g\b)', '', t)
    notes = []
    if 'refill' in t:
        notes.append('refill')
    amounts, oz = [], []
    for m in AMOUNT.finditer(t):
        u = re.sub(r'\s', '', m.group(2).lower())
        v = num(m.group(1))
        if u in VOL:
            if u in TYPO:
                notes.append('typo-unit')
            amounts.append((v, 'ml', m.start(), m.end()))
        elif u in WT:
            if u == 'mg':
                v, u = v / 1000.0, 'g'
            elif u == 'kg':
                v, u = v * 1000.0, 'g'
            amounts.append((v, 'g', m.start(), m.end()))
        else:
            oz.append((v, u, m.start(), m.end()))
    if not amounts and oz:
        v, u = oz[0][0], oz[0][1]
        if 'fl' in u:
            amounts.append((round(v * 29.5735), 'ml', oz[0][2], oz[0][3]))
        else:
            amounts.append((round(v * 28.3495, 1), 'g', oz[0][2], oz[0][3]))
        notes.append('oz-converted')
    counts = []
    for m in COUNT.finditer(t):
        # "5 pcs" inside an amount match ("5p" of "5pcs") is fine; skip counts that are really amounts ("10g")
        word = m.group(2).lower()
        if word in ('capsule', 'stick', 'mask', 'pad', 'patch', 'sheet') and re.match(r'\s+[a-z]{3,}', t[m.end():]) and not re.search(r'[*x]\s*$', t[max(0, m.start() - 3):m.start()]):
            continue        # "365 Capsule Toner", "2 Step Mask ...": a number in the product name, not a count
        counts.append((int(num(m.group(1))), PIECE[word], m.start(), m.end()))
    spans = [(a[2], a[3]) for a in amounts] + [(c[2], c[3]) for c in counts]
    times = [int(m.group(1)) for m in TIMES.finditer(t) if not any(s <= m.start(1) < e for s, e in spans)]
    if not amounts and not counts:
        return None

    out = {'amount': None, 'unit': None, 'items': 1, 'pieces': None, 'piece_type': None, 'total': None, 'notes': notes}
    default_piece = PIECE_KINDS.get(kind)

    # kits: "150ml+50ml+30ml", "20g+20g", "(0.8g+8ml)*4"
    if len(amounts) > 1 and '+' in t:
        units = {a[1] for a in amounts}
        mult = times[0] if times else 1
        tail = re.search(r'\+\s*' + NUM + r'\s*(?:ml|g)\s*[*x]\s*(\d+)', t)       # "30g+12g*2": only the last part repeats
        vals = [a[0] for a in amounts]
        if tail and not t.strip().startswith('('):
            vals[-1] = vals[-1] * int(tail.group(2)); mult = 1
        out['parts'] = [{'amount': a[0], 'unit': a[1]} for a in amounts]
        notes.append('kit')
        if len(units) == 1:
            out['unit'] = units.pop(); out['total'] = round(sum(vals) * mult, 3)
            if len(set(vals)) == 1 and not tail:
                out['amount'] = vals[0]; out['items'] = len(vals) * mult
            else:
                out['items'] = mult
        else:
            out['items'] = mult; notes.append('ambiguous')
        return out

    if amounts:
        a = amounts[0]
        out['amount'], out['unit'] = a[0], a[1]
        if len({(x[0], x[1]) for x in amounts}) > 1:
            notes.append('ambiguous')
    mult = 1
    for c in counts:
        n, typ = c[0], c[1]
        before = t[max(0, c[2] - 3):c[2]]
        multiplied = bool(amounts) and bool(re.search(r'[*x]\s*$', before))
        if typ == 'ea':
            # "25g*10ea": ten items of 25 g. Bare "10ea" on a sheet mask: ten sheets. "70ea(160ml)": 70 pads in 160 ml.
            if multiplied or (amounts and not default_piece and not re.search(r'[(/,.]\s*$', before) and c[2] > amounts[0][2]):
                mult *= n
                if default_piece:
                    out['pieces'] = (out['pieces'] or 1) * n; out['piece_type'] = default_piece
            elif default_piece or (amounts and c[2] < amounts[0][2]) or (amounts and re.search(r'[(/,.]\s*$', before) and n > 6):
                out['pieces'] = n; out['piece_type'] = default_piece or 'piece'
            elif amounts:
                mult *= n          # "90g (2ea)" style: a small count after an amount is items
            else:
                mult *= n
        else:
            if multiplied:
                # "25ml x 10 sheets": per-piece amount
                mult *= n
                out['pieces'] = (out['pieces'] or 1) * n; out['piece_type'] = typ if typ != 'piece' or not default_piece else default_piece
            else:
                # "165ml. 75 pads", "120g (90p)", "1 pack (18 pcs)": the amount is the pack total
                if out['pieces'] is None or n > out['pieces']:
                    out['pieces'] = n; out['piece_type'] = typ if typ != 'piece' or not default_piece else default_piece
    for n in times:
        mult *= n
        if out['pieces'] and default_piece and not amounts:
            out['pieces'] *= n
    # "150ml*60ea" on pads or patches is one jar of 60, not 60 jars: a single piece never holds that much
    limit = {'pad': 10, 'patch': 10, 'pair': 10, 'sheet': 60, 'piece': 60, 'capsule': 5, 'stick': 30}
    if out['amount'] is not None and out['pieces'] and mult > 1 and mult == out['pieces'] and out['amount'] > limit.get(out['piece_type'], 1e9):
        mult = 1; notes.append('amount-is-pack-total')
    out['items'] = mult
    if out['amount'] is not None:
        out['total'] = round(out['amount'] * mult, 3)
    if out['amount'] is None and out['pieces'] is None and mult > 1:
        # a bare count on a product that is not single-use: "2ea" = two items
        pass
    if out['amount'] is None and out['pieces'] is None and mult == 1 and not counts:
        return None
    return out


def label(d):
    """Human-readable size, e.g. '25 g x 10 sheets (250 g)'."""
    if not d:
        return ''
    f = lambda v: ('%g' % v)
    plural = lambda n, w: w if n == 1 else {'patch': 'patches'}.get(w, w + 's')
    if d.get('parts') and d.get('amount') is None:
        s = ' + '.join('%s %s' % (f(p['amount']), p['unit']) for p in d['parts'])
        return s + (' x %d' % d['items'] if d['items'] > 1 else '')
    bits = []
    if d['amount'] is not None:
        bits.append('%s %s' % (f(d['amount']), d['unit']))
    per_piece = d['pieces'] and d['items'] > 1 and d['pieces'] == d['items']
    if per_piece:
        bits.append('x %d %s' % (d['pieces'], plural(d['pieces'], d['piece_type'])))
    else:
        if d['items'] > 1:
            bits.append('x %d' % d['items'])
        if d['pieces']:
            bits.append(('· ' if bits else '') + '%d %s' % (d['pieces'], plural(d['pieces'], d['piece_type'])))
    s = ' '.join(bits)
    if d['amount'] is None and not d['pieces'] and d['items'] > 1:
        s = '%d items' % d['items']
    if d['amount'] is not None and d['items'] > 1:
        s += ' (%s %s)' % (f(d['total']), d['unit'])
    return s


TESTS = [
    ('150ml', None, (150, 'ml', 1, None, 150)),
    ('25g*10ea', 'Sheet mask', (25, 'g', 10, 10, 250)),
    ('25g*10ea', 'Cream', (25, 'g', 10, None, 250)),
    ('10ea', 'Sheet mask', (None, None, 1, 10, None)),
    ('2ea', 'Cream', (None, None, 2, None, None)),
    ('165ml. 75 pads', 'Toner pad', (165, 'ml', 1, 75, 165)),
    ('120g (90p)', 'Toner pad', (120, 'g', 1, 90, 120)),
    ('70ea(160ml)', 'Toner pad', (160, 'ml', 1, 70, 160)),
    ('25ml x 10 sheets', 'Sheet mask', (25, 'ml', 10, 10, 250)),
    ('50ml*2', None, (50, 'ml', 2, None, 100)),
    ('1 pack (18 pcs)', 'Patches', (None, None, 1, 18, None)),
    ('600mg*60capsules', None, (0.6, 'g', 60, 60, 36)),
    ('150ml+50ml+30ml', None, (None, 'ml', 1, None, 230)),
    ('20g+20g', None, (20, 'g', 2, None, 40)),
    ('300mll', None, (300, 'ml', 1, None, 300)),
    ('60 pills', None, (None, None, 1, 60, None)),
    ('1.5gX10ea', 'Patches', (1.5, 'g', 10, 10, 15)),
    ('33ml REFILL', None, (33, 'ml', 1, None, 33)),
    ('50ml / 1.69 fl.oz', None, (50, 'ml', 1, None, 50)),
    ('1.7 fl oz', None, (50, 'ml', 1, None, 50)),
    ('150ml*60ea', 'Toner pad', (150, 'ml', 1, 60, 150)),
    ('Atobarrier 365 Capsule Toner 300ml', None, (300, 'ml', 1, None, 300)),
    ('2ml x 30pcs', None, (2, 'ml', 30, 30, 60)),
]

if __name__ == '__main__':
    bad = 0
    for text, kind, want in TESTS:
        d = parse(text, kind)
        got = (d['amount'], d['unit'], d['items'], d['pieces'], d['total']) if d else None
        if got != want:
            bad += 1
            print('FAIL', repr(text), kind, 'got', got, 'want', want)
        else:
            print('ok  ', repr(text).ljust(24), '->', label(d))
    print('failures:', bad)
