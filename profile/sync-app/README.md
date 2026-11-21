# Beauty profile account sync

Vercel project `beauty-planner-profile-sync` (team agarcia-g-forwardcos-projects), production URL
https://beauty-planner-profile-sync-agarcia-g-forwardcos-projects.vercel.app. One function, `api/profile.js`, no database.

Reached only through the Shopify app proxy `/apps/beauty-profile`. Shopify signs each request and adds
`logged_in_customer_id`; the function verifies the signature (HMAC-SHA256 with the app's client secret, 5 minute
window) and reads / writes / deletes the customer's own metafield `$app:beauty_profile.data` (json:
`{profile, ts, consent}`). Saving requires `consent: true`. Bodies are never logged.

Environment variables (Vercel > Project > Settings > Environment Variables, Production):
`SHOPIFY_SHOP` (set), `SHOPIFY_CLIENT_ID`, `SHOPIFY_CLIENT_SECRET` (owner adds; mark Sensitive). Redeploy after adding.

Shopify app (Dev Dashboard): scopes `read_customers, write_customers`; app proxy prefix `apps`, subpath
`beauty-profile`, proxy URL = the production URL above; install on the store.

Theme side: `assets/bp-profile-sync.js` (kept in the live theme only; loaded for signed-in customers by
`snippets/bp-profile-head.liquid`). The sync switch appears on the profile page only when the proxy answers.
