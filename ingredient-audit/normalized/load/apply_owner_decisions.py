#!/usr/bin/env python3
"""Step 4a: apply the store owner's decisions to the step-3 output, offline.

Reads  ../ingredients_master.tsv, ../product_ingredients.jsonl and the reference CSV.
Writes ingredients_master_final.tsv, product_ingredients_final.jsonl, colourant_merges.tsv,
       decisions_stats.json  (all in this folder). The step-3 files are not modified.

Decisions:
 1. Merge a colour-index record into the chemical-name record only when the reference file itself
    shows they are the same substance. The test is mechanical (see reference_supports):
    the two reference rows name each other in their description AND carry the identical CAS number.
 2. AHA / BHA / PHA / LHA stay unmatched (checked, nothing to change).
 3. Plain colour names ("red 202", "yellow 4") become candidates in the master file.
 4. Candidates get no Shopify record: on a product, candidate and unmatched names both go to
    `ingredients_unmatched`; `ingredient_list` holds verified ingredients only.

Run: python3 -I apply_owner_decisions.py     (same input, same output)
"""
import collections, csv, json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
NORM = os.path.dirname(HERE)
REF_CSV = os.path.join(NORM, 'reference', 'COSING_Ingredients-Fragrance_Inventory_v2.csv')

# (record that disappears, record that stays)
REFERENCE_MERGES = [('ci-77891', 'titanium-dioxide'), ('ci-77947', 'zinc-oxide'), ('ci-77480', 'gold')]
# candidate whose supplier spelling itself prints a reference name: "CI 77491/Iron Oxide Red"
SUPPLIER_CODE_MERGES = [('ci-77491-iron-oxide-red', 'ci-77491')]
# looked at and deliberately NOT merged (written to colourant_merges.tsv with the reason)
NOT_MERGED = [
    ('red-iron-oxide / iron-oxide-red', 'ci-77491',
     'Reference row CI 77491 is described only as "Diiron trioxide; Ferric oxide". It does not contain the word red, '
     'and the reference has no entry named "Red Iron Oxide" or "Iron Oxides". Not supported by the file: stays a candidate.'),
    ('yellow-iron-oxide / iron-oxide-yellow', 'ci-77492',
     'Reference row CI 77492 is described only as "Iron oxide"; no colour word. Stays a candidate.'),
    ('black-iron-oxide / iron-oxide-black', 'ci-77499',
     'Reference row CI 77499 is described only as "Triiron tetraoxide"; no colour word. Stays a candidate.'),
    ('iron-oxide / iron-oxides', '(ambiguous)',
     'The reference describes both CI 77492 ("Iron oxide") and CI 77489 ("Iron oxide; Ferrous oxide") with these words, '
     'and CI 77491/77499 are iron oxides too. No single target: stays a candidate.'),
    ('ci-77007', 'ultramarines',
     'The ULTRAMARINES row says "the INCI Name CI 77007 must be used" in the EU, but the two rows list different CAS '
     'numbers and CI 77007 is described as "Lazurite". Close, but fails the identical-CAS test: left as two records for the owner to decide.'),
    ('acid-yellow-23', 'ci-19140',
     'Same CAS number and the ACID YELLOW 23 row names CI 19140, so the reference would support it. Not merged because '
     'the owner decision named colour-index code versus chemical name, and this is a dye name versus a colour code '
     '(2 products). Left as two records for the owner to decide.'),
    ('pigment-red-57-1', 'ci-15850',
     'Different CAS numbers (calcium salt versus disodium salt). Not the same substance in the reference: not merged.'),
]
COLOUR_PAT = re.compile(r'(?i)^(red|yellow|blue|orange|green|violet|black|white)\s*(no\.?)?\s*\d+')
AMBIGUOUS = {'AHA', 'BHA', 'PHA', 'LHA'}


def key(s):
    return re.sub(r'[^A-Z0-9]', '', unicodedata.normalize('NFKC', s).upper())


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def squash(s):
    return re.sub(r'\s+', ' ', s).strip()


def cas_set(s):
    return set(re.findall(r'\d{2,7}-\d{2}-\d', s))


