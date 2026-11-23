#!/usr/bin/env python3
"""Write researched ingredient lists for products the supplier sent without one (backfill/result_*.json).

    python3 apply_backfill.py            # check every researched list, print what would be written
    python3 apply_backfill.py --write    # write custom.ingredients for the accepted ones, then run the sync on them

A list is accepted only if: it was found for the exact product with a source URL, the step-3 parser
(normalized/normalize.py) recognises at least 5 ingredients, and at least 70% of its items. The list is stored
verbatim in custom.ingredients ("Full Ingredients" + the list, the supplier's own format) — the field the sync reads
first — so sync/sync.py links it like any supplier list. backfill/applied.jsonl records product, source URL and the
list written (provenance for every researched list).
"""
import argparse, glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(AUDIT, 'normalized'))
sys.path.insert(0, os.path.join(AUDIT, 'normalized', 'load'))
import normalize as N  # noqa: E402

MIN_OK, MIN_RATIO = 5, 0.7


def check(r):
    if not r.get('found') or not (r.get('inci') or '').strip():
        return 'not found'
    if not (r.get('source_url') or '').startswith('http'):
        return 'no source URL'
    items, flags = N.parse_product(r['inci'], [])
    ok = sum(1 for it in items if it[0] in ('ing', 'dup'))
    total = sum(1 for it in items if it[0] in ('ing', 'dup', 'unm'))
    if ok < MIN_OK:
        return 'too few recognised ingredients (%d)' % ok
    if total and ok / total < MIN_RATIO:
        return 'too many unrecognised items (%d of %d recognised)' % (ok, total)
    return 'ok'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--write', action='store_true'); a = ap.parse_args()
    N.REF.load()
    targets = {t['handle']: t for f in glob.glob(os.path.join(HERE, 'backfill', 'targets_*.json')) for t in json.load(open(f))}
    results = [r for f in sorted(glob.glob(os.path.join(HERE, 'backfill', 'result_*.json'))) for r in json.load(open(f))]
    hold = json.load(open(os.path.join(HERE, 'backfill', 'hold.json')))   # doubtful matches, reason per product
    acc, rej = [], {}
    for r in results:
        v = check(r)
        if v == 'ok' and r['handle'] in hold:
            v = 'held back (doubtful match)'
        if r['handle'] not in targets:
            v = 'unknown handle'
        if v == 'ok':
            acc.append(r)
        else:
            rej.setdefault(v.split(' (')[0], []).append(r['handle'])
    print('researched: %d | accepted: %d' % (len(results), len(acc)))
    for k, v in sorted(rej.items(), key=lambda x: -len(x[1])):
        print('  rejected, %s: %d' % (k, len(v)))
    by_src = {}
    for r in acc:
        by_src[r.get('source_type') or '?'] = by_src.get(r.get('source_type') or '?', 0) + 1
    print('  accepted by source:', by_src)
    if not a.write:
        print('dry run: nothing written (add --write)'); return
    from shopify_api import gql
    ids, errs = [], 0
    with open(os.path.join(HERE, 'backfill', 'applied.jsonl'), 'a', encoding='utf-8') as log:
        for k in range(0, len(acc), 20):
            part = acc[k:k + 20]
            m = [{'ownerId': targets[r['handle']]['id'], 'namespace': 'custom', 'key': 'ingredients', 'type': 'multi_line_text_field',
                  'value': 'Full Ingredients\n\n' + r['inci'].strip()} for r in part]
            d = gql('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }', {'m': m})
            if d['metafieldsSet']['userErrors']:
                errs += 1; print('ERROR', d['metafieldsSet']['userErrors'][:3]); continue
            for r in part:
                ids.append(targets[r['handle']]['id'].rsplit('/', 1)[1])
                log.write(json.dumps({'handle': r['handle'], 'source_url': r['source_url'], 'source_type': r.get('source_type'),
                                      'note': r.get('note'), 'inci': r['inci']}, ensure_ascii=False) + '\n')
    print('custom.ingredients written: %d, batches with errors: %d' % (len(ids), errs))
    if ids:
        subprocess.run([sys.executable, os.path.join(AUDIT, 'sync', 'sync.py'), 'run', '--only', ','.join(ids)], check=False)


if __name__ == '__main__':
    main()
