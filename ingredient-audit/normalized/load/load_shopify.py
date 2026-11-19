#!/usr/bin/env python3
"""Step 4c: run one stage of the ingredient load against Shopify through the bulk-mutation path.

  load_shopify.py functions   [--sample]
  load_shopify.py ingredients [--sample]
  load_shopify.py products    [--sample] [--only HANDLE,HANDLE]
  load_shopify.py ids                      (only refresh shopify_ids.tsv from Shopify)

Each stage: build the JSONL with build_load_files.build() -> stagedUploadsCreate -> upload ->
bulkOperationRunMutation (metaobjectUpsert or metafieldsSet) -> poll -> download the result file ->
count per-line errors -> write out/<stage>_summary.json. After a metaobject stage the record IDs are
read back from Shopify into shopify_ids.tsv (handle -> id), so no ID is ever typed by hand.

Only these writes are made: metaobjectUpsert on types ingredient / ingredient_function, and metafieldsSet
on the four beauty.* product metafields. Upserts are by handle, so re-running a stage is safe.
The script exits with status 1 if any line failed.
"""
import csv, json, os, sys, time
import requests
import build_load_files as B
from shopify_api import gql, paginate

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
ALLOWED_TYPES = {'ingredient', 'ingredient_function'}
ALLOWED_KEYS = {'ingredient_list', 'ingredients_unmatched', 'ingredient_status', 'ingredients_source_hash'}


def guard(what, lines):
    """Refuse to send anything outside the allowed writes."""
    for l in lines:
        if what == 'products':
            assert set(l) == {'metafields'}
            for m in l['metafields']:
                assert m['namespace'] == 'beauty' and m['key'] in ALLOWED_KEYS, m
                assert m['ownerId'].startswith('gid://shopify/Product/'), m
        else:
            assert l['handle']['type'] in ALLOWED_TYPES, l['handle']


def refresh_ids():
    q = ('query($type: String!, $cursor: String) { metaobjects(type: $type, first: 250, after: $cursor) '
         '{ nodes { id handle } pageInfo { hasNextPage endCursor } } }')
    rows = []
    for t in sorted(ALLOWED_TYPES):
        for n in paginate(q, ['metaobjects'], {'type': t}):
            rows.append((t, n['handle'], n['id']))
    with open(os.path.join(HERE, 'shopify_ids.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['type', 'handle', 'id'])
        w.writerows(rows)
    print('shopify_ids.tsv: %d ingredient_function, %d ingredient' % (
        sum(1 for r in rows if r[0] == 'ingredient_function'), sum(1 for r in rows if r[0] == 'ingredient')))


def run_bulk(name, lines, mutation):
    path = os.path.join(OUT, name + '.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for l in lines:
            f.write(json.dumps(l, ensure_ascii=False) + '\n')
    print('%s: %d lines, %d bytes' % (path, len(lines), os.path.getsize(path)))
    d = gql('mutation($input: [StagedUploadInput!]!) { stagedUploadsCreate(input: $input) { stagedTargets '
            '{ url parameters { name value } } userErrors { field message } } }',
            {'input': [{'resource': 'BULK_MUTATION_VARIABLES', 'filename': name + '.jsonl',
                        'mimeType': 'text/jsonl', 'httpMethod': 'POST'}]})['stagedUploadsCreate']
    if d['userErrors']:
        sys.exit('stagedUploadsCreate: %s' % d['userErrors'])
    t = d['stagedTargets'][0]
    with open(path, 'rb') as fh:
        r = requests.post(t['url'], data=[(p['name'], p['value']) for p in t['parameters']],
                          files={'file': (name + '.jsonl', fh, 'text/jsonl')}, timeout=600)
    if r.status_code not in (200, 201, 204):
        sys.exit('upload failed: HTTP %d %s' % (r.status_code, r.text[:400]))
    key = [p['value'] for p in t['parameters'] if p['name'] == 'key'][0]
    d = gql('mutation($m: String!, $p: String!) { bulkOperationRunMutation(mutation: $m, stagedUploadPath: $p) '
            '{ bulkOperation { id status } userErrors { field message code } } }',
            {'m': mutation, 'p': key})['bulkOperationRunMutation']
    if d['userErrors']:
        sys.exit('bulkOperationRunMutation: %s' % d['userErrors'])
    op = d['bulkOperation']['id']
    print('bulk operation', op)
    q = ('query($id: ID!) { node(id: $id) { ... on BulkOperation { id status errorCode objectCount '
         'rootObjectCount url partialDataUrl createdAt completedAt } } }')
    while True:
        time.sleep(4)
        n = gql(q, {'id': op})['node']
        if n['status'] not in ('CREATED', 'RUNNING'):
            break
        sys.stderr.write('  %s %s\n' % (n['status'], n['objectCount']))
    print('finished:', {k: n[k] for k in ('status', 'errorCode', 'objectCount', 'rootObjectCount')})
    url = n['url'] or n['partialDataUrl']
    res_path = os.path.join(OUT, name + '_result.jsonl')
    results = []
    if url:
        r = requests.get(url, timeout=600)
        r.raise_for_status()
        with open(res_path, 'wb') as f:
            f.write(r.content)
        results = [json.loads(x) for x in r.content.decode('utf-8').splitlines() if x.strip()]
    root = 'metafieldsSet' if 'metafieldsSet' in mutation else 'metaobjectUpsert'
    seen, failed = set(), []
    for x in results:
        ln = x.get('__lineNumber')
        seen.add(ln)
        payload = (x.get('data') or {}).get(root)
        errs = (x.get('errors') or []) + ((payload or {}).get('userErrors') or [])
        if errs or payload is None:
            failed.append({'line': ln, 'input': lines[ln] if isinstance(ln, int) and ln < len(lines) else None,
                           'errors': errs or 'no payload'})
    missing = [i for i in range(len(lines)) if i not in seen]
    summary = {'stage': name, 'bulk_operation': op, 'status': n['status'], 'error_code': n['errorCode'],
               'input_lines': len(lines), 'result_lines': len(results), 'lines_with_errors': len(failed),
               'lines_without_result': len(missing), 'created_at': n['createdAt'], 'completed_at': n['completedAt']}
    json.dump(summary, open(os.path.join(OUT, name + '_summary.json'), 'w'), indent=1)
    json.dump({'failed': failed, 'missing_lines': missing},
              open(os.path.join(OUT, name + '_errors.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1))
    for x in failed[:10]:
        print('ERROR line %s: %s' % (x['line'], json.dumps(x['errors'], ensure_ascii=False)[:400]))
    return n['status'] == 'COMPLETED' and not failed and not missing


def main():
    what = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    if what == 'ids':
        return refresh_ids()
    sample = json.load(open(os.path.join(HERE, 'sample.json'))) if '--sample' in sys.argv else None
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else None
    lines, mutation = B.build(what, sample, only)
    guard(what, lines)
    name = what + ('_sample' if sample else '') + ('_only' if only else '')
    ok = run_bulk(name, lines, mutation)
    if what != 'products':
        refresh_ids()
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
