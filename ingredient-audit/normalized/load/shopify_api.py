#!/usr/bin/env python3
"""Minimal Shopify Admin GraphQL client for the ingredient load.

No secret is in this file. The app (Dev Dashboard "Admin API Token") gets tokens that last 24 hours, so the
first call asks Shopify for a fresh one (client credentials grant): the client ID below is public and the
client secret is read from the environment variable KC_SHOPIFY_CLIENT_SECRET (set by the owner in the cloud
environment's settings; Shopify only accepts it in the request body, so a network secret cannot carry it).
If the variable is missing or the request fails, the placeholder header stays and the network proxy may still
inject a saved access token, as before. Neither the secret nor the token is ever printed. Reads throttleStatus on every response and waits
when the cost bucket is low or Shopify answers THROTTLED.
"""
import json, os, sys, time
import requests

SHOP = 'vhy00t-a5.myshopify.com'
URL = 'https://%s/admin/api/2025-10/graphql.json' % SHOP
HEADERS = {'Content-Type': 'application/json', 'X-Shopify-Access-Token': 'proxy-injected'}
CLIENT_ID = '8e01cd866c89fd608902c7400fdcb168'       # Dev Dashboard app "Admin API Token" (public; the secret is never here)
_session = requests.Session()
_tok = {'ok': False, 'tried': False}


def _fresh_token(force=False):
    """Ask Shopify for a 24-hour access token once per process (again after a 401). Never prints the token."""
    if _tok['tried'] and not force:
        return _tok['ok']
    _tok['tried'] = True
    try:
        sec = os.environ.get('KC_SHOPIFY_CLIENT_SECRET', '').strip()
        if not sec:
            sys.stderr.write('token request skipped: KC_SHOPIFY_CLIENT_SECRET is not set (using the saved token, if any)\n')
            return False
        # a separate connection: the token endpoint sets admin login cookies, and API calls that carry them
        # get a login page (HTML, status 200) instead of data
        r = requests.post('https://%s/admin/oauth/access_token' % SHOP, timeout=60,
                          data={'grant_type': 'client_credentials', 'client_id': CLIENT_ID, 'client_secret': sec})
        t = r.json().get('access_token') if r.status_code == 200 else None
    except (requests.RequestException, ValueError):
        t = None
    _session.cookies.clear()
    if t:
        HEADERS['X-Shopify-Access-Token'] = t
        _tok['ok'] = True
    else:
        sys.stderr.write('token request: HTTP %s (using the saved token, if any)\n' % (r.status_code if 'r' in dir() else '-'))
    return bool(t)


def gql(query, variables=None, tries=8):
    """Run one GraphQL call. Returns the `data` dict. Raises on transport or top-level errors."""
    body = json.dumps({'query': query, 'variables': variables or {}})
    wait = 2.0
    _fresh_token()
    renewed = False
    for attempt in range(tries):
        try:
            r = _session.post(URL, data=body.encode('utf-8'), headers=HEADERS, timeout=120)
        except requests.RequestException as e:
            sys.stderr.write('transport error (%s), retry in %.0fs\n' % (type(e).__name__, wait))
            time.sleep(wait); wait = min(wait * 2, 60)
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            sys.stderr.write('HTTP %d, retry in %.0fs\n' % (r.status_code, wait))
            time.sleep(float(r.headers.get('Retry-After', wait))); wait = min(wait * 2, 60)
            continue
        if r.status_code == 401 and not renewed:
            renewed = True
            if _fresh_token(force=True):
                continue
        if r.status_code != 200:
            raise RuntimeError('HTTP %d: %s' % (r.status_code, r.text[:500]))
        try:
            j = r.json()
        except ValueError:       # an empty or cut-off 200 reply: retry like a transport error
            sys.stderr.write('HTTP 200 without JSON (%d bytes), retry in %.0fs\n' % (len(r.content), wait))
            time.sleep(wait); wait = min(wait * 2, 60)
            continue
        thr = (j.get('extensions') or {}).get('cost', {}).get('throttleStatus')
        errs = j.get('errors')
        if errs and any((e.get('extensions') or {}).get('code') == 'THROTTLED' for e in errs):
            need = (j['extensions']['cost'].get('requestedQueryCost') or 500)
            avail = thr['currentlyAvailable'] if thr else 0
            pause = max(1.0, (need - avail) / (thr['restoreRate'] if thr else 50.0)) + 0.5
            sys.stderr.write('THROTTLED, waiting %.1fs\n' % pause)
            time.sleep(pause)
            continue
        if errs:
            raise RuntimeError('GraphQL errors: %s' % json.dumps(errs)[:1500])
        if thr and thr['currentlyAvailable'] < 0.25 * thr['maximumAvailable']:
            time.sleep((0.5 * thr['maximumAvailable'] - thr['currentlyAvailable']) / thr['restoreRate'])
        return j['data']
    raise RuntimeError('gave up after %d tries' % tries)


def paginate(query, path, variables=None):
    """Yield nodes of a connection. `query` must take $cursor and select pageInfo{hasNextPage endCursor}."""
    cursor = None
    while True:
        v = dict(variables or {}); v['cursor'] = cursor
        d = gql(query, v)
        for k in path:
            d = d[k]
        for n in d['nodes']:
            yield n
        if not d['pageInfo']['hasNextPage']:
            return
        cursor = d['pageInfo']['endCursor']
