#!/usr/bin/env python3
"""Keeps names right on the Spanish storefront after Shopify's Translate & Adapt has run.

Translate & Adapt translates everything, including names that must not change. Each run this script:
  1. removes the Spanish TITLE of every product (product names stay as the brand wrote them; the Spanish
     description is left alone),
  2. removes the Spanish TITLE of every brand collection (about/brands.json lists them),
  3. writes the Spanish names in translations/names_es.json for menu links and collections whose English name
     is listed there (machine translation got these wrong: "Sleeping masks" -> "Antifaces para dormir").

It only touches title translations in Spanish. It never changes the English data, descriptions or handles.
It is safe to repeat: a second run finds nothing to do.

Run: python3 translations/keep_names.py [--write]      (without --write it only reports)
Needs the app scopes read_translations and write_translations.
"""
import json, os, sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql, paginate

WRITE = '--write' in sys.argv
LOCALE = 'es'

Q = '''query($t: TranslatableResourceType!, $cursor: String) {
  translatableResources(resourceType: $t, first: 100, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { resourceId translatableContent { key value digest } translations(locale: "%s") { key value } }
  } }''' % LOCALE


def titles(resource_type):
    """Yield (resource id, English title, digest, Spanish title or None)."""
    for n in paginate(Q, ['translatableResources'], {'t': resource_type}):
        src = next((c for c in n['translatableContent'] if c['key'] == 'title' and c['value']), None)
        if not src:
            continue
        es = next((t['value'] for t in n['translations'] if t['key'] == 'title'), None)
        yield n['resourceId'], src['value'], src['digest'], es


def remove(ids):
    """Remove the Spanish title of each resource, 50 per call. Returns (done, errors)."""
    done = errors = 0
    for i in range(0, len(ids), 50):
        part = ids[i:i + 50]
        body = ' '.join('m%d: translationsRemove(resourceId: "%s", translationKeys: ["title"], locales: ["%s"]) { userErrors { message } }'
                        % (k, rid, LOCALE) for k, rid in enumerate(part))
        for v in gql('mutation { %s }' % body).values():
            if v['userErrors']:
                errors += 1
                sys.stderr.write('remove: %s\n' % v['userErrors'][0]['message'])
            else:
                done += 1
    return done, errors


def register(rows):
    """Write a Spanish title for each (id, digest, value). Returns (done, errors)."""
    done = errors = 0
    M = '''mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }'''
    for rid, digest, value in rows:
        r = gql(M, {'id': rid, 't': [{'locale': LOCALE, 'key': 'title', 'value': value, 'translatableContentDigest': digest}]})
        if r['translationsRegister']['userErrors']:
            errors += 1
            sys.stderr.write('register %s: %s\n' % (rid, r['translationsRegister']['userErrors'][0]['message']))
        else:
            done += 1
    return done, errors


def main():
    names = json.load(open(os.path.join(H, 'names_es.json'), encoding='utf-8'))
    brands = {b['id'] for b in json.load(open(os.path.join(H, '..', 'about', 'brands.json'), encoding='utf-8')) if b.get('id')}
    errors = 0

    products = [rid for rid, _, _, es in titles('PRODUCT') if es is not None]
    brand_cols, fixes = [], []
    for rid, en, digest, es in titles('COLLECTION'):
        if rid in brands:
            if es is not None:
                brand_cols.append(rid)
        elif en in names and es != names[en]:
            fixes.append((rid, digest, names[en]))
    for rid, en, digest, es in titles('LINK'):
        if en in names and es != names[en]:
            fixes.append((rid, digest, names[en]))

    print('product names translated: %d | brand names translated: %d | menu and collection names to correct: %d'
          % (len(products), len(brand_cols), len(fixes)))
    if not WRITE:
        print('SUMMARY keep_names: dry run, nothing written')
        return 0
    p_done, e = remove(products); errors += e
    b_done, e = remove(brand_cols); errors += e
    f_done, e = register(fixes); errors += e
    print('SUMMARY keep_names: product names restored %d, brand names restored %d, names corrected %d, errors %d'
          % (p_done, b_done, f_done, errors))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
