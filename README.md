# Korean Care (koreancare.ai): where code lives and how it deploys

_Updated 30 Nov 2026. The same text is at the top of the README in all three repositories; update all three together._

Store: Shopify `vhy00t-a5.myshopify.com`. Three private GitHub repositories, all on branch `main` only.
Work on `main`, or on a short-lived branch merged into `main`. Never leave work only on a computer or in a deploy.

## 1. bioanywhere/koreancare-theme: the Shopify theme
- The live theme "koreancare-theme/main" (`gid://shopify/OnlineStoreTheme/162404663367`) is **linked** to this repo's `main`.
- Push to `main` = live on koreancare.ai within about a minute.
- Edits made in Shopify (theme editor, code editor, or a theme tool on that theme) are committed back to `main`
  automatically by Shopify. Run `git pull` before working.
- Only Shopify theme folders (assets, blocks, config, layout, locales, sections, snippets, templates).
- Do **not** edit the old theme "koreancare.ai" (162323071047). It is an unpublished backup.
- Test risky changes on a branch or an unpublished theme copy first, then merge into `main`.

## 2. bioanywhere/hammockpreneur: the apps (and tutorials)
- `apps/koreancare`: "Ask Korean Care" assistant (Next.js) -> Vercel project `koreancare`, Root Directory
  `apps/koreancare`, production branch `main`, live at https://koreancare.vercel.app.
  - Its build runs `node scripts/build-index.mjs && next build`, which builds the product catalog from Shopify.
  - Vercel env vars: `SHOPIFY_STORE`, `SHOPIFY_CLIENT_ID`, `SHOPIFY_CLIENT_SECRET`.
  - `catalog-cache/` stays gitignored.
- `apps/profile-sync`: Beauty Profile Sync (profile, Discover plans, shipping addresses) -> Vercel project
  `beauty-planner-profile-sync`, Root Directory `apps/profile-sync`, production branch `main`.
  - The store reaches it only through the Shopify app proxy `/apps/beauty-profile`.
  - Keep `api/address.js` and `vercel.json`: requests with `?addr=` go to the address function, all others to
    `api/profile.js`.
- Push to `main` = Vercel deploys the app whose folder changed. Do **not** run `vercel deploy` from a computer
  (the live app would then differ from GitHub).
- Other folders (studio, pipeline, data, docs…): tutorials and other tooling.
- The data scripts do **not** belong here.

## 3. bioanywhere/koreancare-sync: the nightly data scripts
- ingredient-audit, routines, filters, profile data (`bp_profile.*` shop metafields), seoul-soul, pack / refill /
  subscriptions, about. Not deployed anywhere.
- Run every night (3:17 am Bogotá) by the "Korean Care daily ingredient and routine sync" routine, which
  commits its logs and data to `main` here.
- Shopify access: a fresh 24-hour Admin API token each run, from the Dev Dashboard app "Admin API Token"
  (client ID in `ingredient-audit/normalized/load/shopify_api.py`) plus the cloud-environment variable
  `KC_SHOPIFY_CLIENT_SECRET`.
- When the Ingredients A–Z file changes, the sync commits `assets/bp-ingredients-index.json` to
  koreancare-theme `main`.

## Rules for every chat
- Secrets (tokens, client secrets, keys) never go into Git, chat or files. Put them in Vercel environment
  variables or the cloud environment's settings. Check `git status` for `.env` / `.vercel` before pushing.
- Theme change -> koreancare-theme. App change -> hammockpreneur (`apps/...`). Store-data script -> koreancare-sync.
- Commit and push when a piece of work is done. Something only on a computer or only deployed counts as unsaved.
- Before pushing to `main` in hammockpreneur, remember it deploys production apps. Build or test locally first.
- Pull before starting, because Shopify and the nightly sync also commit (koreancare-theme and koreancare-sync).
