#!/usr/bin/env python3
"""Builds assets/bp-address-countries.json for the address form in My Beauty Profile (assets/bp-address.js).

For every country the store ships to (shop.shipsToCountries, listed below; re-run when shipping zones change) and
for English and Spanish: the country name, Shopify's own field labels, the field layout (`edit`, the same format
Shopify's checkout uses) and the provinces / states with the codes Shopify's Admin API expects (provinceCode).
Source: Shopify's public address service (atlas.shopifycloud.com), the one Shopify checkout uses.
Usage: python3 build_countries.py > bp-address-countries.json
"""
import json, sys, urllib.request

COUNTRIES = ['AT','BE','BG','CH','CL','CO','CY','CZ','DE','DK','EE','ES','FI','FR','HR','HU','IE','IT','LT','LU',
             'LV','MT','MX','NL','NO','PL','PT','RO','SE','SI','SK']
Q = ('query($c: SupportedCountry!, $l: SupportedLocale!) { country(countryCode: $c, locale: $l) { code name '
     'provinceKey optionalLabels { address2 } zones { code name } labels { address1 address2 city company country '
     'firstName lastName phone postalCode zone } formatting { edit } } }')

def get(c, l):
    req = urllib.request.Request('https://atlas.shopifycloud.com/graphql', method='POST',
                                 headers={'Content-Type': 'application/json'},
                                 data=json.dumps({'query': Q, 'variables': {'c': c, 'l': l}}).encode())
    d = json.load(urllib.request.urlopen(req, timeout=30))
    if d.get('errors'): raise SystemExit('atlas error %s %s: %s' % (c, l, d['errors']))
    return d['data']['country']

out = {}
for l in ('EN', 'ES'):
    rows = []
    for c in COUNTRIES:
        x = get(c, l)
        rows.append({'c': x['code'], 'n': x['name'], 'z': [[z['code'], z['name']] for z in x['zones']],
                     'lab': x['labels'], 'opt2': (x.get('optionalLabels') or {}).get('address2') or '',
                     'f': x['formatting']['edit']})
    rows.sort(key=lambda r: r['n'])
    out[l.lower()] = rows
json.dump(out, sys.stdout, ensure_ascii=False, separators=(',', ':'))
