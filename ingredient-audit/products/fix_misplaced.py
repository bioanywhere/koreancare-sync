#!/usr/bin/env python3
"""Repair supplier descriptions whose blocks sit under the wrong headings (found by find_misplaced.py, each case read
by hand), and work out the ingredient metafields the sync would write for the repaired text.

    python3 fix_misplaced.py ADMIN_JSON OUT_DIR

ADMIN_JSON: {"data": {"nodes": [{handle, descriptionHtml, ci {value}, ch {value}, ...}]}} for the products in FIXES,
read through the Admin API just before the repair (so the edit applies to the text as it is now). OUT_DIR receives:
  backup.jsonl         the description and custom.* values before the repair (to undo: write them back)
  plan.jsonl           per product: new descriptionHtml, custom.ingredients / custom.how_to_use, ingredient metafields
Nothing is written to Shopify here; the plan is sent with the Shopify connector (the direct token is broken).

Rules of the repair (blocks/bp-product-info.liquid and snippets/bp-how-to-use.liquid read the description as
About = before "How to use", How to use = up to "Ingredients", Ingredients = after it):
  - directions go under How to use; a How to use block with no directions is removed, so no warning text is shown
    as directions
  - warnings go into a "Caution" block placed just before How to use, so they stay visible in the About text
  - the INCI list goes under Ingredients and into custom.ingredients (the sync reads custom.ingredients first)
  - text from another shop's web page pasted into a block is removed
  - everything else is kept word for word, in its original order
"""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AUDIT, 'sync'))
import find_misplaced as F  # noqa: E402

# handle -> operations, applied in order. Paragraph addresses are (heading, index) in the CURRENT description.
#   ('to', heading, i, target)          move the paragraph to target (created if missing)
#   ('drop', heading, i)                 remove the paragraph
#   ('split', heading, i, marker, tgt)   cut the paragraph at marker; the rest (marker removed) goes to tgt
#   ('copy', heading, i, regex, tgt)     copy the sentence matching regex to tgt (the original stays)
#   ('h2',)                              turn <h2>X</h2> headings into the supplier's <p><strong>X</strong></p>
CAUTION_FROM_HOW = [('to', 'How to use', 0, 'Caution')]
FIXES = {
    'abib-heartleaf-calming-toner-skin-booster-200ml': [('to', 'Description', 2, 'Ingredients'),
                                                        ('to', 'How to use', 0, 'Caution'),
                                                        ('to', 'Key Selling Points', 0, 'How to use')],
    'thesaem-cell-renew-bio-eye-cream-30ml': [('to', 'How to use', 0, 'Ingredients')],
    'thesaem-iceland-aqua-gel-cream-60ml': [('to', 'How to use', 0, 'Ingredients'),
                                            ('copy', 'Description', 0, r'Apply a moderate amount[^.]*\.', 'How to use')],
    'cosrx-full-fit-propolis-honey-overnight-mask-60ml': [('h2',)],
    'blithe-patting-splash-mask-soothing-healing-green-tea-150ml': [('to', 'How to use', 0, 'Ingredients'),
                                                                    ('drop', 'Full Ingredients', 0), ('drop', 'Full Ingredients', 1),
                                                                    ('drop', 'Full Ingredients', 2), ('drop', 'Full Ingredients', 3)],
    'unleashia-luv-hug-velvet-tint-3-4g-6-colors': [('to', 'Details', 0, 'Ingredients')],
    'abib-acne-foam-cleanser-heartleaf-foam-150ml': CAUTION_FROM_HOW,
    'abib-collagen-gel-mask-heartleaf-jelly-35g-1ea': CAUTION_FROM_HOW,
    'abib-collagen-gel-mask-sedum-jelly-35g-1ea': CAUTION_FROM_HOW,
    'abib-collagen-gel-mask-jericho-rose-jelly-35g-1ea': CAUTION_FROM_HOW,
    'aestura-atobarrier-365-hydro-soothing-cream-60ml': CAUTION_FROM_HOW,
    'abib-collagen-eye-patch-jericho-rose-jelly-90g-60ea': CAUTION_FROM_HOW,
    'abib-sedum-hyaluron-pad-hydrating-touch-220ml-80-pads': [('to', 'How to use', 0, 'Caution'),
                                                              ('to', 'Key Selling Points', 0, 'How to use')],
    'etudehouse-oh-my-line-01-black': [('split', 'How to use', 0, 'Caution ', 'Caution')],
    'etudehouse-oh-my-line-02-gray': [('split', 'How to use', 0, 'Caution ', 'Caution')],
    'etudehouse-oh-my-line-03-brown': [('split', 'How to use', 0, 'Caution ', 'Caution')],
    'hera-brow-designer-auto-pencil-41-4mm-no-77-grey': [('to', 'How to use', 1, 'Caution')],
}
KEEP_EMPTY = {'ingredients', 'full ingredients'}
# products whose ingredient text itself was misplaced: only these get a new custom.ingredients
ING_FIX = {'abib-heartleaf-calming-toner-skin-booster-200ml', 'thesaem-cell-renew-bio-eye-cream-30ml',
           'thesaem-iceland-aqua-gel-cream-60ml', 'blithe-patting-splash-mask-soothing-healing-green-tea-150ml',
           'unleashia-luv-hug-velvet-tint-3-4g-6-colors'}


