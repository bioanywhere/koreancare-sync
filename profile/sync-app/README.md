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

Theme side: `assets/bp-profile-sync.js` (copy in `profile/theme/assets/`), loaded for every visitor by
`snippets/bp-profile-head.liquid`, before `bp-profile.js`. Signed in: every profile save is sent here (the save is
the consent; the profile page says the profile is saved to the account), the account copy is pulled on the profile
page and at most every 10 minutes elsewhere, and "Delete my profile" deletes the account copy. Signed out: the
browser copy of an account profile is removed. If the proxy does not answer, the profile keeps working from the
browser and is saved on a later visit.
