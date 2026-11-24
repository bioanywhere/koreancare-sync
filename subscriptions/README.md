# Subscriptions, smart refills and "My routine"

Shopify is the only record of subscription plans, contracts, payments and orders. This folder holds the storefront
side (theme files) and the notes; the refill estimate is in `refill/`, the size data it is built on in `pack/`.

## Architecture

| Layer | Where |
|---|---|
| Plans, contracts, renewals, retries, customer emails | the Shopify Subscriptions app (to be installed by the owner) + Shopify Payments |
| Customer self-service (pause, skip, cancel, card, address) | Shopify customer accounts |
| Size of every variant | `pack.*` metafields (`pack/`) |
| How long a pack lasts, recommended interval | `refill.*` metafields (`refill/estimate.py`, model `typical-use-v1`) |
| Product page: estimate, One-time / Subscribe & save, frequency, "Add to my routine" | `snippets/bp-subscribe.liquid`, rendered inside the product form in `blocks/buy-buttons.liquid` |
| Routine page: "My routine" with one refill interval per product, one button to cart | `snippets/bp-my-routine.liquid`, rendered by `sections/bp-routine-page.liquid` |
| Product data for the routine list | `templates/product.bp-item.liquid` (`/products/<handle>?view=bp-item`) |
| Behaviour / styles | `assets/bp-subscribe.js`, `assets/bp-subscribe.css` |
| The routine list itself | key `routine` of My Beauty Profile (browser + customer account, `profile/sync-app`) |

Selling plans must be created by the app that bills them, so nothing here creates plans. The theme shows whatever
plans a product has (`variant.selling_plan_allocations`): no plans -> the estimate and "My routine" work, purchases
are one-time; plans present -> the picker appears and the recommended interval is pre-selected (the longest plan
that arrives before the pack runs out, matched by the number of weeks in the plan's name). The hidden
`selling_plan` input sits inside the product form, so Add to cart and express checkout send it.

A routine is several separate subscriptions bought in one checkout (Shopify's app has no bundles), which is what
gives each product its own schedule. Changing "My routine" never changes an existing contract; the page says so
and links to the account.

## Status (2026-11-24)

The Subscriptions app is installed with one plan, "Subscribe & Save": every 4, 6, 8 and 12 weeks, 10% off.
73 products are in the plan; 2,222 more are eligible (tag `bp-refill`) and can be added in the app's product picker.
Tested on the live store: picker, cart, a mixed-interval routine through checkout, and one paid TEST order (#1002,
Shopify Payments test mode): two subscribed lines on different intervals plus a one-time line in one checkout.
Not tested (needs a customer login by emailed code, or the billing dates): pause / skip / cancel in the customer
account, renewal orders, failed-payment retries, the emails.

## Storefront pieces added after the plan existed

| Piece | Where |
|---|---|
| "Subscribe & save 10%" label on product cards | `blocks/price.liquid` (not on the product page itself), style in `assets/bp-theme.css` |
| Home page band | `sections/bp-subscribe-band.liquid`, placed after the routine section in `templates/index.json` |
| "My subscriptions" panel | `sections/bp-profile.liquid`: links to the Shopify customer account and to My routine |
| Collection "Subscribe & save" (`/collections/subscribe-and-save`) | smart collection on the tag `bp-subscribe`; `subscriptions/tag_subscribable.py --write` keeps the tag on exactly the products that have a plan. Run it after changing the plan's products. |
| Subscription policy text | `policies/beauty-plan/subscription-policy.html` (the owner pastes it in Settings > Policies) |
| Report | `subscriptions/report.py` (orders only; contracts, churn and exact MRR are in the app's Performance page) |

Limits of the native app (see the proposal in the session notes): intervals in weeks, customers cannot change
interval / quantity / product themselves (the owner can, in the app), no bundles, each subscription ships and pays
shipping separately.

## Owner checklist

1. Add the rest of the `bp-refill` products to the plan (picker filter "Tagged with bp-refill"), then run
   `python3 subscriptions/tag_subscribable.py --write`.
2. Paste the subscription policy (Settings > Policies).
3. Keep the app's own "Subscription widget" app embed OFF in the theme editor (the theme has its own picker).
4. Cancel test order #1002 and its two test contracts; turn Shopify Payments test mode off.

## Nightly refresh

`bash subscriptions/nightly.sh` runs, in order: sizes (`pack/`), refill estimates and the `bp-refill` tag
(`refill/`), and the `bp-subscribe` tag that feeds the "Subscribe & save" collection. It writes only differences,
stops at the first failure and ends with SUMMARY lines. It is step 5e of the scheduled task "beauty plan daily
ingredient and routine sync" (03:17 America/Bogota). New products whose listing states no size stay without a
refill estimate until a research run (`pack/research/BRIEF.md`); the summary counts them.
