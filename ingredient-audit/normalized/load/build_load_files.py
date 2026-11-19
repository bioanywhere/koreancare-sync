#!/usr/bin/env python3
"""Step 4b: build the JSONL files for Shopify's bulk mutation path from the final step-4a files.

  build_load_files.py functions   [--sample]   -> out/functions.jsonl        (metaobjectUpsert, type ingredient_function)
  build_load_files.py ingredients [--sample]   -> out/ingredients.jsonl      (metaobjectUpsert, type ingredient)
  build_load_files.py products    [--sample]   -> out/products.jsonl         (metafieldsSet, four beauty.* metafields)

`ingredients` needs the Shopify IDs of the function records and `products` those of the ingredient
records; both are read from shopify_ids.tsv, which parse_readback.py writes from saved query results.
No ID is typed by hand. --sample limits the run to the 5 ingredients / 2 products in sample.json.
Every value comes from ingredients_master_final.tsv, product_ingredients_final.jsonl or the reference CSV.
"""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NORM = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'out')
REF_CSV = os.path.join(NORM, 'reference', 'COSING_Ingredients-Fragrance_Inventory_v2.csv')
SOURCE_URL = 'https://huggingface.co/datasets/nad949/CosIng/resolve/main/COSING_Ingredients-Fragrance%20Inventory_v2.csv'
TODAY = '2026-11-19'
REG_PREFIX = ('This note comes from an unofficial 2023 copy of the EU CosIng ingredient inventory and has not been '
              'interpreted. Text of the "Restriction" column, copied as-is:')

UPSERT = ('mutation call($handle: MetaobjectHandleInput!, $metaobject: MetaobjectUpsertInput!) { '
          'metaobjectUpsert(handle: $handle, metaobject: $metaobject) { metaobject { id handle } '
          'userErrors { field message code } } }')
MFSET = ('mutation call($metafields: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $metafields) { '
         'metafields { id key } userErrors { field message code } } }')


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def function_name(raw):
    """'SKIN CONDITIONING - EMOLLIENT' -> 'Skin conditioning - emollient' (case change only)."""
    s = re.sub(r'\s+', ' ', raw).strip().lower()
    s = s[:1].upper() + s[1:]
    s = re.sub(r'(?i)\buv\b', 'UV', s)
    return re.sub(r'^Ph\b', 'pH', s)


def split_functions(s):
    # "NOT REPORTED" is the reference saying it has no function on file; it is not a function
    return [x.strip() for x in s.split(',') if x.strip() and x.strip().upper() != 'NOT REPORTED']


def load_master():
    with open(os.path.join(HERE, 'ingredients_master_final.tsv'), encoding='utf-8', newline='') as f:
        return [r for r in csv.DictReader(f, delimiter='\t') if r['classification'] == 'verified']


def load_products():
    return [json.loads(l) for l in open(os.path.join(HERE, 'product_ingredients_final.jsonl'), encoding='utf-8')]


