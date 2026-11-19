#!/usr/bin/env python3
"""Step 6 and step 10: load the editorial content from ingredient_drafts.jsonl into Shopify.

Usage:  python3 load_enrichment.py check     # validate the drafts file only, no network
        python3 load_enrichment.py load      # upsert skin_concern / skin_type, then update ingredients
        python3 load_enrichment.py verify    # read everything back and compare with the drafts file

Safe to re-run: skin_concern / skin_type are upserted by handle; ingredients are matched by handle
against the records read from Shopify, and only these fields are ever sent: description, concerns,
skin_types, editorial_status and (step 10) source_urls. A record is written only when one of them
differs from the file. Nothing is deleted. A draft line with an empty description is not sent at all
(the record stays as it is).

Step 10: editorial_status may be ai_source_checked (text and links checked by AI against public
references; not a specialist review). A line with a "references" list gets those URLs appended to the
record's source_urls; URLs already there (the CosIng link first) are kept in place.
"""
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))
DRAFTS = os.path.join(HERE, 'ingredient_drafts.jsonl')
IDS = os.path.join(HERE, '..', 'normalized', 'load', 'shopify_ids.tsv')

CONCERNS = [
    ('dryness', 'Dryness', 'Skin that feels tight, rough or lacking in moisture.'),
    ('dullness-and-uneven-tone', 'Dullness and uneven tone', 'Skin that looks tired or lacks glow, or whose tone looks uneven.'),
    ('dark-spots', 'Dark spots', 'Areas of skin that look darker than the surrounding skin.'),
    ('fine-lines-and-loss-of-firmness', 'Fine lines and loss of firmness', 'Visible fine lines and skin that looks or feels less firm.'),
    ('blemish-prone-skin', 'Blemish-prone skin', 'Skin that tends to show blemishes and congested-looking pores.'),
    ('excess-oil-and-visible-pores', 'Excess oil and visible pores', 'Skin that looks shiny during the day and has pores that are easy to see.'),
    ('redness-and-sensitivity', 'Redness and sensitivity', 'Skin that tends to look red or feel uncomfortable with some products.'),
    ('rough-texture', 'Rough texture', 'Skin that feels uneven or bumpy to the touch rather than smooth.'),
    ('weakened-skin-barrier', 'Weakened skin barrier', 'Skin that loses moisture easily and feels tight or easily upset.'),
]
SKIN_TYPES = [
    ('dry', 'Dry', 'Skin that produces little oil and often feels tight or rough.'),
    ('oily', 'Oily', 'Skin that produces more oil and tends to look shiny.'),
    ('combination', 'Combination', 'Skin that is oilier in some areas, usually the forehead, nose and chin, and drier in others.'),
    ('sensitive', 'Sensitive', 'Skin that tends to feel uncomfortable or look red with some products.'),
    ('normal', 'Normal', 'Skin that is neither noticeably oily nor noticeably dry.'),
]
FIELDS = ('description', 'concerns', 'skin_types', 'editorial_status', 'source_urls')
STATUSES = ('ai_draft', 'ai_source_checked', 'reviewed')
# Words that must not appear in a description (medical / drug framing, numbers, study claims).
BANNED = re.compile(r'\b(treat\w*|cure\w*|heal(s|ing|ed)?\b|prevent\w*|anti-?inflammator\w*|inflammat\w*|acne|eczema|'
                    r'psoriasis|rosacea|dermatitis|infection\w*|disease\w*|wound\w*|antibacterial|antiseptic|medic\w*|'
                    r'therap\w*|clinical\w*|proven|stud(y|ies)|research|sunburn|spf|cancer|anti-?age?ing|wrinkle\w*|'
                    r'repair\w*|irritat\w*|collagen production|whiten\w*|bleach\w*|\d+)', re.I)
ALLOW = re.compile(r'1,2|B3|B5|B12|Q10|CI \d+|C10-30|10/1')  # digits that are part of names only


def read_drafts():
    out = []
    for n, line in enumerate(open(DRAFTS, encoding='utf-8'), 1):
        if line.strip():
            d = json.loads(line); d['_line'] = n; out.append(d)
    return out


def check(drafts):
    ck = {c[0] for c in CONCERNS}; tk = {t[0] for t in SKIN_TYPES}
    problems = []; seen = set()
    for d in drafts:
        h = d['handle']; desc = d.get('description', '').strip()
        def bad(msg): problems.append('line %d %s: %s' % (d['_line'], h, msg))
        if h in seen: bad('duplicate handle')
        seen.add(h)
        if not desc:
            if d['editorial_status'] != 'none' or d['concerns'] or d['skin_types']: bad('empty description must have status none and no references')
            continue
        if d['editorial_status'] not in STATUSES: bad('status must be one of %s' % (STATUSES,))
        for u in d.get('references', []):
            if not u.startswith('https://'): bad('reference is not an https URL: %r' % u)
        if len(desc.split()) > 45: bad('description longer than 45 words (%d)' % len(desc.split()))
        if len(re.findall(r'[.!?](\s|$)', desc)) > 2: bad('more than two sentences')
        m = BANNED.search(ALLOW.sub('', desc))
        if m: bad('banned wording: %r' % m.group(0))
        if len(d['concerns']) > 3 or set(d['concerns']) - ck: bad('concerns invalid')
        if len(d['skin_types']) > 3 or set(d['skin_types']) - tk: bad('skin_types invalid')
        if d.get('category') == 'formulation_helper' and (d['concerns'] or d['skin_types']):
            bad('formulation helper must have no concerns and no skin types')
    return problems


def ids():
    return {(r['type'], r['handle']): r['id'] for r in csv.DictReader(open(IDS), delimiter='\t')}


