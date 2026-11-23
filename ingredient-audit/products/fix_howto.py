#!/usr/bin/env python3
"""Fix the "How to use" text of the products found by audit_howto.py (each case read by hand).

    python3 fix_howto.py EXPORT_DIR OUT_DIR [--write]

Without --write: writes OUT_DIR/howto_backup.jsonl and OUT_DIR/howto_plan.jsonl and prints the new texts.
With --write: also sends them with the Admin API (normalized/load/shopify_api.py): productUpdate(descriptionHtml)
and custom.how_to_use. Same layout rules as fix_misplaced.py: warnings go into a "Caution" block just before
"How to use" (so they stay in the About text), directions stay under "How to use", nothing else changes.
"""
import argparse, glob, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'normalized', 'load'))
import find_misplaced as F  # noqa: E402

HOW = '<p><strong>How to use</strong></p>'
ING = '<p><strong>Ingredients</strong></p>'
CAUTION = '<p><strong>Caution</strong></p>'

# Split the How to use text at the first match: before -> directions, from the match on -> Caution.
SPLIT = {
    'cosrx-the-blue-peptide-bakuchiol-plump-bounce-cream-50ml': r'\*Cautions\*',
    'dear-klairs-freshly-juiced-vitamin-essence-toner-180-ml': r'\* Caution \*',
    'celimax-the-vita-a-retinal-shot-tightening-dual-cream-50ml': r'1\) For external use only',
    'cosrx-one-step-original-blemish-pore-clear-pad-100ea': r'\*Cautions\*',
    'skin1004-madagascar-centella-azelaic-acid-10-ampoule-30ml': r'\[Precautions For Use\]',
    'nature-republic-super-aqua-max-combination-watery-cream-80ml': r'CAUTIONS:',
    'skin1004-madagascar-centella-tone-brightening-travel-kit': r'\[Precautions For Use\]',
    'skin1004-madagascar-centella-hyalu-teca-firming-cream-50ml': r'\[Precautions For Use\]',
    'skin1004-madagascar-centella-hyalu-teca-glass-skin-milk-210ml': r'\[Precautions For Use\]',
    'skin1004-madagascar-centella-hyalu-teca-plumping-ampoule-50ml': r'\[Precautions For Use\]',
}
# Replace the whole How to use text (paragraph HTML), and optionally move paragraphs elsewhere.
P = lambda *lines: '<p>' + '<br>'.join(html.escape(x, quote=False) for x in lines) + '</p>'
REPLACE = {
    # the supplier text lost its first step ("absorb. 2. Use in AM and PM.")
    'mary-may-tranexamic-acid-glutathione-eye-cream-30g':
        P('Take a small amount and gently pat it around the eye area until absorbed. Use in the morning and evening.'),
    # the supplier text repeated the marketing copy; directions of this leave-on sleeping mask
    'sulwhasoo-overnight-vitalizing-mask-120ml':
        P('As the last step of your evening skincare routine, apply an even layer over the face. Leave on overnight and rinse off in the morning.'),
    'aestura-atobarrier-365-foaming-cleanser-150ml':
        P('1. Pump an appropriate amount and gently massage over wet skin.', '2. Rinse thoroughly with lukewarm water and pat dry.'),
    'aestura-atobarrier-365-cleansing-milk-200ml':
        P('1. Take an appropriate amount onto dry hands and gently massage over dry skin to dissolve makeup and impurities.',
          '2. Add a little lukewarm water and continue massaging to emulsify. Rinse thoroughly with lukewarm water, leaving skin soft and clean.'),
    # the supplier text described the pad; directions as on the matching 1025 Dokdo Toner
    'roundlab-1025-dokdo-pad-70ea':
        P('After cleansing, take out a pad and gently wipe the face along the skin texture.'),
    # the supplier text was only a storage note (moved to Caution); directions as on The Retinol 0.1 Cream
    'cosrx-the-retinol-0-3-cream-20ml':
        (P('Start small and slow: at night, after essence or serum, apply a small amount to areas of concern (under the eyes, around the mouth, forehead, neck).',
           'Weeks 1-2: use every other night. From week 3: you may use it every night and spread it over the entire face.',
           'Increase frequency and areas gradually, as your skin tolerates it.'),
         P('Keep refrigerated (3-10 C). Use soon after purchase and store upright in the refrigerator once opened.')),
    'purito-oat-in-gentle-exfoliating-face-cleanser-150ml':
        P('Lather the product and massage gently onto your face. Rinse thoroughly with lukewarm water.'),
}
# Paragraph moves inside How to use: (handle, paragraph index, target) target: 'caution' | 'about' | 'drop'
MOVES = {
    'laneige-radian-c-suncream-50mlspf50': [(0, 'caution')],
    'hera-age-away-aesthetic-bx-emulsion-120ml': [(1, 'caution'), (2, 'caution')],
    'rovectin-aqua-hyaluronic-soothing-cream-60ml': [(0, 'about')],
    # 1: the same list is under Full Ingredients; 2-3: a Key Ingredients block that belongs to the About text
    'haruharuwonder-black-rice-facial-oil-2size': [(1, 'drop'), (2, 'about'), (3, 'about')],
}
# Remove a sentence from the directions and put it in Caution
SENTENCE = {
    'belif-aqua-bomb-vita-water-cream-50-ml': r'Precautions: For external use only\. Avoid contact with eyes\. ',
}


