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

## After the Subscriptions app is installed (owner)

1. Create one plan "Subscribe & Save" with the options every 4, 6, 8 and 12 weeks (these match `INTERVALS` in
   `refill/estimate.py`) and the discount.
2. Add the eligible products to the plan (`refill.eligible` = true: consumables that run out within 18 weeks).
3. Turn OFF the app's own "Subscription widget" app embed in the theme editor (the theme has its own picker).
4. Then test in Shopify Payments test mode: product page picker, mixed-interval routine cart, checkout, the
   contract(s) created, skip / pause / cancel in the customer account, a failed-payment retry.

## Daily refresh

    python3 pack/export_catalog.py && python3 pack/audit_pack.py && python3 pack/apply_pack.py --write
    python3 pack/export_catalog.py && python3 refill/estimate.py --write
