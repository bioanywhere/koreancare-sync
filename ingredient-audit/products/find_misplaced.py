#!/usr/bin/env python3
"""Find products whose supplier description has its blocks under the wrong headings, and plan the repair.

    python3 find_misplaced.py EXPORT_DIR [--out misplaced_plan.jsonl]

EXPORT_DIR holds the storefront export pages all_*.json (/products.json?limit=250&page=N: id, handle, title, tags,
body_html). The supplier writes each description as headed blocks: <p><strong>Details</strong></p>,
<p><strong>Description</strong></p>, <p><strong>Key Selling Points</strong></p>, <p><strong>How to use</strong></p>,
<p><strong>Ingredients</strong></p>, <p><strong>Full Ingredients</strong></p>. In some products the content is shifted
by one block (example: abib-heartleaf-calming-toner-skin-booster-200ml): the INCI list sits under Description, the
directions under Key Selling Points, the cautions under How to use and Ingredients is empty. The page then shows the
cautions as "How to use" and the ingredient sync (sync/sync.py) finds no ingredient text, so the product stays
"missing".

Every paragraph is classified on its own content:
  inci     the step-3 parser (normalized/normalize.py) reads it as an ingredient list: at least 5 recognised
           ingredients and most comma-separated items recognised
  caution  warning wording (stop using, keep out of reach, consult a doctor, ...) and no directions
  usage    directions (apply, after cleansing, massage, pat, rinse, ...) and no warning wording
The plan rebuilds the description in the supplier's own heading order, moving only paragraphs that are clearly in the
wrong place: usage under How to use, the INCI list under Ingredients, cautions into a new "Caution" block (after How
to use, so blocks/bp-product-info.liquid and the How to use section, which read How to use up to Ingredients, show
directions only). Everything else stays where it was, word for word.
"""
import argparse, glob, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'normalized'))
import normalize as N  # noqa: E402

HEAD = re.compile(r'<p>\s*<strong>\s*([^<]{1,40}?)\s*</strong>\s*</p>', re.I)
CAUTION = re.compile(r"stop us(e|ing)|discontinue|keep (it )?out of (the )?reach|consult (a|your|with)|precaution|caution|"
                     r"avoid (contact|direct sunlight|use)|do not (use|apply|swallow)|expo ?sed to direct sunlight|"
                     r"handling and storage|keep away from|wounds|redness, swelling|for external use", re.I)
USAGE = re.compile(r"\bappl(y|ied|ication)\b|after (cleansing|washing|toner|toning)|\bmassage|\bpat\b|patting|\bspread|"
                   r"\brinse|\bdispense|\bpump|take an? (appropriate|adequate|small|proper)|\bsmooth (over|onto)|"
                   r"\bsoak|\bplace (the|a|on)|\bwet (face|hair|skin)|\blather|\bleave (on|it)|\bremove (after|the)|"
                   r"\bshake (well|before)|\bdab\b|\bswipe|\bwipe|\bgently\b|\bspray|\bblend", re.I)


def plain(h):
    t = re.sub(r'(?i)<br\s*/?>', '\n', h)
    t = html.unescape(re.sub(r'<[^>]+>', '', t)).replace('\xa0', ' ')
    return re.sub(r'[ \t]+', ' ', t).strip()


def blocks(body):
    """-> [(heading or '', [paragraph html, ...])] in order. Paragraph = one <p>...</p> (or loose text)."""
    out, pos, head = [], 0, ''
    for m in HEAD.finditer(body):
        out.append((head, body[pos:m.start()]))
        head, pos = m.group(1).strip(), m.end()
    out.append((head, body[pos:]))
    res = []
    for h, chunk in out:
        paras = [p for p in re.findall(r'<p\b.*?</p>|[^<]+(?=<p\b|$)', chunk, re.S) if plain(p)]
        res.append((h, paras))
    return res


def is_inci(text):
    if text.count(',') < 5:
        return False
    items, flags = N.parse_product(text, [])
    ok = sum(1 for it in items if it[0] in ('ing', 'dup'))
    total = sum(1 for it in items if it[0] in ('ing', 'dup', 'unm'))
    return ok >= 5 and total and ok / total >= 0.6


def kind(text):
    if is_inci(text):
        return 'inci'
    c, u = bool(CAUTION.search(text)), bool(USAGE.search(text))
    if c and not u:
        return 'caution'
    if c and u and len(CAUTION.findall(text)) >= 2 and re.match(r'\s*(1\.\s*)?(stop|do not|discontinue|keep|avoid|caution|precaution)', text, re.I):
        return 'caution'
    if u and not c:
        return 'usage'
    return 'other'


