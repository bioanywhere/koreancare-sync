#!/usr/bin/env python3
"""Step 8A: find malformed ingredient display names and write the before/after plan. Read-only towards Shopify.

Usage:  python3 build_plan.py            # read all ingredient records, write names_plan.tsv and review_needed.tsv
Output: names_plan.tsv      handle, id, inci_name, old_name, new_name, reason   (what load_names.py will apply)
        review_needed.tsv   names that still look odd but have no rule; nothing is changed for these
A record already carrying its planned name is not in the plan, so after loading the plan is empty: for the
record of what was changed see names_applied.tsv (written once by load_names.py) and NAMES_REPORT.md.
"""
import csv, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from name_rules import style, KEEP, OVERRIDES
from dump import dump


def norm(s): return re.sub(r'[^a-z0-9]+', '', s.lower())
def nob(s): return re.sub(r'\([^)]*\)', ' ', s)


def reason_for(old, new):
    if norm(old) == norm(new) and old.lower() != new.lower(): return 'spacing or punctuation fixed to match the INCI name'
    if old.lower() == new.lower(): return 'capitalisation'
    return 'rewritten to match the INCI name'


def plan(rows):
    out = []; review = []; by_inci = {}
    for r in rows:
        if r['status'] != 'ACTIVE': continue
        f = r['fields']; h = r['handle']; n = f.get('name') or ''; i = ' '.join((f.get('inci_name') or '').split())
        by_inci.setdefault(i.upper(), []).append(h)
        new = None; why = None
        if h in OVERRIDES:
            new, why = OVERRIDES[h]
        elif h in KEEP or not i:
            pass
        elif norm(n) == norm(i):
            new = style(i); why = reason_for(n, new)
        else:
            # name has a bracket (common name, colour code) or is a plain-language name (Water for AQUA): only tidy checks
            base_ok = norm(nob(n)) == norm(i)
            odd = (n != ' '.join(n.split()) or re.search(r'[^\x20-\x7e]', n) or re.search(r'\S\(|\)[^\s,]', n)
                   or re.search(r'-\s|\s-|\s[,/)]|[(/]\s', n) or re.search(r'(^|[\s(/-])[a-z]{2,}', n) or n.count('(') != n.count(')')
                   or (base_ok and nob(n).lower().split() != i.lower().split()))
            if odd: review.append((h, n, i, 'looks odd, no rule'))
        if new and new != n:
            out.append({'handle': h, 'id': r['id'], 'inci_name': i, 'old_name': n, 'new_name': new, 'reason': why})
    dups = {k: v for k, v in by_inci.items() if k and len(v) > 1}
    return out, review, dups


if __name__ == '__main__':
    rows = dump()
    p, review, dups = plan(rows)
    p.sort(key=lambda x: x['handle'])
    with open(os.path.join(HERE, 'names_plan.tsv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['handle', 'id', 'inci_name', 'old_name', 'new_name', 'reason'], delimiter='\t'); w.writeheader(); w.writerows(p)
    with open(os.path.join(HERE, 'review_needed.tsv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter='\t'); w.writerow(['handle', 'name', 'inci_name', 'note']); w.writerows(review)
    print('%d records read, %d names to change, %d to review by hand, %d INCI names shared by two active records' % (len(rows), len(p), len(review), len(dups)))
    for k, v in dups.items(): print('  same INCI name:', k, v)