def paras(seg):
    return [p for p in re.findall(r'<p\b.*?</p>', seg, re.S) if F.plain(p)]


def rebuild(body, how_paras, caution_paras, about_extra):
    before, rest = body.rsplit(HOW, 1)
    after = ING + rest.split(ING, 1)[1] if ING in rest else ''
    if about_extra:
        before = before + ''.join(about_extra)
    if caution_paras:
        if CAUTION in before:
            before = before + ''.join(caution_paras)          # already a Caution block right before How to use
        else:
            before = before + CAUTION + ''.join(caution_paras)
    return before + HOW + ''.join(how_paras) + after


def fix(handle, body):
    seg = body.rsplit(HOW, 1)[1].split(ING, 1)[0]
    ps = paras(seg)
    if handle in REPLACE:
        r = REPLACE[handle]
        if isinstance(r, tuple):
            return rebuild(body, [r[0]], [r[1]], [])
        return rebuild(body, [r], [], [])
    if handle in SPLIT:
        text = '\n'.join(F.plain(p) for p in ps)
        m = re.search(SPLIT[handle], text)
        d, c = text[:m.start()].strip().strip('"').strip(), text[m.start():].strip().strip('"').strip()
        c = re.sub(r'^\W*(\[?precautions for use\]?|\*?\s*cautions?\s*\*?|cautions?:)\W*', '', c, flags=re.I).strip()
        return rebuild(body, [P(*[l for l in d.split('\n') if l.strip()])], [P(*[l for l in c.split('\n') if l.strip()])], [])
    if handle in MOVES:
        keep, cau, about = [], [], []
        mv = dict(MOVES[handle])
        for i, p in enumerate(ps):
            t = mv.get(i)
            if t == 'caution': cau.append(p)
            elif t == 'about': about.append(p)
            elif t == 'drop': pass
            else: keep.append(p)
        return rebuild(body, keep, cau, about)
    if handle in SENTENCE:
        text = ' '.join(F.plain(p) for p in ps)
        m = re.search(SENTENCE[handle], text)
        return rebuild(body, [P(text[:m.start()] + text[m.end():])], [P(m.group(0).replace('Precautions: ', '').strip())], [])
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('export_dir'); ap.add_argument('out_dir'); ap.add_argument('--write', action='store_true'); ap.add_argument('--only')
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    prods = {p['handle']: p for f in glob.glob(os.path.join(a.export_dir, 'all_*.json')) for p in json.load(open(f))['products']}
    handles = [h for h in (list(SPLIT) + list(REPLACE) + list(MOVES) + list(SENTENCE)) if not a.only or h in a.only.split(',')]
    plan = []
    with open(os.path.join(a.out_dir, 'howto_backup.jsonl'), 'w') as bk:
        for h in handles:
            p = prods[h]
            new = fix(h, p['body_html'])
            how = '\n'.join(F.plain(x) for x in paras(new.rsplit(HOW, 1)[1].split(ING, 1)[0]))
            bk.write(json.dumps({'id': 'gid://shopify/Product/%d' % p['id'], 'handle': h, 'descriptionHtml': p['body_html']}, ensure_ascii=False) + '\n')
            plan.append({'id': 'gid://shopify/Product/%d' % p['id'], 'handle': h, 'descriptionHtml': new, 'how': how})
            print('\n#', h, '\n  HOW:', how[:220].replace('\n', ' / '))
            cpart = new.rsplit(HOW, 1)[0].split(CAUTION)[-1] if CAUTION in new else ''
            if cpart: print('  CAUTION:', F.plain(cpart)[:140].replace('\n', ' / '))
    with open(os.path.join(a.out_dir, 'howto_plan.jsonl'), 'w') as f:
        for r in plan:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    if not a.write:
        print('\ndry run: nothing written (add --write)'); return
    from shopify_api import gql
    errs = 0
    for r in plan:
        d = gql('mutation($p: ProductUpdateInput!, $m: [MetafieldsSetInput!]!) { u: productUpdate(product: $p) { userErrors { message } } '
                's: metafieldsSet(metafields: $m) { userErrors { message } } }',
                {'p': {'id': r['id'], 'descriptionHtml': r['descriptionHtml']},
                 'm': [{'ownerId': r['id'], 'namespace': 'custom', 'key': 'how_to_use', 'type': 'multi_line_text_field', 'value': r['how']}]})
        e = d['u']['userErrors'] + d['s']['userErrors']
        if e: errs += 1; print('ERROR', r['handle'], e)
    print('written: %d products, errors: %d' % (len(plan), errs))


if __name__ == '__main__':
    main()