UPSERT = '''mutation($h: MetaobjectHandleInput!, $m: MetaobjectUpsertInput!) {
  metaobjectUpsert(handle: $h, metaobject: $m) { metaobject { id handle } userErrors { field message code } } }'''
UPDATE = '''mutation($id: ID!, $m: MetaobjectUpdateInput!) {
  metaobjectUpdate(id: $id, metaobject: $m) { metaobject { id handle } userErrors { field message code } } }'''
READ = '''query($type: String!, $cursor: String) { metaobjects(type: $type, first: 100, after: $cursor) {
  nodes { id handle fields { key value } } pageInfo { hasNextPage endCursor } } }'''


def want_urls(current, d):
    """Existing source_urls kept in order, references of the draft line appended (no duplicates)."""
    cur = json.loads(current or '[]')
    return cur + [u for u in d.get('references', []) if u not in cur]


def load(drafts):
    from shopify_api import gql, paginate
    ref = {}
    for typ, items in (('skin_concern', CONCERNS), ('skin_type', SKIN_TYPES)):
        for handle, name, desc in items:
            r = gql(UPSERT, {'h': {'type': typ, 'handle': handle}, 'm': {'fields': [
                {'key': 'name', 'value': name}, {'key': 'description', 'value': desc}]}})['metaobjectUpsert']
            assert not r['userErrors'], r['userErrors']
            ref[(typ, handle)] = r['metaobject']['id']
    print('upserted %d skin_concern and %d skin_type records' % (len(CONCERNS), len(SKIN_TYPES)))
    live = {n['handle']: n for n in paginate(READ, ['metaobjects'], {'type': 'ingredient'})}
    done = same = skipped = 0
    for d in drafts:
        if not d.get('description', '').strip():
            skipped += 1; continue
        node = live[d['handle']]
        cur = {x['key']: x['value'] for x in node['fields']}
        want = {
            'description': d['description'].strip(),
            'concerns': json.dumps([ref[('skin_concern', c)] for c in d['concerns']]),
            'skin_types': json.dumps([ref[('skin_type', t)] for t in d['skin_types']]),
            'editorial_status': d['editorial_status'],
            'source_urls': json.dumps(want_urls(cur.get('source_urls'), d)),
        }
        def norm(k):
            v = cur.get(k) or ''
            return json.dumps(json.loads(v or '[]')) if k in ('concerns', 'skin_types', 'source_urls') else v
        fields = [{'key': k, 'value': v} for k, v in want.items() if norm(k) != v]
        if not fields:
            same += 1; continue
        assert all(f['key'] in FIELDS for f in fields)
        r = gql(UPDATE, {'id': node['id'], 'm': {'fields': fields}})['metaobjectUpdate']
        assert not r['userErrors'], (d['handle'], r['userErrors'])
        assert r['metaobject']['handle'] == d['handle'], (d['handle'], r['metaobject'])
        done += 1
    print('updated %d ingredients, %d already up to date, left %d untouched (no draft)' % (done, same, skipped))


def verify(drafts):
    from shopify_api import paginate
    got = {t: {n['handle']: n for n in paginate(READ, ['metaobjects'], {'type': t})}
           for t in ('skin_concern', 'skin_type', 'ingredient')}
    by_id = {n['id']: n['handle'] for t in ('skin_concern', 'skin_type') for n in got[t].values()}
    print('skin_concern records: %d, skin_type records: %d, ingredient records: %d' % (
        len(got['skin_concern']), len(got['skin_type']), len(got['ingredient'])))
    want = {d['handle']: d for d in drafts if d.get('description', '').strip()}
    stats = {'ai_draft': 0, 'ai_source_checked': 0, 'reviewed': 0, 'none_or_empty': 0}; mism = []; stray = []; vs = {}; nourl = []
    for h, n in got['ingredient'].items():
        f = {x['key']: x['value'] for x in n['fields']}
        vs[f.get('verification_status')] = vs.get(f.get('verification_status'), 0) + 1
        st = f.get('editorial_status') or ''
        stats[st if st in STATUSES else 'none_or_empty'] += 1
        cur = (f.get('description') or '', [by_id[i] for i in json.loads(f.get('concerns') or '[]')],
               [by_id[i] for i in json.loads(f.get('skin_types') or '[]')], st)
        if h in want:
            d = want[h]
            if cur != (d['description'].strip(), d['concerns'], d['skin_types'], d['editorial_status']):
                mism.append(h)
            urls = json.loads(f.get('source_urls') or '[]')
            if [u for u in d.get('references', []) if u not in urls] or not urls or 'CosIng' not in urls[0]:
                nourl.append(h)
        elif cur != ('', [], [], ''):
            stray.append(h)
        for k in ('cautions', 'pairs_well_with', 'use_with_care_with'):
            if f.get(k) not in (None, '', '[]'): stray.append(h + ':' + k)
    print('editorial_status:', stats); print('verification_status:', vs)
    print('drafted ingredients compared: %d, mismatches: %d %s' % (len(want), len(mism), mism[:10]))
    print('drafted ingredients whose source_urls lack a reference of the file or no longer start with the CosIng link:', len(nourl), nourl[:10])
    print('records outside the drafts with editorial content, or with fields that must stay empty:', len(stray), stray[:10])
    return not mism and not stray and not nourl


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'check'
    drafts = read_drafts(); problems = check(drafts)
    n = sum(1 for d in drafts if d.get('description', '').strip())
    print('%d draft lines, %d with content, %d problems' % (len(drafts), n, len(problems)))
    for p in problems: print('  ' + p)
    if problems: sys.exit(1)
    if mode == 'load': load(drafts)
    if mode == 'verify': sys.exit(0 if verify(drafts) else 1)
