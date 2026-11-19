#!/usr/bin/env python3
"""Read-only dump of all ingredient records (all fields) to a JSONL file. Usage: python3 dump.py OUTFILE"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))
from shopify_api import paginate
Q = '''query($cursor: String) { metaobjects(type: "ingredient", first: 250, after: $cursor) {
  nodes { id handle updatedAt capabilities { publishable { status } } fields { key value } }
  pageInfo { hasNextPage endCursor } } }'''
def dump():
    out = []
    for n in paginate(Q, ['metaobjects']):
        out.append({'id': n['id'], 'handle': n['handle'], 'status': n['capabilities']['publishable']['status'],
                    'fields': {f['key']: f['value'] for f in n['fields']}})
    return out
if __name__ == '__main__':
    rows = dump()
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(rows), 'records')
