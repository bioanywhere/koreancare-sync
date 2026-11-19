#!/usr/bin/env python3
"""Step 10: turn the decisions in review_data.py into review.jsonl and the final ingredient_drafts.jsonl.

Usage:  python3 build_review.py          # rewrites review.jsonl and ../enrichment/ingredient_drafts.jsonl
No network. Safe to re-run: the "before" text of the first 200 is taken from review.jsonl once that exists,
so running twice gives the same files. Load into Shopify with ../enrichment/load_enrichment.py load.
"""
import csv, json, os, re
import review_data as R
HERE = os.path.dirname(os.path.abspath(__file__))
DRAFTS = os.path.join(HERE, '..', 'enrichment', 'ingredient_drafts.jsonl')
MASTER = os.path.join(HERE, '..', 'normalized', 'load', 'ingredients_master_final.tsv')
OUT = os.path.join(HERE, 'review.jsonl')
STATUS = 'ai_source_checked'
FWORD = {'skin conditioning': 'skin conditioning', 'hair conditioning': 'hair conditioning', 'skin protecting': 'skin protecting',
         'perfuming': 'fragrance', 'masking': 'masking', 'oral care': None, 'bleaching': None, 'hair dyeing': None,
         'flavouring': None, 'antistatic': 'antistatic', 'not reported': None, 'denaturant': None,
         'anti-seborrheic': None, 'anti-sebum': None, 'antimicrobial': None, 'hair waving or straightening': None,
         'deodorant': None, 'antiplaque': None, 'antidandruff': None}
# when CosIng lists more than three functions, the three shown are picked in this order
PRIORITY = ['humectant', 'moisturising', 'emollient', 'occlusive', 'soothing', 'antioxidant', 'skin conditioning', 'skin protecting',
            'smoothing', 'keratolytic', 'astringent', 'tonic', 'cleansing', 'buffering', 'chelating']


def fphrase(functions):
    """'ANTIOXIDANT, SKIN CONDITIONING - EMOLLIENT' -> 'The EU inventory lists its functions as antioxidant and emollient'."""
    seen, dropped = [], False
    for f in [x.strip().lower() for x in functions.split(',') if x.strip()]:
        f = f.split(' - ')[-1] if ' - ' in f else f
        f = FWORD.get(f, f)
        if f is None: dropped = True; continue
        if f == 'miscellaneous': f = 'skin conditioning'
        if f not in seen: seen.append(f)
    if not seen: return None
    more = dropped or len(seen) > 3
    seen = sorted(seen, key=lambda x: (PRIORITY.index(x) if x in PRIORITY else 99, x))[:3]
    if len(seen) == 1: s = 'The EU inventory lists its function as ' + seen[0]
    else: s = 'The EU inventory lists its functions as ' + ', '.join(seen[:-1]) + ' and ' + seen[-1]
    return s + (', among others' if more else '')


def refs(keys):
    return [{'url': R.REFS[k][0], 'title': R.REFS[k][1], 'how_read': R.REFS[k][2]} for k in keys]