def plan(p):
    body = p.get('body_html') or ''
    bl = blocks(body)
    heads = [h.lower() for h, _ in bl]
    if 'how to use' not in heads and 'ingredients' not in heads:
        return None
    tagged = [(h, [(para, kind(plain(para))) for para in paras]) for h, paras in bl]
    sec = lambda name: [x for h, ps in tagged if h.lower() == name for x in ps]
    how, ing = sec('how to use'), sec('ingredients') + sec('full ingredients')
    has_ing_here = any(k == 'inci' for _, k in ing)
    inci_elsewhere = [(h, para) for h, ps in tagged if h.lower() not in ('ingredients', 'full ingredients') for para, k in ps if k == 'inci']
    how_caution = [para for para, k in how if k == 'caution']
    how_usage = [para for para, k in how if k == 'usage']
    usage_elsewhere = [(h, para) for h, ps in tagged if h.lower() not in ('how to use',) for para, k in ps if k == 'usage']
    problems = []
    if inci_elsewhere and not has_ing_here:
        problems.append('ingredients_misplaced')
    if how_caution and not how_usage:
        problems.append('how_to_is_caution' + ('' if usage_elsewhere else '_no_usage_found'))
    if not problems:
        return None
    # rebuild: same order of headings; move inci -> Ingredients, usage -> How to use (only when How to use has none),
    # cautions out of How to use -> new Caution block right after How to use
    move_inci = 'ingredients_misplaced' in problems
    move_usage = how_caution and not how_usage and usage_elsewhere
    moved_usage = {para for _, para in usage_elsewhere} if move_usage else set()
    moved_inci = {para for _, para in inci_elsewhere} if move_inci else set()
    out, caution_paras = [], []
    for h, ps in tagged:
        keep = []
        for para, k in ps:
            if para in moved_usage or para in moved_inci:
                continue
            if h.lower() == 'how to use' and k == 'caution' and (move_usage or not how_usage):
                caution_paras.append(para)
                continue
            keep.append(para)
        out.append([h, keep])
    hl = [h.lower() for h, _ in out]
    def ensure(name, after=None):
        if name.lower() in hl:
            return hl.index(name.lower())
        i = (hl.index(after.lower()) + 1) if after and after.lower() in hl else len(out)
        out.insert(i, [name, []]); hl.insert(i, name.lower())
        return i
    if moved_usage:
        i = ensure('How to use', 'Key Selling Points')
        out[i][1] = [p_ for _, p_ in usage_elsewhere] + out[i][1]
    if caution_paras:
        i = ensure('Caution', 'How to use')
        out[i][1] = caution_paras + out[i][1]
        # keep Caution directly after How to use
        j = hl.index('how to use')
        if i != j + 1:
            blk = out.pop(i); hl.pop(i); out.insert(j + 1, blk); hl.insert(j + 1, 'caution')
    if moved_inci:
        i = ensure('Ingredients')
        out[i][1] = out[i][1] + [p_ for _, p_ in inci_elsewhere]
    new = ''.join(('<p><strong>%s</strong></p>' % html.escape(h, quote=False) if h else '') + ''.join(ps) for h, ps in out)
    inci_text = '\n\n'.join(plain(p_) for _, p_ in inci_elsewhere) if move_inci else ''
    return dict(id='gid://shopify/Product/%d' % p['id'], handle=p['handle'], title=p['title'], problems=problems,
                usage=[plain(x) for _, x in usage_elsewhere] if move_usage else [], caution=[plain(x) for x in caution_paras],
                inci=inci_text, old_html=body, new_html=new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('export_dir'); ap.add_argument('--out', default=os.path.join(HERE, 'misplaced_plan.jsonl'))
    a = ap.parse_args()
    N.REF.load()
    prods = {}
    for f in glob.glob(os.path.join(a.export_dir, 'all_*.json')):
        for p in json.load(open(f))['products']:
            prods[p['id']] = p
    rows = [r for r in (plan(p) for p in prods.values()) if r]
    with open(a.out, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    import collections
    c = collections.Counter(x for r in rows for x in r['problems'])
    print('products scanned: %d | with a problem: %d | %s' % (len(prods), len(rows), dict(c)))


if __name__ == '__main__':
    main()
