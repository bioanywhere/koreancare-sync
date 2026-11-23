#!/usr/bin/env python3
"""Check the "How to use" text of every product, read exactly as the product page reads it.

    python3 audit_howto.py EXPORT_DIR [--out howto_audit.jsonl]

snippets/bp-how-to-use.liquid and blocks/bp-product-info.liquid take the part of the description after
<p><strong>How to use</strong></p> (the last one) and before <p><strong>Ingredients</strong></p>. Each product's text
gets one verdict:
  ok             directions (apply, massage, rinse, take ...), with or without a short warning at the end
  mixed          directions and a full block of warnings in the same text
  caution        warnings only, no directions
  ingredients    an ingredient list
  junk           text from a web page (prices, "add to cart", links, reviews)
  no_directions  something else (marketing text, a product name, a volume)
  foreign        not in English (Korean, Chinese, Japanese characters)
  empty          a How to use heading with nothing under it
  none           no How to use heading at all
"""
import argparse, collections, glob, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import find_misplaced as F  # noqa: E402

HOW = '<p><strong>How to use</strong></p>'
ING = '<p><strong>Ingredients</strong></p>'
JUNK = re.compile(r"add to cart|\bS\$|US\$|\$\d|https?://|www\.|click here|read more|customers say|write a review|"
                  r"\breviews?\b \(|sold out|free shipping|out of stock", re.I)
FOREIGN = re.compile(r"[ㄱ-힝一-鿿぀-ヿ]")
USAGE = re.compile(r"\bappl(y|ied|ication)\b|after (cleansing|washing|toner|toning|shower|bath)|\bmassage|\bpat\b|patting|"
                   r"\bspread|\brinse|\bdispense|\bpump|take (an? |one |\d)|\bsmooth (over|onto|it)|\bsoak|\bplace (the|a|it|on)|"
                   r"\bwet (face|hair|skin|the)|\blather|\bleave (on|it|for)|\bremove (after|the|it)|\bshake (well|before|the)|"
                   r"\bdab\b|\bswipe|\bwipe|\bspray|\bblend|\bglide|\bdraw|\buse (it |in |on |after |before |as |at |every|daily|morning|"
                   r"night|twice|once|a |an |the |this |with )|\bput (on|in|a|the)|\bcover (the|your)|\bstick|\battach|\bpeel off|\bunfold|"
                   r"\bcleanse|\bwash|\bsqueeze|\bdissolve|\bmix|\bdrink|\bswallow|\bwear|\binsert|\bbrush|\bcomb|\bcurl|\bstyle|"
                   r"\bfill|\bline\b|\bcoat|\breapply|\btap|\bpress|\bgently|\bevenly|\bdaily\b|morning|evening|night|"
                   r"\bstep\b|\bfinal step|\bamount\b|\bdrops?\b", re.I)
CAUTION = F.CAUTION


def how_text(body):
    if HOW not in body:
        return None
    t = body.split(HOW)[-1].split(ING)[0]
    return F.plain(t)


def verdict(t):
    if t is None:
        return 'none'
    if not t.strip():
        return 'empty'
    if JUNK.search(t):
        return 'junk'
    if FOREIGN.search(t) and len(FOREIGN.findall(t)) > 10:
        return 'foreign'
    if F.is_inci(t):
        return 'ingredients'
    u, c = bool(USAGE.search(t)), len(CAUTION.findall(t))
    if u and c >= 3:
        return 'mixed'
    if u:
        return 'ok'
    if c:
        return 'caution'
    return 'no_directions'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('export_dir'); ap.add_argument('--out', default=os.path.join(HERE, 'howto_audit.jsonl'))
    a = ap.parse_args()
    F.N.REF.load()
    prods = {p['id']: p for f in glob.glob(os.path.join(a.export_dir, 'all_*.json')) for p in json.load(open(f))['products']}
    rows = []
    for p in prods.values():
        t = how_text(p.get('body_html') or '')
        rows.append(dict(id=p['id'], handle=p['handle'], title=p['title'], verdict=verdict(t), how=t))
    with open(a.out, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    c = collections.Counter(r['verdict'] for r in rows)
    print('products: %d | %s' % (len(rows), dict(c.most_common())))


if __name__ == '__main__':
    main()
