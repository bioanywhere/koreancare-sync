"""Spanish texts for theme page templates (page_texts_es.json): registers Shopify translations of the section settings
stored in templates/<name>.json of the live theme. Only settings saved in the template can be translated, so the
English text must be in the template (koreancare-theme). Idempotent: writes only missing or changed translations.

  python3 translations/page_texts.py [--dry-run]
"""
import json, os, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ingredient-audit', 'normalized', 'load'))
from shopify_api import gql
THEME = '162404663367'
D = json.load(open(os.path.join(HERE, 'page_texts_es.json')))
dry = '--dry-run' in sys.argv
for tpl, texts in D.items():
    if tpl.startswith('_'): continue
    rid = 'gid://shopify/OnlineStoreThemeJsonTemplate/%s?theme_id=%s' % (urllib.parse.quote(tpl, safe=''), THEME)
    r = gql('query($id:ID!){translatableResource(resourceId:$id){translatableContent{key value digest} translations(locale:"es"){key value outdated}}}', {'id': rid})['translatableResource']
    if not r: print(tpl, 'not found'); continue
    have = {t['key']: t for t in r['translations']}
    tr = []
    for c in r['translatableContent']:
        sid = c['key'].split(':')[0].split('.')[-1]
        if sid in texts and (c['key'] not in have or have[c['key']]['value'] != texts[sid] or have[c['key']]['outdated']):
            tr.append({'locale': 'es', 'key': c['key'], 'value': texts[sid], 'translatableContentDigest': c['digest']})
    print(tpl, 'translatable', len(r['translatableContent']), 'to write', len(tr))
    if tr and not dry:
        out = gql('mutation($id:ID!,$t:[TranslationInput!]!){translationsRegister(resourceId:$id,translations:$t){userErrors{field message}}}', {'id': rid, 't': tr})
        print('  ', out['translationsRegister']['userErrors'] or 'ok')