def repair(body, ops):
    if ops == [('h2',)]:
        canon = {'how to use': 'How to use', 'ingredients': 'Ingredients', 'description': 'Description', 'details': 'Details'}
        body = re.sub(r'<h2>\s*([^<]{1,40}?)\s*</h2>',
                      lambda m: '<p><strong>%s</strong></p>' % canon.get(m.group(1).strip().lower(), m.group(1).strip()), body)
        return body
    bl = [[h, list(ps)] for h, ps in F.blocks(body)]
    find = lambda name: next((b for b in bl if b[0].lower() == name.lower()), None)
    orig = {(h.lower(), i): p for h, ps in bl for i, p in enumerate(ps)}   # addresses refer to the original text
    gone, adds = set(), []
    for op in ops:
        if op[0] == 'to':
            p = orig[(op[1].lower(), op[2])]; gone.add(id(p)); adds.append((op[3], p))
        elif op[0] == 'drop':
            gone.add(id(orig[(op[1].lower(), op[2])]))
        elif op[0] == 'split':
            p = orig[(op[1].lower(), op[2])]
            t = F.plain(p); k = t.index(op[3])
            head, rest = t[:k].strip(), t[k + len(op[3]):].strip()
            esc = lambda s: '<p>%s</p>' % html.escape(s, quote=False)
            gone.add(id(p)); adds.append(('@' + op[1] + '#first', esc(head))); adds.append((op[4], esc(rest)))
        elif op[0] == 'copy':
            m = re.search(op[3], F.plain(orig[(op[1].lower(), op[2])]))
            adds.append((op[4], '<p>%s</p>' % html.escape(m.group(0).strip(), quote=False)))
    for b in bl:
        b[1] = [p for p in b[1] if id(p) not in gone]
    for tgt, p in adds:
        if tgt.startswith('@'):
            name = tgt[1:].split('#')[0]
            find(name)[1].insert(0, p)
            continue
        b = find(tgt)
        if b is None:
            names = [x[0].lower() for x in bl]
            if tgt == 'Caution':                      # just before How to use (part of the About text)
                i = names.index('how to use') if 'how to use' in names else (names.index('ingredients') if 'ingredients' in names else len(bl))
            elif tgt == 'How to use':                 # before Ingredients
                i = names.index('ingredients') if 'ingredients' in names else len(bl)
            else:                                     # Ingredients: at the end, before Full Ingredients
                i = names.index('full ingredients') if 'full ingredients' in names else len(bl)
            b = [tgt, []]; bl.insert(i, b)
        b[1].append(p)
    # Caution must sit before How to use
    names = [x[0].lower() for x in bl]
    if 'caution' in names and 'how to use' in names and names.index('caution') > names.index('how to use'):
        c = bl.pop(names.index('caution')); bl.insert([x[0].lower() for x in bl].index('how to use'), c)
    out = ''
    for h, ps in bl:
        if not ps and h.lower() not in KEEP_EMPTY:
            continue
        out += ('<p><strong>%s</strong></p>' % html.escape(h, quote=False) if h else '') + ''.join(ps)
    return out


def section_plain(body, name):
    return '\n\n'.join(F.plain(p) for h, ps in F.blocks(body) if h.lower() == name.lower() for p in ps)


def main():
    admin, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    nodes = {n['handle']: n for n in json.load(open(admin))['data']['nodes']}
    import sync as SY  # the sync's own parser and matcher
    rules = SY.Rules()
    ids = {}
    for path in (os.path.join(AUDIT, 'normalized', 'load', 'shopify_ids.tsv'), os.path.join(AUDIT, 'sync', 'new_ingredients.tsv')):
        for line in open(path, encoding='utf-8').read().splitlines()[1:]:
            c = line.split('\t')
            if path.endswith('shopify_ids.tsv') and c[0] == 'ingredient':
                ids[c[1]] = c[2]
            elif path.endswith('new_ingredients.tsv') and c[1] == 'ingredient':
                ids[c[2]] = c[3]
    with open(os.path.join(out_dir, 'backup.jsonl'), 'w') as bk, open(os.path.join(out_dir, 'plan.jsonl'), 'w') as pl:
        for h, ops in FIXES.items():
            n = nodes[h]
            old = n['descriptionHtml']
            new = repair(old, ops)
            ci_old, ch_old = (n.get('ci') or {}).get('value'), (n.get('ch') or {}).get('value')
            ing = section_plain(new, 'Ingredients') or section_plain(new, 'Full Ingredients')
            how = section_plain(new, 'How to use')
            ci_new = ('Full Ingredients\n\n' + ing) if (ing and h in ING_FIX) else ci_old
            node = {'ci': {'value': ci_new or ''}, 'descriptionHtml': new, 'tags': n.get('tags') or []}
            c = rules.compute(node)
            missing = [x for x in c['handles'] if x not in ids]
            bk.write(json.dumps({'id': n['id'], 'handle': h, 'descriptionHtml': old, 'custom.ingredients': ci_old,
                                 'custom.how_to_use': ch_old}, ensure_ascii=False) + '\n')
            pl.write(json.dumps({'id': n['id'], 'handle': h, 'descriptionHtml': new, 'custom.ingredients': ci_new,
                                 'custom.how_to_use': how or None, 'status': c['status'],
                                 'ingredient_list': [ids[x] for x in c['handles'] if x in ids], 'handles': c['handles'],
                                 'unmatched': c['unmatched'], 'hash': c['hash'], 'missing_records': missing},
                                ensure_ascii=False) + '\n')
            print('%-58s %-8s linked %3d unmatched %2d new-records %d | how: %s' % (
                h[:58], c['status'], len(c['handles']), len(c['unmatched']), len(missing), (how[:60] or '(none)').replace('\n', ' ')))


if __name__ == '__main__':
    main()