def load_restrictions():
    out = {}
    with open(REF_CSV, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            out[r['COSING Ref No'].strip()] = r['Restriction'].strip()
    return out


def load_ids(kind):
    ids = {}
    with open(os.path.join(HERE, 'shopify_ids.tsv'), encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            if r['type'] == kind:
                ids[r['handle']] = r['id']
    return ids


def spellings(r):
    out = []
    for part in r['supplier_spellings'].split(' | '):
        m = re.match(r'^(.*) \((\d+)\)$', part)
        s = re.sub(r'\s+', ' ', m.group(1)).strip() if m else ''
        if s and s not in out:
            out.append(s)
    return out


def ingredient_fields(r, fn_ids, restrictions):
    """Expected field values for one ingredient record (also used by verify_load.py)."""
    f = {'name': r['display_name'], 'inci_name': r['inci_name'], 'verification_status': 'verified',
         'last_reviewed': TODAY, 'source_urls': json.dumps([SOURCE_URL])}
    syn = spellings(r)
    if syn:
        f['synonyms'] = json.dumps(syn, ensure_ascii=False)
    if re.search(r'\d', r['cas_number']):
        f['cas_number'] = r['cas_number']
    fns = split_functions(r['functions'])
    if fns:
        f['functions'] = json.dumps([fn_ids[slug(x)] for x in fns])
    refno = re.match(r'CosIng ref no (\S+)', r['source']).group(1)
    if restrictions.get(refno):
        f['regulatory_notes'] = REG_PREFIX + '\n' + restrictions[refno]
    return f


MAX_TEXT_LIST = 128   # Shopify rejects a list.single_line_text_field with more than 128 entries
                      # ("Value has more than 128 elements", tested 2026-11-19). Reference lists of 161 were accepted.


def product_metafields(p, ing_ids):
    """Expected values of the four beauty.* metafields for one product (also used by verify_load.py).

    If the unmatched-name list is longer than Shopify allows, the first MAX_TEXT_LIST names are stored in
    their original order and the status is forced to "partial"; see truncated_unmatched()."""
    um, status = p['shopify_unmatched'], p['status']
    if len(um) > MAX_TEXT_LIST:
        um = um[:MAX_TEXT_LIST]
        if status == 'complete':
            status = 'partial'
    return {
        'ingredient_list': ('list.metaobject_reference', json.dumps([ing_ids[h] for h in p['verified_handles']])),
        'ingredients_unmatched': ('list.single_line_text_field', json.dumps(um, ensure_ascii=False)),
        'ingredient_status': ('single_line_text_field', status),
        'ingredients_source_hash': ('single_line_text_field', p['source_hash']),
    }


def truncated_unmatched(prods):
    """Products whose unmatched list did not fit: (handle, status, total, stored, names left out)."""
    return [(p['handle'], p['status'], len(p['shopify_unmatched']), MAX_TEXT_LIST, p['shopify_unmatched'][MAX_TEXT_LIST:])
            for p in prods if len(p['shopify_unmatched']) > MAX_TEXT_LIST]


def build(what, sample=None, only_products=None):
    """Return (lines, mutation) for one stage. sample: dict like sample.json; only_products: set of handles."""
    master = load_master()
    if sample:
        master = [r for r in master if r['handle'] in sample['ingredients']]
    lines = []
    if what == 'functions':
        names = {}
        for r in master:
            for x in split_functions(r['functions']):
                names.setdefault(slug(x), function_name(x))
        for h in sorted(names):
            lines.append({'handle': {'type': 'ingredient_function', 'handle': h},
                          'metaobject': {'fields': [{'key': 'name', 'value': names[h]},
                                                    {'key': 'source_url', 'value': SOURCE_URL}]}})
        mutation = UPSERT
    elif what == 'ingredients':
        fn_ids, restrictions = load_ids('ingredient_function'), load_restrictions()
        for r in master:
            f = ingredient_fields(r, fn_ids, restrictions)
            lines.append({'handle': {'type': 'ingredient', 'handle': r['handle']},
                          'metaobject': {'fields': [{'key': k, 'value': v} for k, v in f.items()]}})
        mutation = UPSERT
    elif what == 'products':
        ing_ids = load_ids('ingredient')
        prods = load_products()
        if sample:
            prods = [p for p in prods if p['handle'] in sample['products']]
        if only_products is not None:
            prods = [p for p in prods if p['handle'] in only_products]
        for p in prods:
            mf = product_metafields(p, ing_ids)
            lines.append({'metafields': [{'ownerId': p['id'], 'namespace': 'beauty', 'key': k, 'type': t, 'value': v}
                                         for k, (t, v) in mf.items() if v not in ('[]', '')]})
        mutation = MFSET
    else:
        sys.exit(__doc__)
    return lines, mutation


def main():
    what = sys.argv[1]
    sample = None
    if '--sample' in sys.argv:
        sample = json.load(open(os.path.join(HERE, 'sample.json')))
    os.makedirs(OUT, exist_ok=True)
    lines, mutation = build(what, sample)
    path = os.path.join(OUT, what + ('_sample' if sample else '') + '.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for l in lines:
            f.write(json.dumps(l, ensure_ascii=False) + '\n')
    print('%s: %d lines, %d bytes' % (path, len(lines), os.path.getsize(path)))
    print('mutation to run:\n' + mutation)


if __name__ == '__main__':
    main()
