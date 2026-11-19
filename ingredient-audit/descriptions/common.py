"""Shared rules for the AI-written product descriptions (beauty.description_ai)."""
import html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'normalized', 'load'))
HOW = '<p><strong>How to use</strong></p>'
ING = '<p><strong>Ingredients</strong></p>'
REMOVE = ['<p><strong>Details</strong></p>', '<p><strong>Description</strong></p>',
          ' (To find out more, CLICK HERE.)', '(To find out more, CLICK HERE.)']


def plain(h):
    return html.unescape(re.sub(r'<[^>]*>', '', h or '')).strip()


def split_description(desc):
    """Same rule as blocks/bp-product-info.liquid. Returns (about_plain, how_plain, ingredients_plain)."""
    desc = desc or ''
    about, how, ing = desc, '', ''
    if ING in desc:
        parts = desc.split(ING)
        about, ing = parts[0], parts[-1].replace('<p><strong>Full Ingredients</strong></p>', '')
    if HOW in about:
        parts = about.split(HOW)
        about, how = parts[0], parts[-1]
    for r in REMOVE:
        about = about.replace(r, '')
    about = about.replace(',... Read More', '.').replace('... Read More', '')
    about = about.replace(' *Learn more about Retinol →', '').replace('*Learn more about Retinol →', '')
    ap = plain(about)
    if ap[:4] == 'http' and ' ' not in ap:
        ap = ''
    return ap, plain(how), plain(ing)


def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
