#!/usr/bin/env python3
"""Step 9: keep the ingredient data in Shopify up to date as the supplier adds or changes products.

Usage (from anywhere; needs only the Admin API token that the network proxy injects):

  python3 sync.py run                    # find new / changed products, link them, refresh counts and the A-Z file
  python3 sync.py run --dry-run          # same reading and planning, writes nothing to Shopify or to the state file
  python3 sync.py run --full             # look at every product instead of only those updated since the last good run
  python3 sync.py run --recompute        # also re-check products whose source text did not change (after a rule change)
  python3 sync.py run --activate-drafts  # also set supplier drafts to ACTIVE, tag regulated items, try to publish
  python3 sync.py run --only ID[,ID]     # limit the product work to these product ids (numbers), for tests
  python3 sync.py selftest               # read-only: recompute every product and compare with what is stored
  python3 sync.py mark-index-uploaded    # record that index/bp-ingredients-index.json is now the file in the theme

What one run does, in this order (see README.md):
  1. scan products; a product needs work when beauty.ingredients_source_hash is missing or differs from the hash
     of its current source text (custom.ingredients, else the "Ingredients" part of the description)
  2. parse and match the text with the step-3/4 rules (normalize.py, CosIng copy, manual aliases, owner decisions)
  3. create `ingredient` records for CosIng-verified ingredients that have none yet (and a function record if needed)
  4. write the four beauty.* product metafields; a list that became empty is cleared
  5. (--activate-drafts) regulated tags, status ACTIVE, publish attempt
  6. refresh product_count / products on the ingredient records whose values changed
  7. rebuild index/bp-ingredients-index.json and say how far the copy in the theme is behind
  8. write last_run.md, append to runs.log, update state.json

Writes are limited to: metafieldsSet / metafieldsDelete on the four beauty.* product metafields, metaobjectUpsert
on types ingredient / ingredient_function, metaobjectUpdate of product_count / products (via
build_ingredient_products.py) and, only with --activate-drafts, tagsAdd / productUpdate(status) / publishablePublish.
No record or product is ever deleted. Safe to interrupt and run again: a product's hash is written together with
its other fields, so an unfinished product is simply picked up by the next run. Exit status is 1 if anything failed.
"""
import argparse, collections, csv, datetime, hashlib, html, json, os, re, shutil, sys, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT = os.path.dirname(HERE)
NORM = os.path.join(AUDIT, 'normalized')
LOAD = os.path.join(NORM, 'load')
for _p in (NORM, LOAD, os.path.join(AUDIT, 'names'), os.path.join(AUDIT, 'synonyms'),
           os.path.join(AUDIT, 'products'), os.path.join(AUDIT, 'index')):
    sys.path.insert(0, _p)

import normalize as N                       # step 3: parser and matcher (unchanged)
import apply_owner_decisions as D           # step 4a: colourant merges, colour-name rule
import build_load_files as B                # step 4b: how record fields and product metafields are written
from name_rules import style                # step 8A: how a display name is written
import clean_synonyms as S                  # step 7A: "Also listed as" cleaning
import build_ingredient_products as IP      # step 8B: product_count / products
import build_index as IDX                   # step 7B: A-Z data file
from shopify_api import gql, paginate

STATE = os.path.join(HERE, 'state.json')
LAST_RUN = os.path.join(HERE, 'last_run.md')
RUNS_LOG = os.path.join(HERE, 'runs.log')
CHANGES = os.path.join(HERE, 'changes.jsonl')              # one line per product written, with the values before
NEW_RECORDS = os.path.join(HERE, 'new_ingredients.tsv')    # every ingredient / function record this command created
NEEDS_PUBLISH = os.path.join(HERE, 'needs_publish.tsv')    # ACTIVE products that are not on the Online Store
DRY_PLAN = os.path.join(HERE, 'dry_run_plan.jsonl')        # not kept in git
UPLOADED_INDEX = os.path.join(HERE, 'theme_index_uploaded.json')   # copy of the A-Z file as last put into the theme
INDEX_PATCH = os.path.join(HERE, 'theme_index_patch.sh')         # generated, not kept in git: see write_index_patch()
INDEX_FILE = IDX.OUT

SUPPLIER_VENDOR = 'vhy00t-a5'
ONLINE_STORE_PUBLICATION = 'gid://shopify/Publication/217905037383'
# Internal tags the owner uses for regulated items. Rule read off the 44 products tagged before step 9:
# all 35 with the supplier category tag `colorlens` and all 9 with `innerbeauty` carry them, and nothing else does.
REGULATED_RULES = {'colorlens': ['regulated', 'regulated-contact-lens'],
                   'innerbeauty': ['regulated', 'regulated-supplement']}
KEYS = ('ingredient_list', 'ingredients_unmatched', 'ingredient_status', 'ingredients_source_hash')
SCAN_MARGIN_MIN = 15       # overlap between two incremental scans
FULL_SCAN_DAYS = 7         # an incremental run turns itself into a full scan when the last full scan is older
WRITE_BATCH = 6            # products per write call (4 metafields each; Shopify takes 25 per metafieldsSet)

