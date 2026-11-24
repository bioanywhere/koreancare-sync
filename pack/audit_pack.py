#!/usr/bin/env python3
"""Capacity audit: work out the pack data of every variant from what the catalogue already says.

    python3 pack/audit_pack.py            # reads data/catalog.jsonl, writes data/audit.jsonl and prints the totals

For each variant the sources are read in this order and the first one that gives a size wins:
  1. the variant's SIZE option            (source "option")
  2. its other option values / title      (source "variant")
  3. the product title                    (source "title")
  4. the product description, only an explicit statement such as "Volume: 50ml" or "Net wt. 30g" (source "description")
Status per variant:
  ok        one clear size; sources that mention a size agree
  conflict  the SIZE option and the product title state different sizes -> needs research
  partial   a count without an amount for a product that is measured in ml / g (e.g. "2ea" of a cream) -> needs research
  missing   no size anywhere -> needs research
  n/a       product types with no net content (K-pop albums, tools, nails, lenses without a count)
"""
import collections, html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from parse_pack import parse, label, PIECE_KINDS  # noqa: E402

NO_CONTENT = {'K-pop album', 'Beauty tools', 'Nails', 'Colour lenses'}
DESC = re.compile(r'(?:volume|capacity|net\s*(?:wt|weight|content|vol)\.?|size|contents?|용량)\s*[:：]?\s*((?:\d[\d.,]*\s*(?:ml|g|mg|oz|fl\.?\s?oz|ea|pcs|sheets?|pads?|patches)\b[\s*x×/,()+.]*)+)', re.I)


def plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or '')))


def same(a, b):
    """Two parsed sizes describe the same pack (or one is only less detailed than the other)."""
    if not a or not b:
        return True
    if a['amount'] is not None and b['amount'] is not None:
        if a['unit'] != b['unit']:
            return False
        return a['amount'] == b['amount'] or a['total'] == b['total'] or a['amount'] == b['total'] or a['total'] == b['amount']
    return True


def merge(a, b):
    """Fill what the winning source `a` lacks from another agreeing source `b` (e.g. option "10ea" + title "25g")."""
    if not b:
        return a
    a = dict(a)
    if a['amount'] is None and b['amount'] is not None:
        a['amount'], a['unit'] = b['amount'], b['unit']
        if a['pieces'] and b['items'] == 1 and not b['pieces'] and a['piece_type'] in ('sheet', 'patch', 'pair'):
            a['items'] = a['pieces']                      # "10ea" + "25g" on a sheet mask: 25 g per sheet
        elif b['items'] > 1 and a['items'] == 1 and (not a['pieces'] or a['pieces'] == b['items']):
            a['items'] = b['items']
        a['total'] = round(a['amount'] * a['items'], 3)
    if a['pieces'] is None and b['pieces'] is not None and (a['items'] == b['items'] or b['items'] == 1):
        a['pieces'], a['piece_type'] = b['pieces'], b['piece_type']
    return a


def audit(p):
    kind = (p.get('kind') or {}).get('value')
    title = p['title'].split(']', 1)[-1]
    pk = kind                                               # what a bare "24ea" counts: taken from the title when it says so
    if kind not in PIECE_KINDS:
        low = title.lower()
        pk = '_patch' if re.search(r'\bpatch', low) else '_pad' if re.search(r'\bpads?\b', low) else \
            '_sheet' if re.search(r'\bsheet|tissue|mask pack|\bwipes?\b', low) else kind
    t = parse(title, pk)
    dm = DESC.search(plain(p.get('descriptionHtml')))
    d = parse(dm.group(1), pk) if dm else None
    rows = []
    for v in p['variants']:
        opts = {o['name'].upper(): o['value'] for o in v['selectedOptions']}
        o = parse(opts.get('SIZE'), pk) if opts.get('SIZE') else None
        others = ' '.join(val for k, val in opts.items() if k != 'SIZE' and val != 'Default Title')
        vt = parse(others, pk) if others else None
        if vt and not re.search(r'\d\s*(ml|g|ea|pcs|pc|p|sheets?|pads?|patch|pairs?)\b', others, re.I):
            vt = None                                       # shade names like "21N" are not sizes
        src, got = next(((s, x) for s, x in (('option', o), ('variant', vt), ('title', t), ('description', d)) if x), (None, None))
        status, notes = 'ok', []
        if got is None:
            status = 'n/a' if kind in NO_CONTENT else 'missing'
        else:
            if src == 'option' and t and not same(o, t):
                status = 'conflict'; notes.append('option "%s" vs title "%s"' % (opts.get('SIZE'), label(t)))
            else:
                for other in (vt, t) if src == 'option' else (t,) if src == 'variant' else ():
                    if same(got, other):
                        got = merge(got, other)
            notes += got.get('notes', [])
            if kind in NO_CONTENT and got['amount'] is not None and got['unit'] == 'g':
                # the weight of a tool or an album is not net content: keep only the count
                got = dict(got, amount=None, unit=None, total=None)
                if not got['pieces'] and got['items'] == 1:
                    status = 'n/a'
            if 'ambiguous' in notes and status == 'ok' and not (got.get('parts') and len(got['parts']) == 2 and got['items'] == 1):
                status = 'conflict'
            if status == 'ok' and got['amount'] is None:
                if kind in NO_CONTENT or got['pieces'] or got.get('parts'):
                    pass                                    # a count is the whole story (10 sheets, 2 lenses)
                else:
                    status = 'partial'
            if src == 'description' and status == 'ok':
                notes.append('from description')
        if status == 'n/a' and got is not None:
            got, src = None, None
        rows.append({'product_id': p['id'], 'variant_id': v['id'], 'handle': p['handle'], 'title': p['title'], 'variant': v['title'],
                     'kind': kind, 'vendor': p['vendor'], 'sku': v['sku'], 'barcode': v['barcode'], 'status': status, 'source': src,
                     'raw': (opts.get('SIZE') if src == 'option' else others if src == 'variant' else title.strip() if src == 'title' else dm.group(1).strip() if src == 'description' else None),
                     'pack': got, 'label': label(got), 'notes': notes})
    return rows


def main():
    out = []
    for line in open(os.path.join(HERE, 'data', 'catalog.jsonl'), encoding='utf-8'):
        out += audit(json.loads(line))
    with open(os.path.join(HERE, 'data', 'audit.jsonl'), 'w', encoding='utf-8') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    c = collections.Counter(r['status'] for r in out)
    print('variants: %d | %s' % (len(out), dict(c.most_common())))
    print('source of the ok ones:', dict(collections.Counter(r['source'] for r in out if r['status'] == 'ok').most_common()))
    need = [r for r in out if r['status'] in ('conflict', 'partial', 'missing')]
    print('need research: %d variants in %d products' % (len(need), len({r['product_id'] for r in need})))
    print('  by type:', dict(collections.Counter(r['kind'] for r in need).most_common(12)))

if __name__ == '__main__':
    main()
