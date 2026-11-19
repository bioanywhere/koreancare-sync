#!/usr/bin/env python3
"""Step 8A: apply names_plan.tsv to the `name` field of ingredient records.

Usage:  python3 load_names.py backup    # full copy of all ingredient records -> names_backup.jsonl (refuses to overwrite)
        python3 load_names.py load      # set `name` where the record still has the plan's old name
        python3 load_names.py verify    # read back: every record in names_applied.tsv carries its new name

Safe to re-run. Only the field `name` is sent; handles (and so page addresses) never change. A record whose
current name is neither the plan's old name nor its new name is skipped and reported (someone edited it since).
Every change made is appended to names_applied.tsv, which is the lasting before/after record.
"""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))
from shopify_api import gql
from dump import dump
PLAN = os.path.join(HERE, 'names_plan.tsv'); BACKUP = os.path.join(HERE, 'names_backup.jsonl'); APPLIED = os.path.join(HERE, 'names_applied.tsv')
COLS = ['handle', 'id', 'inci_name', 'old_name', 'new_name', 'reason']
UPDATE = '''mutation($id: ID!, $name: String!) { metaobjectUpdate(id: $id, metaobject: {fields: [{key: "name", value: $name}]}) {
  metaobject { handle name: field(key: "name") { value } } userErrors { field message code } } }'''


def read(path): return list(csv.DictReader(open(path, encoding='utf-8'), delimiter='\t')) if os.path.exists(path) else []


def backup():
    if os.path.exists(BACKUP): print('backup already exists, not overwritten:', BACKUP); return
    rows = dump()
    with open(BACKUP, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('backup written: %d records' % len(rows))


def load():
    if not os.path.exists(BACKUP): sys.exit('run "backup" first')
    plan = read(PLAN); cur = {r['id']: r for r in dump()}
    done = skipped = already = 0; new_file = not os.path.exists(APPLIED)
    with open(APPLIED, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, COLS, delimiter='\t')
        if new_file: w.writeheader()
        for p in plan:
            r = cur.get(p['id'])
            if not r or r['handle'] != p['handle']: print('SKIP (record not found):', p['handle']); skipped += 1; continue
            now = r['fields'].get('name')
            if now == p['new_name']: already += 1; continue
            if now != p['old_name']: print('SKIP (name changed since the plan): %s is now %r' % (p['handle'], now)); skipped += 1; continue
            d = gql(UPDATE, {'id': p['id'], 'name': p['new_name']})['metaobjectUpdate']
            if d['userErrors']: print('ERROR', p['handle'], d['userErrors']); skipped += 1; continue
            assert d['metaobject']['handle'] == p['handle'], 'handle changed for ' + p['handle']
            w.writerow(p); f.flush(); done += 1
    print('%d in plan: %d changed now, %d already correct, %d skipped' % (len(plan), done, already, skipped))


def verify():
    applied = read(APPLIED); cur = {r['id']: r for r in dump()}; bad = 0
    for p in applied:
        r = cur.get(p['id'])
        if not r or r['handle'] != p['handle'] or r['fields'].get('name') != p['new_name']:
            bad += 1; print('MISMATCH', p['handle'], r and r['fields'].get('name'))
    # nothing else may differ from the backup except `name` on applied records (and fields added by later steps)
    back = {}
    for line in open(BACKUP, encoding='utf-8'):
        b = json.loads(line); back[b['id']] = b
    ids = {p['id'] for p in applied}; other = 0
    for i, b in back.items():
        r = cur.get(i)
        if not r or r['handle'] != b['handle']: other += 1; print('record missing or handle changed:', b['handle']); continue
        if i not in ids and r['fields'].get('name') != b['fields'].get('name'): other += 1; print('name changed outside the plan:', b['handle'])
        for k in ('inci_name', 'synonyms', 'cas_number', 'functions', 'description'):
            if r['fields'].get(k) != b['fields'].get(k): other += 1; print('field %s differs from backup: %s' % (k, b['handle']))
    print('%d applied names checked, %d mismatches; %d records in backup, %d other differences' % (len(applied), bad, len(back), other))
    return not bad and not other


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode == 'backup': backup()
    elif mode == 'load': load()
    elif mode == 'verify': sys.exit(0 if verify() else 1)
    else: sys.exit(__doc__)