def load_reference():
    ref = {}
    with open(REF_CSV, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            no = r['COSING Ref No'].strip()
            if no and squash(r['INCI name']):
                ref[no] = r
    return ref


def reference_supports(ci_row, chem_row):
    """Both rows must name each other and have the identical CAS number set. Returns the evidence text."""
    ci_name, chem_name = squash(ci_row['INCI name']), squash(chem_row['INCI name'])
    d_ci, d_chem = squash(ci_row['Chem/IUPAC Name / Description']), squash(chem_row['Chem/IUPAC Name / Description'])
    if not re.match(r'^CI \d{5}$', ci_name):
        sys.exit('not a colour-index name: %r' % ci_name)
    a = key(ci_name) in key(d_chem)
    b = key(chem_name) in key(d_ci)
    c = cas_set(ci_row['CAS No']) == cas_set(chem_row['CAS No']) and cas_set(ci_row['CAS No'])
    if not (a and b and c):
        sys.exit('reference does not support merging %s into %s (%s %s %s)' % (ci_name, chem_name, a, b, bool(c)))
    return ('CosIng row %s (ref no %s) is described as "%s"; CosIng row %s (ref no %s) is described as "%s"; '
            'both rows carry CAS number %s.' % (chem_name, chem_row['COSING Ref No'].strip(), d_chem[:90], ci_name,
                                              ci_row['COSING Ref No'].strip(), d_ci[:90],
                                              ', '.join(sorted(cas_set(ci_row['CAS No'])))))


def parse_spellings(s):
    out = collections.Counter()
    for part in s.split(' | '):
        m = re.match(r'^(.*) \((\d+)\)$', part)
        if m:
            out[m.group(1)] += int(m.group(2))
    return out


def main():
    ref = load_reference()
    with open(os.path.join(NORM, 'ingredients_master.tsv'), encoding='utf-8', newline='') as f:
        master = collections.OrderedDict((r['handle'], r) for r in csv.DictReader(f, delimiter='\t'))
    products = [json.loads(l) for l in open(os.path.join(NORM, 'product_ingredients.jsonl'), encoding='utf-8')]
    for r in master.values():
        r['spell'] = parse_spellings(r['supplier_spellings'])
        r['merged_from'] = ''

    # decision 2: the shorthand acids must not be in the master file
    for r in master.values():
        if key(r['display_name']) in AMBIGUOUS or key(r['inci_name']) in AMBIGUOUS:
            sys.exit('shorthand acid found in master: %s' % r['handle'])

    # decision 1: merges
    merge_rows, remap = [], {}
    def refno(h):
        m = re.match(r'CosIng ref no (\S+)', master[h]['source'])
        return m.group(1)
    for src, dst in REFERENCE_MERGES:
        if src not in master or dst not in master:
            sys.exit('merge handle missing: %s %s' % (src, dst))
        ci_row, chem_row = ref[refno(src)], ref[refno(dst)]
        why = reference_supports(ci_row, chem_row)
        # the surviving row must not lose a function or a restriction entry of the merged one
        f_ci = {x.strip() for x in ci_row['Function'].split(',') if x.strip()}
        f_ch = {x.strip() for x in chem_row['Function'].split(',') if x.strip()}
        r_ci = {squash(x) for x in ci_row['Restriction'].split('\n') if x.strip()}
        r_ch = {squash(x) for x in chem_row['Restriction'].split('\n') if x.strip()}
        if not (f_ci <= f_ch and r_ci <= r_ch):
            sys.exit('surviving row %s would lose facts of %s' % (dst, src))
        merge_rows.append(['merged', src, dst, 'reference', why, master[src]['product_count'], master[src]['supplier_spellings']])
        remap[src] = dst
    for src, dst in SUPPLIER_CODE_MERGES:
        if src not in master or master[src]['classification'] != 'candidate' or dst not in master:
            sys.exit('merge handle missing: %s %s' % (src, dst))
        if not all(key(master[dst]['inci_name']) in key(s) for s in master[src]['spell']):
            sys.exit('supplier spelling does not print the reference name: %s' % src)
        merge_rows.append(['merged', src, dst, 'supplier text prints the code',
                           'Not a reference equivalence: every supplier spelling of this candidate prints the reference '
                           'name %s itself next to a colour label, the same situation as "Iron Oxides (CI 77491)", '
                           'which step 3 already links to the code.' % master[dst]['inci_name'],
                           master[src]['product_count'], master[src]['supplier_spellings']])
        remap[src] = dst
    for a, b, why in NOT_MERGED:
        cnt = ' / '.join(master[h.strip()]['product_count'] if h.strip() in master else '?' for h in a.split('/'))
        merge_rows.append(['NOT merged', a, b, 'checked against the reference', why, cnt, ''])
    for src, dst in remap.items():
        master[dst]['spell'].update(master[src]['spell'])
        master[dst]['merged_from'] = '; '.join(x for x in (master[dst]['merged_from'],
                                               '%s (%s)' % (src, master[src]['source'])) if x)
        del master[src]

    # decision 3: plain colour names become candidates
    colour_spell = collections.defaultdict(collections.Counter)
    for p in products:
        for u in p['unmatched']:
            if COLOUR_PAT.match(u):
                colour_spell[key(u)][u] += 1
    colour_handle = {}
    for k in sorted(colour_spell):
        disp = sorted(colour_spell[k].items(), key=lambda x: (-x[1], x[0]))[0][0]
        h = slug(disp)
        while h in master or h in colour_handle.values():
            h += '-unverified'
        colour_handle[k] = h
        master[h] = dict(handle=h, display_name=disp, inci_name='', cas_number='', functions='',
                         classification='candidate', product_count='0', supplier_spellings='',
                         source='supplier text only (not found in CosIng); plain colour name, owner decision 3',
                         cosing_restriction='', spell=colour_spell[k], merged_from='')

    # products
    cls = {h: r['classification'] for h, r in master.items()}
    counts = collections.Counter()
    status_count, moved = collections.Counter(), collections.Counter()
    out = []
    for p in products:
        handles = []
        for h in p['ingredient_handles']:
            h = remap.get(h, h)
            if h not in handles:
                handles.append(h)
        verified = [h for h in handles if cls[h] == 'verified']
        cand = [h for h in handles if cls[h] == 'candidate']
        colour, unmatched = [], []
        for u in p['unmatched']:
            if COLOUR_PAT.match(u):
                h = colour_handle[key(u)]
                if h not in cand and h not in colour:
                    colour.append(h)
            else:
                unmatched.append(u)
        cand += colour
        for h in verified + cand:
            counts[h] += 1
        # what goes into beauty.ingredients_unmatched: candidate display names, then left-over names
        shop_unm = []
        for name in [master[h]['display_name'] for h in cand] + unmatched:
            name = squash(name)
            if name and name not in shop_unm:
                shop_unm.append(name)
        if not verified:
            status = 'missing'
        elif p['status'] == 'complete' and not shop_unm:
            status = 'complete'
        else:
            status = 'partial'
        status_count[status] += 1
        moved['%s -> %s' % (p['status'], status)] += 1
        out.append(dict(id=p['id'], handle=p['handle'], status=status, step3_status=p['status'],
                        verified_handles=verified, candidate_handles=cand, unmatched=unmatched,
                        shopify_unmatched=shop_unm, flags=p['flags'], source_hash=p['source_hash']))
    with open(os.path.join(HERE, 'product_ingredients_final.jsonl'), 'w', encoding='utf-8') as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + '\n')

    rows = []
    for h, r in master.items():
        if counts[h] == 0:
            sys.exit('master row without products: %s' % h)
        r['product_count'] = counts[h]
        r['supplier_spellings'] = ' | '.join('%s (%d)' % (s, c) for s, c in
                                             sorted(r['spell'].items(), key=lambda x: (-x[1], x[0])))
        rows.append(r)
    rows.sort(key=lambda r: (-r['product_count'], r['handle']))
    cols = ['handle', 'display_name', 'inci_name', 'cas_number', 'functions', 'classification', 'product_count',
            'supplier_spellings', 'source', 'cosing_restriction', 'merged_from']
    with open(os.path.join(HERE, 'ingredients_master_final.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])
    with open(os.path.join(HERE, 'colourant_merges.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['decision', 'record', 'other_record', 'basis', 'justification', 'products_before', 'supplier_spellings_moved'])
        w.writerows(merge_rows)
    c = collections.Counter(r['classification'] for r in rows)
    stats = dict(verified=c['verified'], candidate=c['candidate'], colour_name_candidates=len(colour_handle),
                 colour_name_products=sum(1 for o in out if any(h in colour_handle.values() for h in o['candidate_handles'])),
                 status=dict(status_count), status_change_from_step3=dict(sorted(moved.items())),
                 verified_links=sum(len(o['verified_handles']) for o in out),
                 unmatched_entries=sum(len(o['shopify_unmatched']) for o in out),
                 products_with_unmatched=sum(1 for o in out if o['shopify_unmatched']),
                 merges={s: d for s, d in remap.items()},
                 products_after_merge={d: counts[d] for d in set(remap.values())})
    with open(os.path.join(HERE, 'decisions_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=1, sort_keys=True, ensure_ascii=False)
    print(json.dumps(stats, indent=1, sort_keys=True, ensure_ascii=False))


if __name__ == '__main__':
    main()
