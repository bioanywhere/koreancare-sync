#!/usr/bin/env python3
"""Step 7B: build the data file behind /pages/ingredients-a-z.

Usage:  python3 build_index.py            # read all ACTIVE ingredient entries from Shopify, write the files below
        python3 build_index.py --offline   # only re-cut the upload chunks from the existing JSON (no network)
        python3 build_index.py --offline --limit 28000   # smaller chunks

Writes  bp-ingredients-index.json   the theme asset (assets/bp-ingredients-index.json)
        chunks/part-NN.sh           the same file cut into shell scripts of at most 60,000 characters,
                                    for writing it into the theme with the theme tool (see README.md)

File format (one entry per line, sorted by name, so diffs stay readable):
  {"count": N, "described": D, "items": [ ["Name"], ["Name", "handle"], ["Name", "", 1], ["Name", "handle", 1], ["Name", "", 0, 12], ... ]}
  - handle is left out (or "") when it equals the name in lower case with every run of non-letters/digits turned into "-"
    (the page script rebuilds it the same way); this keeps the file small.
  - a third element 1 marks an entry that has a description (0 when there is none but a fourth element follows).
  - a fourth element is the number of products that contain the ingredient (the record's product_count, filled by
    ../products/build_ingredient_products.py; run that first). Left out when it is 0 or not set.
Read-only towards Shopify; safe to re-run.
"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))
OUT = os.path.join(HERE, 'bp-ingredients-index.json')
CHUNKS = os.path.join(HERE, 'chunks')
ASSET = 'assets/bp-ingredients-index.json'
LIMIT = 60000      # the theme tool accepts at most 65,536 characters per call; --limit N cuts smaller chunks
for _i, _a in enumerate(sys.argv):
    if _a == '--limit': LIMIT = int(sys.argv[_i + 1])

READ = '''query($cursor: String) { metaobjects(type: "ingredient", first: 250, after: $cursor) {
  nodes { handle capabilities { publishable { status } } name: field(key: "name") { value }
          description: field(key: "description") { value } product_count: field(key: "product_count") { value } }
  pageInfo { hasNextPage endCursor } } }'''


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


def build():
    from shopify_api import paginate
    items = []; skipped = 0
    for n in paginate(READ, ['metaobjects']):
        if n['capabilities']['publishable']['status'] != 'ACTIVE':
            skipped += 1; continue
        name = ' '.join(((n['name'] or {}).get('value') or n['handle']).split())
        described = bool(((n['description'] or {}).get('value') or '').strip())
        products = int(((n.get('product_count') or {}).get('value') or 0))
        row = [name]
        if slug(name) != n['handle'] or described or products: row.append('' if slug(name) == n['handle'] else n['handle'])
        if described or products: row.append(1 if described else 0)
        if products: row.append(products)
        items.append(row)
    items.sort(key=lambda r: (r[0].lower(), r[0]))
    lines = ['{"count":%d,"described":%d,"items":[' % (len(items), sum(1 for r in items if len(r) > 2 and r[2] == 1))]
    lines += [json.dumps(r, ensure_ascii=False, separators=(',', ':')) + (',' if i < len(items) - 1 else '') for i, r in enumerate(items)]
    lines.append(']}')
    with open(OUT, 'w', encoding='utf-8') as f: f.write('\n'.join(lines) + '\n')
    print('%d active entries (%d with a description), %d not active and left out' % (len(items), sum(1 for r in items if len(r) > 2 and r[2] == 1), skipped))


def chunk():
    data = json.load(open(OUT, encoding='utf-8'))
    assert data['count'] == len(data['items'])
    lines = open(OUT, encoding='utf-8').read().split('\n')
    if lines[-1] == '': lines.pop()
    assert not any(l.strip() == 'BPEOF' for l in lines)
    os.makedirs(CHUNKS, exist_ok=True)
    for old in glob.glob(os.path.join(CHUNKS, 'part-*.sh')): os.remove(old)
    parts = []; cur = []; size = 0
    for l in lines:
        if cur and size + len(l) + 1 > LIMIT - 200:
            parts.append(cur); cur = []; size = 0
        cur.append(l); size += len(l) + 1
    parts.append(cur)
    for i, p in enumerate(parts):
        body = "cat %s %s <<'BPEOF'\n%s\nBPEOF\n" % ('>' if i == 0 else '>>', ASSET, '\n'.join(p))
        if i == len(parts) - 1:
            body += "jq -r '\"entries: \\(.items | length), count field: \\(.count), described: \\(.described)\"' %s\n" % ASSET
        assert len(body) <= LIMIT
        open(os.path.join(CHUNKS, 'part-%02d.sh' % (i + 1)), 'w', encoding='utf-8').write(body)
    print('%s: %d bytes, %d entries, %d upload chunks' % (os.path.basename(OUT), os.path.getsize(OUT), data['count'], len(parts)))


if __name__ == '__main__':
    if '--offline' not in sys.argv: build()
    chunk()
