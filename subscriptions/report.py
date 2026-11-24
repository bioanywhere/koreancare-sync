#!/usr/bin/env python3
"""Subscription report from Shopify orders (read-only).

    python3 subscriptions/report.py [--days 90] [--include-test] [--out subscriptions/REPORT.md]

What it can measure from orders (the Admin API key can read orders, not subscription contracts):
  - subscription orders: first orders and renewals (the Subscriptions app tags them "Subscription First Order" /
    "Subscription Recurring Order"; a line with a selling plan also counts)
  - subscription revenue, average subscription order value, average renewal order value
  - conversion: share of orders that contain a subscription line
  - new subscriptions started (subscription lines on first orders), by delivery interval
  - most subscribed products; subscriptions started from My routine (line property _routine)
  - subscribers (customers with at least one subscription order), repeat rate (share with a renewal)
  - estimated monthly recurring revenue: each subscription line started in the period, price x (30.4 / interval days).
    It does NOT know about pauses and cancellations.
Not available from orders: active / paused / cancelled contracts, churn and exact MRR. Those are in the
Subscriptions app (Apps > Subscriptions > Performance) and in Shopify Analytics.
Test orders are left out unless --include-test.
"""
import argparse, collections, datetime, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'ingredient-audit', 'normalized', 'load'))
from shopify_api import paginate  # noqa: E402

Q = '''query($cursor: String, $q: String!) { orders(first: 100, after: $cursor, query: $q, sortKey: CREATED_AT) {
  pageInfo { hasNextPage endCursor } nodes { name createdAt test cancelledAt tags customer { id }
    currentTotalPriceSet { shopMoney { amount currencyCode } }
    lineItems(first: 50) { nodes { title quantity sellingPlan { name } customAttributes { key value }
      discountedUnitPriceSet { shopMoney { amount } } } } } } }'''

def days_of(name):
    m = re.search(r'(\d+)\s*(day|week|month|year)', name or '', re.I)
    if not m: return None
    return int(m.group(1)) * {'day': 1, 'week': 7, 'month': 30.4, 'year': 365}[m.group(2).lower()]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--days', type=int, default=90); ap.add_argument('--include-test', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args()
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)).strftime('%Y-%m-%d')
    orders = [o for o in paginate(Q, ['orders'], {'q': 'created_at:>=%s' % since}) if (a.include_test or not o['test']) and not o['cancelledAt']]
    cur = orders[0]['currentTotalPriceSet']['shopMoney']['currencyCode'] if orders else ''
    money = lambda v: '%s %s' % (format(v, ',.2f'), cur)
    total = lambda o: float(o['currentTotalPriceSet']['shopMoney']['amount'])
    sub_lines = lambda o: [l for l in o['lineItems']['nodes'] if l['sellingPlan']]
    is_renewal = lambda o: 'Subscription Recurring Order' in o['tags']
    is_sub = lambda o: bool(sub_lines(o)) or is_renewal(o) or 'Subscription' in o['tags']
    subs = [o for o in orders if is_sub(o)]
    firsts, renewals = [o for o in subs if not is_renewal(o)], [o for o in subs if is_renewal(o)]
    prod, interval, mrr, started, routine = collections.Counter(), collections.Counter(), 0.0, 0, 0
    for o in firsts:
        for l in sub_lines(o):
            started += l['quantity']; prod[l['title']] += l['quantity']
            d = days_of(l['sellingPlan']['name']); interval[l['sellingPlan']['name'].split(',')[0]] += l['quantity']
            if d: mrr += float(l['discountedUnitPriceSet']['shopMoney']['amount']) * l['quantity'] * 30.4 / d
            if any(c['key'] == '_routine' for c in l['customAttributes']): routine += l['quantity']
    cust = collections.defaultdict(lambda: [0, 0])
    for o in subs:
        if o['customer']: cust[o['customer']['id']][1 if is_renewal(o) else 0] += 1
    avg = lambda xs: sum(xs) / len(xs) if xs else 0
    L = ['# Subscription report', '', 'Period: last %d days (since %s). Test orders %s. Cancelled orders left out.' % (a.days, since, 'included' if a.include_test else 'left out'), '',
         '| Metric | Value |', '|---|---|',
         '| Orders | %d |' % len(orders),
         '| Orders with a subscription | %d (%s of orders) |' % (len(subs), ('%.1f%%' % (100.0 * len(subs) / len(orders))) if orders else '-'),
         '| First subscription orders / renewals | %d / %d |' % (len(firsts), len(renewals)),
         '| Subscription order revenue | %s |' % money(sum(map(total, subs))),
         '| Average subscription order value | %s |' % money(avg(list(map(total, subs)))),
         '| Average renewal order value | %s |' % (money(avg(list(map(total, renewals)))) if renewals else '-'),
         '| Subscriptions started (items) | %d |' % started,
         '| ... of which from My routine | %d |' % routine,
         '| Subscribers (customers) | %d |' % len(cust),
         '| Subscribers with at least one renewal | %d |' % sum(1 for c in cust.values() if c[1]),
         '| Estimated monthly recurring revenue from subscriptions started in the period | %s (ignores pauses and cancellations) |' % money(mrr), '']
    L += ['## Delivery interval chosen', ''] + ['- %s: %d' % kv for kv in interval.most_common()] + ['']
    L += ['## Most subscribed products', ''] + ['%d. %s (%d)' % (i + 1, t, n) for i, (t, n) in enumerate(prod.most_common(15))] + ['']
    L += ['Active, paused and cancelled subscriptions, churn and exact recurring revenue: Shopify admin > Apps > Subscriptions > Performance.']
    text = '\n'.join(L)
    print(text)
    if a.out:
        open(a.out, 'w').write(text + '\n')

if __name__ == '__main__':
    main()
