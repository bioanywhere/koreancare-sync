#!/usr/bin/env python3
"""Build the final pack record of every variant and write it to the pack.* metafields.

    python3 pack/apply_pack.py            # dry run: totals, and what would change in Shopify
    python3 pack/apply_pack.py --write    # write the changes (metafieldsSet / metafieldsDelete)

Inputs: data/catalog.jsonl (export_catalog.py, also holds the pack.* values now in Shopify), data/audit.jsonl
(audit_pack.py), research/result_*.json (web research for what the listing does not state), overrides.json.
A researched size is used only if it has a source URL; it never replaces a clear size from the listing, only fills
missing / partial ones and settles conflicts. Only metafields in the `pack` namespace are written. The run compares
with what Shopify already holds, so it can be repeated (new products, changed listings): unchanged values are skipped,
values that no longer apply are deleted. Writes data/final.jsonl (one row per variant) and data/report.json.
"""
import argparse, collections, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'ingredient-audit', 'normalized', 'load'))
from parse_pack import label  # noqa: E402

VKEYS = ['amount', 'unit', 'items', 'total', 'pieces', 'piece_type', 'packaging', 'label', 'source', 'source_text', 'source_url', 'confidence']
PKEYS = ['label', 'unit', 'total', 'pieces', 'piece_type', 'uniform', 'status']
TYPES = {'amount': 'number_decimal', 'total': 'number_decimal', 'items': 'number_integer', 'pieces': 'number_integer',
         'source_url': 'url', 'uniform': 'boolean'}
PIECE_TYPES = {'sheet', 'pad', 'patch', 'pair', 'capsule', 'ampoule', 'stick', 'piece'}