def main():
    master = {r['handle']: r for r in csv.DictReader(open(MASTER, encoding='utf-8'), delimiter='\t')}
    drafts = [json.loads(l) for l in open(DRAFTS, encoding='utf-8') if l.strip()]
    first200 = [d for d in drafts if d['rank'] <= 200]
    assert len(first200) == 200
    prev = {}
    if os.path.exists(OUT):
        prev = {r['handle']: r for r in map(json.loads, open(OUT, encoding='utf-8'))}
    rows, final = [], []
    for d in first200:
        h = d['handle']
        before = prev[h]['before'] if h in prev else {k: d[k] for k in ('description', 'concerns', 'skin_types', 'editorial_status')}
        after = dict(before); keys, note = [], ''
        if d['category'] == 'formulation_helper':
            part = 'A_helper'
            if h in R.HELPER_FIXES:
                after['description'], keys, note = R.HELPER_FIXES[h]
            else:
                note = 'Role checked against the CosIng function and general chemistry; no change.'
        else:
            part = 'A_skin_care'
            desc, con, types, keys, note = R.A[h]
            if desc is not None: after['description'] = desc
            if con is not None: after['concerns'] = con
            if types is not None: after['skin_types'] = types
        after['editorial_status'] = STATUS
        text_changed = after['description'] != before['description']
        links_changed = after['concerns'] != before['concerns'] or after['skin_types'] != before['skin_types']
        verdict = 'links_changed' if links_changed else ('softened' if text_changed else 'confirmed')
        rows.append({'handle': h, 'part': part, 'before': before, 'after': after, 'verdict': verdict,
                     'text_changed': text_changed, 'references': refs(keys), 'notes': note})
        nd = dict(d); nd.update(after); nd['references'] = [R.REFS[k][0] for k in keys]; final.append(nd)
    assert not (set(R.A) - {d['handle'] for d in first200}), set(R.A) - {d['handle'] for d in first200}
    # part B
    newb = {}
    for h, (desc, con, types, keys, note) in R.B.items():
        newb[h] = (desc, con, types, list(keys), note)
    for h, (part_, common, latin, taxid) in R.PLANTS.items():
        what = 'An extract' if 'extract' in h else ('The scented water collected when the flowers are distilled,' if h.endswith('-water') else 'An ingredient')
        if h.endswith('-water'):
            desc = 'The scented water collected when %s flowers are distilled. {F}.' % common
        elif part_:
            desc = 'An extract from the %s of %s%s. {F}.' % (part_, common, ' (%s)' % latin if latin else '')
        else:
            desc = 'An extract of %s (%s). {F}.' % (common, latin)
        R.REFS['tax_%d' % taxid] = (R.TAX % taxid, 'NCBI Taxonomy record for the plant', R.ID)
        newb[h] = (desc, [], [], ['tax_%d' % taxid], 'Identity only: plant name checked in NCBI Taxonomy; no use statement, no links.')
    missing = [h for h in newb if h not in master]
    assert not missing, missing
    done = {d['handle'] for d in first200}
    assert not (set(newb) & done), set(newb) & done
    order = sorted(newb, key=lambda h: (-int(master[h]['product_count']), h))
    skipped = []
    for n, h in enumerate(order, 201):
        desc, con, types, keys, note = newb[h]
        m = master[h]
        if '{F}' in desc:
            f = fphrase(m['functions'])
            if not f:
                desc = desc.replace(' {F};', ';').replace(' {F}.', '').replace('{F}; ', '').strip()
                if desc.endswith(';'): desc = desc[:-1] + '.'
                if not desc.endswith('.'): desc += '.'
                note = (note + ' ' if note else '') + 'CosIng gives no function for this entry.'
            else:
                desc = desc.replace('{F}', f)
        after = {'description': desc, 'concerns': con, 'skin_types': types, 'editorial_status': STATUS}
        rows.append({'handle': h, 'part': 'B_added', 'before': {'description': '', 'concerns': [], 'skin_types': [], 'editorial_status': ''},
                     'after': after, 'verdict': 'added', 'text_changed': True, 'references': refs(keys), 'notes': note})
        final.append({'rank': n, 'handle': h, 'name': m['display_name'], 'product_count': int(m['product_count']),
                      'cosing_functions': m['functions'], 'category': 'skin_care_ingredient', **after,
                      'references': [R.REFS[k][0] for k in keys]})
    with open(OUT, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    with open(DRAFTS, 'w', encoding='utf-8') as f:
        for d in final: f.write(json.dumps(d, ensure_ascii=False) + '\n')
    from collections import Counter
    print('review rows:', len(rows), dict(Counter((r['part'], r['verdict']) for r in rows)))
    print('drafts lines:', len(final))


if __name__ == '__main__':
    main()