SCAN = '''query($cursor: String, $q: String) { products(first: 60, after: $cursor, query: $q, sortKey: ID) {
  nodes { id handle title status vendor tags createdAt updatedAt onlineStoreUrl descriptionHtml
    ci: metafield(namespace: "custom", key: "ingredients") { value }
    il: metafield(namespace: "beauty", key: "ingredient_list") { value }
    iu: metafield(namespace: "beauty", key: "ingredients_unmatched") { value }
    st: metafield(namespace: "beauty", key: "ingredient_status") { value }
    sh: metafield(namespace: "beauty", key: "ingredients_source_hash") { value } }
  pageInfo { hasNextPage endCursor } } }'''
RECORDS = '''query($cursor: String, $type: String!) { metaobjects(type: $type, first: 250, after: $cursor) {
  nodes { id handle capabilities { publishable { status } }
          name: field(key: "name") { value } inci: field(key: "inci_name") { value } }
  pageInfo { hasNextPage endCursor } } }'''
FUNCTIONS = '''query($cursor: String, $type: String!) { metaobjects(type: $type, first: 250, after: $cursor) {
  nodes { id handle } pageInfo { hasNextPage endCursor } } }'''
UPSERT = '''mutation($handle: MetaobjectHandleInput!, $metaobject: MetaobjectUpsertInput!) {
  metaobjectUpsert(handle: $handle, metaobject: $metaobject) { metaobject { id handle } userErrors { field message code } } }'''


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime('%Y-%m-%dT%H:%M:%SZ')


def num(gid):
    return gid.rsplit('/', 1)[1]


# --------------------------------------------------------------------------- source text

SECTION = re.compile(r'<p>\s*<strong>\s*([^<]{1,40}?)\s*</strong>\s*</p>', re.I)


def description_ingredients(description_html):
    """The text under the supplier's "Ingredients" heading in the description, or ''.

    The supplier builds the description from three blocks, each introduced by <p><strong>Details</strong></p>,
    <p><strong>How to use</strong></p> or <p><strong>Ingredients</strong></p>."""
    d = description_html or ''
    start = None
    for m in SECTION.finditer(d):
        title = m.group(1).strip().lower()
        if start is None and title == 'ingredients':
            start = m.end()
        elif start is not None and title in ('details', 'how to use', 'description'):
            d = d[:m.start()]
            break
    if start is None:
        return ''
    t = d[start:]
    t = re.sub(r'(?i)<br\s*/?>', '\n', t)
    t = re.sub(r'(?i)</(p|div|li|h\d)>', '\n\n', t)
    t = html.unescape(re.sub(r'<[^>]+>', '', t)).replace('\xa0', ' ')
    t = re.sub(r'\n{3,}', '\n\n', '\n'.join(x.strip() for x in t.split('\n')))
    return t.strip()


def source_text(p):
    """-> (text, where). custom.ingredients exactly as stored; if that is empty, the description's Ingredients part."""
    raw = (p.get('ci') or {}).get('value') or ''
    if raw.strip():
        return raw, 'custom.ingredients'
    alt = description_ingredients(p.get('descriptionHtml'))
    if alt:
        return alt, 'description'
    return '', 'none'


def source_hash(text):
    return hashlib.sha256((text or '').encode('utf-8')).hexdigest()[:16]


# --------------------------------------------------------------------------- rules (steps 3 and 4, unchanged)