def fmt(k, v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if TYPES.get(k) == 'number_integer':
        return str(int(v))
    if TYPES.get(k) == 'number_decimal':
        return ('%.4f' % float(v)).rstrip('0').rstrip('.')
    return str(v)[:250]


def from_research(r, variant_title):
    """Pack dict from one research result (for the given variant), or None."""
    if not r or not r.get('found') or not str(r.get('source_url') or '').startswith('http'):
        return None
    d = dict(r)
    for name, val in (r.get('variants') or {}).items():
        if name.strip().lower() == variant_title.strip().lower() and isinstance(val, dict):
            d.update(val)
    amount, unit = d.get('amount'), d.get('unit')
    if amount is not None and (unit not in ('ml', 'g') or not isinstance(amount, (int, float)) or amount <= 0):
        return None
    items = int(d.get('items') or 1)
    pieces = int(d['pieces']) if d.get('pieces') else None
    ptype = d.get('piece_type') if d.get('piece_type') in PIECE_TYPES else ('piece' if pieces else None)
    if amount is None and not pieces:
        # a kit of different parts: no single amount; keep the source's own wording as the label
        text = (d.get('size_text') or d.get('note') or '').strip()
        return {'amount': None, 'unit': None, 'items': 1, 'pieces': None, 'piece_type': None, 'total': None, 'notes': ['kit'], 'kit_label': text[:250]} if text else None
    return {'amount': amount, 'unit': unit if amount is not None else None, 'items': items, 'pieces': pieces, 'piece_type': ptype,
            'total': round(amount * items, 3) if amount is not None else None, 'notes': []}


def packaging(p, notes, research_note=''):
    text = ' '.join(notes) + ' ' + (research_note or '').lower()
    if p.get('parts') or 'kit' in notes or 'kit' in p.get('notes', []):
        return 'kit'
    if 'refill' in text and p['items'] > 1:
        return 'refill-included'
    if p['items'] > 1 and not (p['pieces'] and p['pieces'] == p['items']):
        return 'multipack'
    if p['pieces'] and p['pieces'] == p['items'] and p['items'] > 1:
        return 'multipack'
    return 'single'


def build():
    audit = [json.loads(l) for l in open(os.path.join(HERE, 'data', 'audit.jsonl'), encoding='utf-8')]
    research = {r['handle']: r for f in sorted(glob.glob(os.path.join(HERE, 'research', 'result_*.json'))) for r in json.load(open(f, encoding='utf-8'))}
    over = json.load(open(os.path.join(HERE, 'overrides.json')))
    rows = []
    for a in audit:
        p, status, src, text, url, conf = a['pack'], a['status'], a['source'], a['raw'], None, 'high'
        r = research.get(a['handle'])
        if status in ('missing', 'partial', 'conflict'):
            rp = from_research(r, a['variant'])
            if rp:
                if status == 'partial' and p and rp['items'] == 1 and p['items'] > 1 and rp['amount'] is not None:
                    rp['items'] = p['items']; rp['total'] = round(rp['amount'] * rp['items'], 3)     # listing "2ea" + researched "15 g"
                if status == 'partial' and p and p.get('pieces') and not rp['pieces']:
                    rp['pieces'], rp['piece_type'] = p['pieces'], p['piece_type']
                # high only when the brand itself (or the store's supplier) states the size; retailer and database
                # listings are medium, whatever the researcher rated them
                rc = 'high' if r.get('source_type') in ('brand', 'supplier') and r.get('confidence') == 'high' else 'medium'
                p, src, text, url, conf, status = rp, 'research', r.get('size_text'), r['source_url'], rc, 'ok'
            elif status == 'partial' and p and (p['items'] > 1 or p['pieces']):
                status, conf = 'count-only', 'medium'       # keep what the listing does say (the count)
            else:
                p = None
        elif status == 'ok':
            if src == 'description' or set(a['notes']) & {'typo-unit', 'oz-converted', 'amount-is-pack-total', 'from description'}:
                conf = 'medium'
        if a['handle'] in over and p and over[a['handle']].get('drop_amount'):
            p = dict(p, amount=None, unit=None, total=None); conf = 'medium'
        row = {'product_id': a['product_id'], 'variant_id': a['variant_id'], 'handle': a['handle'], 'title': a['title'], 'variant': a['variant'],
               'kind': a['kind'], 'audit_status': a['status'], 'status': status if p else ('n/a' if a['status'] == 'n/a' else 'unknown'), 'mf': {}}
        if p:
            mf = {'amount': p['amount'], 'unit': p['unit'], 'items': p['items'], 'total': p['total'], 'pieces': p['pieces'],
                  'piece_type': p['piece_type'] if p['pieces'] else None,
                  'packaging': packaging(p, a['notes'] if src != 'research' else [], (r or {}).get('note') if src == 'research' else ''),
                  'label': p.get('kit_label') or label(p), 'source': src, 'source_text': (text or '').strip() or None, 'source_url': url, 'confidence': conf}
            if p.get('parts') and p['total'] is None:
                mf['unit'] = None
            row['mf'] = {k: v for k, v in mf.items() if v is not None and v != ''}
        rows.append(row)
    return rows


def product_level(rows):
    by = collections.OrderedDict()
    for r in rows:
        by.setdefault(r['product_id'], []).append(r)
    out = {}
    for pid, rs in by.items():
        have = [r for r in rs if r['mf']]
        if not have:
            st = 'not-applicable' if all(r['status'] == 'n/a' for r in rs) else 'unknown'
            out[pid] = {'status': st}; continue
        sig = {json.dumps({k: r['mf'].get(k) for k in ('amount', 'unit', 'items', 'total', 'pieces', 'piece_type')}, sort_keys=True) for r in have}
        st = 'complete' if len(have) == len(rs) else 'partial'
        m = {'status': st, 'uniform': len(sig) == 1 and st == 'complete'}
        if len(sig) == 1:
            f = have[0]['mf']
            m.update({k: f[k] for k in ('label', 'unit', 'total', 'pieces', 'piece_type') if k in f})
        else:
            labels = []
            for r in have:
                if r['mf']['label'] not in labels:
                    labels.append(r['mf']['label'])
            m['label'] = ' / '.join(labels)[:250] if len(labels) <= 4 else '%d sizes: %s ... %s' % (len(labels), labels[0], labels[-1])
        out[pid] = m
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    rows = build()
    prod = product_level(rows)
    with open(os.path.join(HERE, 'data', 'final.jsonl'), 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    c = collections.Counter(r['status'] for r in rows)
    rep = {'variants': len(rows), 'products': len(prod), 'variant_status': dict(c),
           'variant_source': dict(collections.Counter(r['mf'].get('source') for r in rows if r['mf'])),
           'variant_confidence': dict(collections.Counter(r['mf'].get('confidence') for r in rows if r['mf'])),
           'packaging': dict(collections.Counter(r['mf'].get('packaging') for r in rows if r['mf'])),
           'product_status': dict(collections.Counter(m['status'] for m in prod.values()))}
    json.dump(rep, open(os.path.join(HERE, 'data', 'report.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))

    # compare with Shopify (the pack.* values read by export_catalog.py)
    have = {}
    for line in open(os.path.join(HERE, 'data', 'catalog.jsonl'), encoding='utf-8'):
        p = json.loads(line)
        have[p['id']] = {n['key']: n['value'] for n in p['pack']['nodes']}
        for v in p['variants']:
            have[v['id']] = {n['key']: n['value'] for n in v['pack']['nodes']}
    sets, dels = [], []
    for owner, mf, keys in [(r['variant_id'], r['mf'], VKEYS) for r in rows] + [(pid, m, PKEYS) for pid, m in prod.items()]:
        cur = have.get(owner, {})
        for k in keys:
            if k in mf:
                val = fmt(k, mf[k])
                same = cur.get(k) == val
                if not same and k in cur and TYPES.get(k) == 'number_decimal':
                    same = float(cur[k]) == float(val)          # Shopify returns 75 as "75.0"
                if not same:
                    sets.append({'ownerId': owner, 'namespace': 'pack', 'key': k, 'type': TYPES.get(k, 'single_line_text_field'), 'value': val})
            elif k in cur:
                dels.append({'ownerId': owner, 'namespace': 'pack', 'key': k})
    print('metafields to set: %d, to delete: %d' % (len(sets), len(dels)))
    if not a.write:
        print('dry run: nothing written (add --write)'); return
    from shopify_api import gql
    errs = 0
    for i in range(0, len(sets), 25):
        d = gql('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }', {'m': sets[i:i + 25]})
        if d['metafieldsSet']['userErrors']:
            errs += 1; print('ERROR', d['metafieldsSet']['userErrors'][:2], sets[i]['ownerId'])
        if i % 5000 == 0:
            print('  set %d / %d' % (i, len(sets)), flush=True)
    for i in range(0, len(dels), 25):
        d = gql('mutation($m: [MetafieldIdentifierInput!]!) { metafieldsDelete(metafields: $m) { userErrors { field message } } }', {'m': dels[i:i + 25]})
        if d['metafieldsDelete']['userErrors']:
            errs += 1; print('ERROR', d['metafieldsDelete']['userErrors'][:2])
    print('written. batches with errors: %d' % errs)

if __name__ == '__main__':
    main()