class Rules:
    """The reference file plus the owner decisions, in the form needed to process one product at a time."""

    def __init__(self):
        N.REF.load()
        if not N.REF.loaded:
            sys.exit('reference file missing: %s' % N.REF_CSV)
        self.remap = dict(D.REFERENCE_MERGES)            # colour code record -> chemical name record
        self.remap.update(dict(D.SUPPLIER_CODE_MERGES))   # candidate "CI 77491/Iron Oxide Red" -> ci-77491
        # step-3 candidates (names seen in several products of several brands; they have no Shopify record)
        self.cand_by_key, self.cand_display = {}, {}
        with open(os.path.join(NORM, 'ingredients_master.tsv'), encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                if r['classification'] != 'candidate':
                    continue
                self.cand_display[r['handle']] = r['display_name']
                for s in D.parse_spellings(r['supplier_spellings']):
                    self.cand_by_key[N.key(s)] = r['handle']
        # step-4 colour-name candidates ("Red 202") and the final display names
        self.colour_by_key = {}
        with open(os.path.join(LOAD, 'ingredients_master_final.tsv'), encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                if r['classification'] != 'candidate':
                    continue
                self.cand_display[r['handle']] = r['display_name']
                if 'plain colour name' in r['source']:
                    for s in D.parse_spellings(r['supplier_spellings']):
                        self.colour_by_key[N.key(s)] = r['handle']
        self.restrictions = B.load_restrictions()
        self.entry_by_handle = {}
        for e in N.REF.entries.values():
            self.entry_by_handle.setdefault(N.slug(e['inci']), e)

    def compute(self, p):
        """One product -> dict(hash, where, status, handles (verified, in declared order), unmatched, flags,
        spellings {handle: Counter of supplier spellings}). Mirrors normalize.main + apply_owner_decisions.main."""
        text, where = source_text(p)
        out = {'hash': source_hash(text), 'where': where, 'spellings': collections.defaultdict(collections.Counter)}
        if not text.strip():
            items, flags = [], {'no_text'}
        elif set(p.get('tags') or []) & N.NON_COSMETIC_TAGS:
            items, flags = [], {'contact_lens_not_a_cosmetic_list'}
        else:
            items, flags = N.parse_product(text, [])
        flags = set(flags)
        full_list = 'has_full_list' in flags
        flags.discard('has_full_list')
        seq, step3_handles, step3_unm = [], [], []        # seq: ('v' | 'c', handle) in declared order
        for it in items:
            if it[0] in ('ing', 'dup'):
                h = N.slug(N.REF.entries[it[2]]['inci'])
                out['spellings'][self.remap.get(h, h)][it[1]] += 1
                if it[0] == 'ing':
                    step3_handles.append(h)
                    seq.append(('v', self.remap.get(h, h)))
            elif it[0] == 'unm':
                h = self.cand_by_key.get(N.key(it[1]))
                if h:
                    if h not in step3_handles:
                        step3_handles.append(h)
                    if h in self.remap:
                        seq.append(('v', self.remap[h]))
                        out['spellings'][self.remap[h]][it[1]] += 1
                    else:
                        seq.append(('c', h))
                else:
                    step3_unm.append(it[1])
        verified, cand = [], []
        for kind, h in seq:
            tgt = verified if kind == 'v' else cand
            if h not in tgt:
                tgt.append(h)
        cand_names = [self.cand_display[h] for h in cand]
        colour, unmatched = [], []
        for u in step3_unm:
            if D.COLOUR_PAT.match(u):
                h = self.colour_by_key.get(N.key(u))
                name = self.cand_display[h] if h else u       # a colour name not seen before keeps its own spelling
                if name not in cand_names and name not in colour:
                    colour.append(name)
            else:
                unmatched.append(u)
        shop_unm = []
        for name in cand_names + colour + unmatched:
            name = N.squash(name)
            if name and name not in shop_unm:
                shop_unm.append(name)
        if 'no_text' in flags or not step3_handles:
            step3 = 'missing'
        elif not step3_unm and full_list and len(step3_handles) >= N.SHORT_LIST and 'key_ingredients_only' not in flags:
            step3 = 'complete'
        else:
            step3 = 'partial'
        if not verified:
            status = 'missing'
        elif step3 == 'complete' and not shop_unm:
            status = 'complete'
        else:
            status = 'partial'
        out['unmatched_total'] = len(shop_unm)
        if len(shop_unm) > B.MAX_TEXT_LIST:               # Shopify's limit for a text list; same handling as step 4
            shop_unm = shop_unm[:B.MAX_TEXT_LIST]
            if status == 'complete':
                status = 'partial'
        out.update(status=status, handles=verified, unmatched=shop_unm, flags=sorted(flags))
        return out


# --------------------------------------------------------------------------- Shopify state

class Store:
    def __init__(self):
        self.ing = {}          # handle -> {'id', 'active', 'name', 'inci'}
        self.by_id = {}        # gid -> handle
        self.fn = {}           # function handle -> gid

    def load(self):
        for n in paginate(RECORDS, ['metaobjects'], {'type': 'ingredient'}):
            self.ing[n['handle']] = {'id': n['id'], 'active': n['capabilities']['publishable']['status'] == 'ACTIVE',
                                     'name': (n['name'] or {}).get('value') or '', 'inci': (n['inci'] or {}).get('value') or ''}
            self.by_id[n['id']] = n['handle']
        for n in paginate(FUNCTIONS, ['metaobjects'], {'type': 'ingredient_function'}):
            self.fn[n['handle']] = n['id']


def scan(since=None, only=None):
    """Yield product nodes. since: datetime -> only products updated at or after it."""
    q = None
    if only:
        q = ' OR '.join('id:%s' % i for i in only)
    elif since:
        q = "updated_at:>='%s'" % iso(since)
    for n in paginate(SCAN, ['products'], {'q': q}):
        yield n


def current_values(p):
    """What Shopify holds now, in the same shape as the wanted values (missing metafield -> empty)."""
    return {'ingredient_list': json.loads((p['il'] or {}).get('value') or '[]'),
            'ingredients_unmatched': json.loads((p['iu'] or {}).get('value') or '[]'),
            'ingredient_status': (p['st'] or {}).get('value') or '',
            'ingredients_source_hash': (p['sh'] or {}).get('value') or ''}


# --------------------------------------------------------------------------- new ingredient records

def new_record_name(entry, spellings):
    """Display name for a new record, written the step-8 way.

    The INCI name, each word capitalised (name_rules.style). If the supplier used a plain name that the reference
    itself documents for this entry (a US label name or listed synonym, e.g. "Beeswax" for CERA ALBA), that name is
    used instead. Supplier additions in brackets are never copied into the name (step 8 found wrong ones)."""
    inci_key = N.key(entry['inci'])
    plain = collections.Counter()
    for s, c in spellings.items():
        if N.r0(s) and '(' not in s and '[' not in s and not re.search(r'[#:/\\]', s):
            plain[N.squash(s)] += c
    if plain:
        best = sorted(plain.items(), key=lambda x: (-x[1], x[0]))[0][0]
        if N.key(best) != inci_key and not any(N.key(s) == inci_key for s in plain):
            return style(best)
    return style(entry['inci'])


def record_fields(rules, store, entry, spellings, today):
    """Field values for a new ingredient record: the same fields, filled the same way, as the step-4 load."""
    name = new_record_name(entry, spellings)
    row = {'display_name': name, 'inci_name': entry['inci'], 'cas_number': entry['cas'], 'functions': entry['functions'],
           'supplier_spellings': '', 'source': 'CosIng ref no %s' % entry['no']}
    f = B.ingredient_fields(row, store.fn, rules.restrictions)
    f['last_reviewed'] = today
    other = {S.key(v['name']) for v in store.ing.values()} | {S.key(v['inci']) for v in store.ing.values()}
    raw = [s for s, _ in sorted(spellings.items(), key=lambda x: (-x[1], x[0]))]
    syn, _ = S.clean_record(name, entry['inci'], raw, other - {''})
    if syn:
        f['synonyms'] = json.dumps(syn, ensure_ascii=False)
    return f


def create_records(rules, store, needed, today, dry, log):
    """needed: {handle: Counter(spellings)} for verified handles without a record. Returns list of created rows."""
    created = []
    # function records first (a CosIng function that no existing ingredient has used yet)
    fn_needed = {}
    for h in needed:
        for x in B.split_functions(rules.entry_by_handle[h]['functions']):
            if B.slug(x) not in store.fn:
                fn_needed[B.slug(x)] = B.function_name(x)
    for fh, fname in sorted(fn_needed.items()):
        if dry:
            store.fn[fh] = 'gid://shopify/Metaobject/DRYRUN-%s' % fh
            created.append(('ingredient_function', fh, '(dry run)', fname, '', ''))
            continue
        d = gql(UPSERT, {'handle': {'type': 'ingredient_function', 'handle': fh},
                         'metaobject': {'fields': [{'key': 'name', 'value': fname},
                                                   {'key': 'source_url', 'value': B.SOURCE_URL}]}})['metaobjectUpsert']
        if d['userErrors'] or not d['metaobject'] or d['metaobject']['handle'] != fh:
            log.error('function record %s: %s' % (fh, d['userErrors'] or d['metaobject']))
            continue
        store.fn[fh] = d['metaobject']['id']
        created.append(('ingredient_function', fh, d['metaobject']['id'], fname, '', ''))
    for h in sorted(needed):
        e = rules.entry_by_handle[h]
        try:
            f = record_fields(rules, store, e, needed[h], today)
        except KeyError as err:                      # a function record could not be created
            log.error('ingredient %s: missing function record %s' % (h, err))
            continue
        if dry:
            store.ing[h] = {'id': 'gid://shopify/Metaobject/DRYRUN-%s' % h, 'active': True, 'name': f['name'], 'inci': e['inci']}
            created.append(('ingredient', h, '(dry run)', f['name'], e['inci'], e['no']))
            continue
        d = gql(UPSERT, {'handle': {'type': 'ingredient', 'handle': h},
                         'metaobject': {'fields': [{'key': k, 'value': v} for k, v in f.items()],
                                        'capabilities': {'publishable': {'status': 'ACTIVE'}}}})['metaobjectUpsert']
        if d['userErrors'] or not d['metaobject'] or d['metaobject']['handle'] != h:
            log.error('ingredient record %s: %s' % (h, d['userErrors'] or d['metaobject']))
            continue
        store.ing[h] = {'id': d['metaobject']['id'], 'active': True, 'name': f['name'], 'inci': e['inci']}
        store.by_id[d['metaobject']['id']] = h
        created.append(('ingredient', h, d['metaobject']['id'], f['name'], e['inci'], e['no']))
    if created and not dry:
        first = not os.path.exists(NEW_RECORDS)
        with open(NEW_RECORDS, 'a', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh, delimiter='\t', lineterminator='\n')
            if first:
                w.writerow(['date', 'type', 'handle', 'id', 'name', 'inci_name', 'cosing_ref_no'])
            for c in created:
                w.writerow([today] + list(c))
    return created


# --------------------------------------------------------------------------- product writes

def write_products(jobs, log):
    """jobs: [(product node, wanted values, current values)]. Returns the list of jobs written without error.

    Per product: metafieldsDelete for a list that must become empty (only if a value is stored now), then
    metafieldsSet for the rest. Both travel in one request, deletes first, and the hash is part of the set,
    so a product is never left with a new hash and old lists."""
    done = []

    def send(part):
        dele, sets = [], []
        for p, want, cur in part:
            for k in KEYS:
                v = want[k]
                if k in ('ingredient_list', 'ingredients_unmatched'):
                    if not v:
                        if cur[k]:
                            dele.append({'ownerId': p['id'], 'namespace': 'beauty', 'key': k})
                        continue
                    t = 'list.metaobject_reference' if k == 'ingredient_list' else 'list.single_line_text_field'
                    sets.append({'ownerId': p['id'], 'namespace': 'beauty', 'key': k, 'type': t,
                                 'value': json.dumps(v, ensure_ascii=False)})
                else:
                    sets.append({'ownerId': p['id'], 'namespace': 'beauty', 'key': k, 'type': 'single_line_text_field', 'value': v})
        for m in dele + sets:                                   # refuse anything outside the four fields
            assert m['namespace'] == 'beauty' and m['key'] in KEYS and m['ownerId'].startswith('gid://shopify/Product/'), m
        decl, body, var = ['$s: [MetafieldsSetInput!]!'], [], {'s': sets}
        if dele:
            decl.append('$d: [MetafieldIdentifierInput!]!')
            var['d'] = dele
            body.append('del: metafieldsDelete(metafields: $d) { deletedMetafields { ownerId key } userErrors { field message } }')
        body.append('set: metafieldsSet(metafields: $s) { metafields { id } userErrors { field message code } }')
        d = gql('mutation(%s) { %s }' % (', '.join(decl), ' '.join(body)), var)
        errs = ((d.get('del') or {}).get('userErrors') or []) + d['set']['userErrors']
        return errs

    for s in range(0, len(jobs), WRITE_BATCH):
        part = jobs[s:s + WRITE_BATCH]
        try:
            errs = send(part)
        except Exception as e:
            errs = [{'message': str(e)[:300]}]
        if not errs:
            done.extend(part)
            continue
        for job in part:                                        # isolate the product that failed
            try:
                errs = send([job])
            except Exception as e:
                errs = [{'message': str(e)[:300]}]
            if errs:
                log.error('product %s (%s): %s' % (num(job[0]['id']), job[0]['handle'], json.dumps(errs, ensure_ascii=False)[:400]))
            else:
                done.append(job)
    return done


# --------------------------------------------------------------------------- drafts

def is_supplier_draft(p):
    return p['status'] == 'DRAFT' and p['vendor'] == SUPPLIER_VENDOR and (p['title'] or '').lstrip().startswith('[')


def regulated_tags(tags):
    out = []
    for cat, add in REGULATED_RULES.items():
        if cat in tags:
            out += [t for t in add if t not in tags and t not in out]
    return out


def activate_drafts(drafts, dry, log):
    """Tags first, then status, then a publish attempt. Returns dict of counts and notes."""
    res = {'found': len(drafts), 'activated': 0, 'tagged': 0, 'published': 0, 'publish_note': ''}
    can_publish = True
    for p in drafts:
        add = regulated_tags(p['tags'])
        if dry:
            print('  would activate %s %s%s' % (num(p['id']), p['title'][:70], (' + tags %s' % add) if add else ''))
            continue
        try:
            if add:
                d = gql('mutation($id: ID!, $tags: [String!]!) { tagsAdd(id: $id, tags: $tags) { userErrors { field message } } }',
                        {'id': p['id'], 'tags': add})['tagsAdd']
                if d['userErrors']:
                    log.error('tags on %s: %s' % (num(p['id']), d['userErrors'])); continue
                res['tagged'] += 1
            d = gql('mutation($id: ID!) { productUpdate(product: {id: $id, status: ACTIVE}) { product { id status } userErrors { field message } } }',
                    {'id': p['id']})['productUpdate']
            if d['userErrors'] or d['product']['status'] != 'ACTIVE':
                log.error('activate %s: %s' % (num(p['id']), d['userErrors'])); continue
            res['activated'] += 1
        except Exception as e:
            log.error('activate %s: %s' % (num(p['id']), str(e)[:300])); continue
        if can_publish:
            try:
                d = gql('mutation($id: ID!, $pub: ID!) { publishablePublish(id: $id, input: [{publicationId: $pub}]) { userErrors { field message } } }',
                        {'id': p['id'], 'pub': ONLINE_STORE_PUBLICATION})['publishablePublish']
                if d['userErrors']:
                    log.error('publish %s: %s' % (num(p['id']), d['userErrors']))
                else:
                    res['published'] += 1
            except Exception as e:
                if 'ACCESS_DENIED' in str(e):
                    can_publish = False            # not an error of this run: the token simply may not publish
                    m = re.search(r'Required access: `([a-z_]+)`', str(e))
                    res['publish_note'] = 'the access token cannot publish (missing scope: %s)' % (m.group(1) if m else 'write_publications')
                else:
                    log.error('publish %s: %s' % (num(p['id']), str(e)[:300]))
    return res


def unpublished_active():
    """ACTIVE products that are not on the Online Store (no storefront address)."""
    q = '''query($cursor: String) { products(first: 100, after: $cursor, query: "status:active AND published_status:unpublished", sortKey: ID) {
      nodes { id handle title status onlineStoreUrl tags } pageInfo { hasNextPage endCursor } } }'''
    return [n for n in paginate(q, ['products']) if n['status'] == 'ACTIVE' and not n['onlineStoreUrl']]


# --------------------------------------------------------------------------- A-Z file

def index_entries(path):
    d = json.load(open(path, encoding='utf-8'))
    return {(r[0], (r[1] if len(r) > 1 and r[1] else IDX.slug(r[0]))): json.dumps(r, ensure_ascii=False) for r in d['items']}


def index_staleness():
    """-> (number of entries that are new, changed or gone compared with the copy in the theme, or None if unknown)."""
    if not os.path.exists(UPLOADED_INDEX) or not os.path.exists(INDEX_FILE):
        return None
    a, b = index_entries(INDEX_FILE), index_entries(UPLOADED_INDEX)
    return sum(1 for k in a if b.get(k) != a[k]) + sum(1 for k in b if k not in a)


AWK = ("awk 'NR==FNR{ n=$2; t=substr($0, length($1)+length($2)+3); if($1!=\"D\"){a[n]=a[n] t \"\\n\"} "
       "if($1!=\"A\"){d[n]=1} next } { if(FNR in a) printf \"%s\", a[FNR]; if(!(FNR in d)) print }'")


def write_index_patch():
    """Write theme_index_patch.sh: a small script for the theme tool that turns the copy in the theme into the
    fresh file by replacing only the lines that differ, and refuses to save unless the result is byte-identical
    (md5). Returns its size in characters, or None if there is nothing to patch or no known theme copy."""
    if os.path.exists(INDEX_PATCH):
        os.remove(INDEX_PATCH)
    if not os.path.exists(UPLOADED_INDEX):
        return None
    import difflib
    old = open(UPLOADED_INDEX, encoding='utf-8').read().split('\n')[:-1]
    new = open(INDEX_FILE, encoding='utf-8').read().split('\n')[:-1]
    if old == new:
        return None
    ops = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        if tag == 'replace' and i2 - i1 == j2 - j1:
            ops += ['C %d %s' % (i1 + 1 + k, new[j1 + k]) for k in range(i2 - i1)]
            continue
        ops += ['A %d %s' % (i1 + 1, l) for l in new[j1:j2]]          # add before old line i1+1
        ops += ['D %d' % (n + 1) for n in range(i1, i2)]              # drop old line
    if any(l.strip() == 'BPEOF' for l in ops) or any(int(o.split(' ', 2)[1]) > len(old) for o in ops):
        return None                                                    # cannot be expressed; upload the whole file
    md5 = hashlib.md5(open(INDEX_FILE, 'rb').read()).hexdigest()
    asset = IDX.ASSET
    body = ("cat > /tmp/bp.patch <<'BPEOF'\n%s\nBPEOF\n%s /tmp/bp.patch %s > /tmp/bp-new.json\n"
            "wc -c /tmp/bp-new.json\nmd5sum /tmp/bp-new.json\n"
            "test \"$(md5sum < /tmp/bp-new.json | cut -d' ' -f1)\" = \"%s\" && cp /tmp/bp-new.json %s && echo COPIED\n"
            "wc -c %s\njq -r '\"entries: \\(.items | length), count field: \\(.count)\"' %s\n"
            % ('\n'.join(ops), AWK, asset, md5, asset, asset, asset))
    with open(INDEX_PATCH, 'w', encoding='utf-8') as f:
        f.write(body)
    return len(body)


# --------------------------------------------------------------------------- run

class Log:
    def __init__(self):
        self.errors, self.warnings = [], []

    def error(self, msg):
        self.errors.append(msg); sys.stderr.write('ERROR %s\n' % msg)

    def warn(self, msg):
        self.warnings.append(msg); sys.stderr.write('warning: %s\n' % msg)


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {}


def plan_products(rules, store, nodes, recompute):
    """-> (work, stats). work: [(node, computed, current)] for products that need looking at."""
    work, stats = [], collections.Counter()
    for p in nodes:
        stats['scanned'] += 1
        cur = current_values(p)
        text, _ = source_text(p)
        h = source_hash(text)
        if not cur['ingredients_source_hash']:
            stats['no_hash'] += 1
        elif cur['ingredients_source_hash'] != h:
            stats['stale_hash'] += 1
        elif not recompute:
            continue
        work.append((p, rules.compute(p), cur))
    return work, stats


def cmd_run(args):
    started = now()
    today = started.strftime('%Y-%m-%d')
    log = Log()
    state = load_state()
    dry = args.dry_run
    only = [x for x in (args.only or '').split(',') if x]
    last_full = state.get('last_full_scan')
    full = args.full or args.recompute or not state.get('last_success_scan_start')
    if not full and (not last_full or (started - datetime.datetime.fromisoformat(last_full.replace('Z', '+00:00'))).days >= FULL_SCAN_DAYS):
        full = True
    since = None
    if not full:
        since = datetime.datetime.fromisoformat(state['last_success_scan_start'].replace('Z', '+00:00')) - datetime.timedelta(minutes=SCAN_MARGIN_MIN)
    mode = 'only %s' % ','.join(only) if only else ('full scan' if full else 'products updated since %s' % iso(since))
    print('sync %s%s: %s' % (iso(started), ' (dry run)' if dry else '', mode))

    rules = Rules()
    store = Store()
    store.load()
    print('ingredient records in Shopify: %d, function records: %d' % (len(store.ing), len(store.fn)))

    nodes = list(scan(since, only))
    work, stats = plan_products(rules, store, nodes, args.recompute)
    print('products scanned: %(scanned)d; without hash: %(no_hash)d; source text changed: %(stale_hash)d' % {
        k: stats[k] for k in ('scanned', 'no_hash', 'stale_hash')})

    # new ingredient records
    needed = collections.defaultdict(collections.Counter)
    for p, c, cur in work:
        for h in c['handles']:
            if h not in store.ing:
                if h not in rules.entry_by_handle:
                    log.error('no reference entry for handle %s (product %s)' % (h, num(p['id'])))
                    continue
                needed[h].update(c['spellings'].get(h, {}))
    created = create_records(rules, store, needed, today, dry, log) if needed else []
    new_ing = [c for c in created if c[0] == 'ingredient']
    new_fn = [c for c in created if c[0] == 'ingredient_function']

    # wanted values and writes
    jobs, plan_lines, status_count, moved = [], [], collections.Counter(), collections.Counter()
    for p, c, cur in work:
        missing = [h for h in c['handles'] if h not in store.ing]
        if missing:
            log.error('product %s skipped: no record for %s' % (num(p['id']), ', '.join(missing)))
            continue
        for h in c['handles']:
            if not store.ing[h]['active']:
                log.warn('product %s links to a record that is not active: %s' % (num(p['id']), h))
        want = {'ingredient_list': [store.ing[h]['id'] for h in c['handles']], 'ingredients_unmatched': c['unmatched'],
                'ingredient_status': c['status'], 'ingredients_source_hash': c['hash']}
        if c['unmatched_total'] > len(c['unmatched']):
            log.warn('product %s: %d unmatched names, only the first %d fit into Shopify' % (num(p['id']), c['unmatched_total'], len(c['unmatched'])))
        if want == cur:
            continue
        status_count[c['status']] += 1
        moved['%s -> %s' % (cur['ingredient_status'] or '(none)', c['status'])] += 1
        jobs.append((p, want, cur))
        plan_lines.append({'id': p['id'], 'handle': p['handle'], 'title': p['title'], 'product_status': p['status'],
                           'source': c['where'], 'flags': c['flags'],
                           'before': {'status': cur['ingredient_status'], 'hash': cur['ingredients_source_hash'],
                                      'ingredient_list': cur['ingredient_list'], 'unmatched': cur['ingredients_unmatched']},
                           'after': {'status': c['status'], 'hash': c['hash'], 'ingredient_list': want['ingredient_list'],
                                     'ingredient_handles': c['handles'], 'unmatched': c['unmatched']}})
    print('products to write: %d %s' % (len(jobs), dict(status_count)))
    print('new ingredient records: %d%s' % (len(new_ing), (' (+%d function records)' % len(new_fn)) if new_fn else ''))
    for c in new_ing:
        print('  + %s  "%s"  (INCI %s, CosIng ref no %s)' % (c[1], c[3], c[4], c[5]))

    written = []
    if dry:
        with open(DRY_PLAN, 'w', encoding='utf-8') as f:
            for l in plan_lines:
                f.write(json.dumps(l, ensure_ascii=False) + '\n')
        for l in plan_lines:
            a, b = l['after'], l['before']
            print('  %s %-9s -> %-9s linked %3d -> %3d, unmatched %3d -> %3d  %s' % (
                num(l['id']), b['status'] or '(none)', a['status'], len(b['ingredient_list']), len(a['ingredient_list']),
                len(b['unmatched']), len(a['unmatched']), l['title'][:60]))
        print('plan written to %s' % DRY_PLAN)
    elif jobs:
        written = write_products(jobs, log)
        ok = {j[0]['id'] for j in written}
        with open(CHANGES, 'a', encoding='utf-8') as f:
            for l in plan_lines:
                if l['id'] in ok:
                    l = dict(l, run=iso(started)); l['after'] = {k: v for k, v in l['after'].items() if k != 'ingredient_handles'}
                    l['after']['ingredient_handles'] = [store.by_id.get(g, g) for g in l['after']['ingredient_list']]
                    del l['after']['ingredient_list']
                    f.write(json.dumps(l, ensure_ascii=False) + '\n')
        print('products written: %d of %d' % (len(written), len(jobs)))

    # drafts
    act = None
    drafts = [n for n in scan(only=only) if is_supplier_draft(n)] if only else \
        [n for n in paginate(SCAN, ['products'], {'q': 'status:draft'}) if is_supplier_draft(n)]
    if args.activate_drafts:
        print('supplier drafts found: %d' % len(drafts))
        act = activate_drafts(drafts, dry, log)
    unpub = [] if dry else unpublished_active()
    if not dry:
        with open(NEEDS_PUBLISH, 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f, delimiter='\t', lineterminator='\n')
            w.writerow(['id', 'handle', 'title'])
            for n in unpub:
                w.writerow([n['id'], n['handle'], n['title']])

    # counts on ingredient records
    count_changes = None
    if not dry:
        try:
            changes, cstats, _ = IP.diff()
            count_changes = len(changes)
            if changes:
                IP.write(changes)
            print('ingredient records whose product count or list changed: %d' % count_changes)
        except Exception as e:
            log.error('product counts: %s' % str(e)[:400])

    # A-Z file
    stale = None
    if not dry:
        try:
            IDX.build()
            IDX.chunk()
            stale = index_staleness()
            write_index_patch()
            print('theme index asset is stale by %s entries' % ('an unknown number of' if stale is None else stale))
        except Exception as e:
            log.error('A-Z file: %s' % str(e)[:400])

    finished = now()
    if dry:
        print('dry run finished: nothing was written. errors: %d' % len(log.errors))
        return 1 if log.errors else 0

    if not log.errors and not only:
        state['last_success_scan_start'] = iso(started)
        if full:
            state['last_full_scan'] = iso(started)
    state['last_run'] = iso(started)
    state['last_run_ok'] = not log.errors
    with open(STATE, 'w') as f:
        json.dump(state, f, indent=1, sort_keys=True); f.write('\n')

    L = []
    L.append('# Ingredient sync: last run')
    L.append('')
    L.append('- Started %s, finished %s (UTC). Mode: %s.%s' % (iso(started), iso(finished), mode, ' Drafts: --activate-drafts.' if args.activate_drafts else ''))
    L.append('- Result: **%s**' % ('OK' if not log.errors else '%d ERROR(S), see below' % len(log.errors)))
    L.append('- Products scanned: %d. Needed work: %d (no hash %d, source text changed %d%s). Written: %d.' % (
        stats['scanned'], len(work), stats['no_hash'], stats['stale_hash'],
        ', re-checked %d' % (len(work) - stats['no_hash'] - stats['stale_hash']) if args.recompute else '', len(written)))
    L.append('- Status of the written products: %s. Changes: %s.' % (
        ', '.join('%s %d' % (k, status_count[k]) for k in ('complete', 'partial', 'missing')),
        ', '.join('%s: %d' % kv for kv in sorted(moved.items())) or 'none'))
    L.append('- New ingredient records: %d%s.' % (len(new_ing), ' (and %d new function records)' % len(new_fn) if new_fn else ''))
    if act is not None:
        L.append('- Supplier drafts found: %d; set to ACTIVE: %d; given regulated tags: %d; published to the Online Store by this run: %d%s.' % (
            act['found'], act['activated'], act['tagged'], act['published'], ('; ' + act['publish_note']) if act['publish_note'] else ''))
    else:
        L.append('- Supplier drafts waiting (not touched; run with --activate-drafts): %d.' % len(drafts))
    L.append('- ACTIVE products that are NOT on the Online Store (need publishing with the Shopify connector or in the admin): %d%s.' % (
        len(unpub), ' (listed in needs_publish.tsv)' if unpub else ''))
    L.append('- Ingredient records whose product count / product list was refreshed: %s.' % ('not done' if count_changes is None else count_changes))
    L.append('- A-Z file rebuilt. Theme index asset is stale by %s entries%s.' % (
        'an unknown number of' if stale is None else stale,
        '' if not stale else ' (upload index/bp-ingredients-index.json into the theme, then `sync.py mark-index-uploaded`)'))
    if new_ing:
        L += ['', '## New ingredient records', '', '| Handle | Name | INCI name | CosIng ref no |', '|---|---|---|---|']
        L += ['| %s | %s | %s | %s |' % (c[1], c[3], c[4], c[5]) for c in new_ing]
    if written:
        L += ['', '## Products written', '', '| Product | Status before | Status after | Linked | Unmatched | Source |', '|---|---|---|---:|---:|---|']
        okid = {j[0]['id'] for j in written}
        for l in plan_lines[:200]:
            if l['id'] in okid:
                L.append('| %s (%s) | %s | %s | %d | %d | %s |' % (l['title'].replace('|', '/')[:70], num(l['id']), l['before']['status'] or '(none)',
                                                               l['after']['status'], len(l['after']['ingredient_handles']), len(l['after']['unmatched']), l['source']))
        if len(plan_lines) > 200:
            L.append('| ... %d more, see changes.jsonl | | | | | |' % (len(plan_lines) - 200))
    if unpub:
        L += ['', '## ACTIVE but not on the Online Store', ''] + ['- %s (%s)' % (n['title'], num(n['id'])) for n in unpub[:100]]
    if log.warnings:
        L += ['', '## Warnings', ''] + ['- ' + w for w in log.warnings]
    if log.errors:
        L += ['', '## Errors', ''] + ['- ' + e for e in log.errors]
    with open(LAST_RUN, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    with open(RUNS_LOG, 'a', encoding='utf-8') as f:
        f.write('%s\t%s\tscanned=%d\tneeded_work=%d\twritten=%d\tcomplete=%d\tpartial=%d\tmissing=%d\tnew_ingredients=%d\t'
                'drafts_found=%d\tdrafts_activated=%s\tpublished=%s\tactive_not_published=%d\tcounts_refreshed=%s\tindex_stale=%s\terrors=%d\tmode=%s\n' % (
                    iso(started), 'OK' if not log.errors else 'ERRORS', stats['scanned'], len(work), len(written),
                    status_count['complete'], status_count['partial'], status_count['missing'], len(new_ing), len(drafts),
                    act['activated'] if act else '-', act['published'] if act else '-', len(unpub),
                    count_changes, stale, len(log.errors), mode))
    print('\n'.join(L[2:10]))
    return 1 if log.errors else 0


def cmd_selftest(args):
    """Recompute every product from its current source text and compare with what is stored (read-only)."""
    rules = Rules()
    store = Store()
    store.load()
    diffs, n, same_hash = [], 0, 0
    for p in scan():
        n += 1
        cur = current_values(p)
        c = rules.compute(p)
        if c['hash'] != cur['ingredients_source_hash']:
            continue
        same_hash += 1
        want = {'ingredient_list': [store.ing[h]['id'] if h in store.ing else 'NEW:' + h for h in c['handles']],
                'ingredients_unmatched': c['unmatched'], 'ingredient_status': c['status'], 'ingredients_source_hash': c['hash']}
        bad = [k for k in KEYS if want[k] != cur[k]]
        if bad:
            diffs.append((p['id'], p['handle'], bad))
    print('products read: %d; with an up-to-date hash: %d; of these, recomputed values differ from the stored ones: %d' % (n, same_hash, len(diffs)))
    for d in diffs[:30]:
        print('  ', num(d[0]), d[1], d[2])
    return 1 if diffs else 0


def cmd_mark(args):
    json.load(open(INDEX_FILE, encoding='utf-8'))
    shutil.copyfile(INDEX_FILE, UPLOADED_INDEX)
    if os.path.exists(INDEX_PATCH):
        os.remove(INDEX_PATCH)
    print('recorded: the theme now holds %s (%d bytes)' % (os.path.basename(INDEX_FILE), os.path.getsize(INDEX_FILE)))
    return 0


def main():
    ap = argparse.ArgumentParser(description='Ingredient sync (step 9). See README.md.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--dry-run', action='store_true')
    r.add_argument('--full', action='store_true')
    r.add_argument('--recompute', action='store_true')
    r.add_argument('--activate-drafts', action='store_true')
    r.add_argument('--only')
    sub.add_parser('selftest')
    sub.add_parser('mark-index-uploaded')
    args = ap.parse_args()
    try:
        code = {'run': cmd_run, 'selftest': cmd_selftest, 'mark-index-uploaded': cmd_mark}[args.cmd](args)
    except Exception:
        traceback.print_exc()
        code = 1
    sys.exit(code)


if __name__ == '__main__':
    main()
