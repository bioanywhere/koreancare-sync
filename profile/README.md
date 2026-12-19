# My Beauty Profile

One profile, one taxonomy, used on every page.

| Piece | Where |
|---|---|
| Data builder (taxonomy + per-product records) | `profile/build_index.py` -> shop metafields `bp_profile.tax`, `p1..p4`, `version` |
| Data endpoint | theme `templates/page.bp-match-data.liquid` (`/pages/my-beauty-profile?view=bp-match-data`) |
| Engine + all UI | theme `assets/bp-profile.js`, `assets/bp-profile.css`, loaded by `snippets/bp-profile-head.liquid` (rendered in `layout/theme.liquid`) |
| Profile page | page `my-beauty-profile` (template `page.beauty-profile`, section `bp-profile`) |

## Taxonomy (single source of truth)
- Skin concerns and skin types: the `skin_concern` / `skin_type` metaobjects, the same ones behind the storefront
  filters `filter.p.m.beauty.concerns` / `skin_types`. "Skin goals" on the profile page are these concerns, reworded.
- Brand, product type, routine step, key ingredients: the `beauty.*` product metafields from `filters/build_filters.py`.
- Sensitivity groups (fragrance, fragrance allergens, essential oils, drying alcohol, parabens, ...): regexes on INCI
  names in `GROUPS` (build_index.py). `sens` = possible sensitivity, `cross` = potential cross-reaction.
  A group with no matching ingredient in the catalogue is dropped.
- Routine planner chips map to concerns through `NEED`.

## Matching rules (no AI score)
Alerts first: confirmed (ingredient the visitor listed) > sensitivity / cross-reaction group > ingredients not verified
(no list on file). Then "Great match" = targets a chosen concern plus at least one more reason; "Good match" = concern
or skin type. Products are never hidden for missing data. "Match my profile" sets the normal Shopify filter
parameters (concerns, max price); customised filters can be saved back to the profile.

## Privacy
Signed-in customers: the profile is saved to their Shopify account (customer metafield `$app:beauty_profile.data`,
written by `profile/sync-app` through the app proxy `/apps/beauty-profile`). Every save goes there by itself; there is
no switch. `assets/bp-profile-sync.js` loads the account copy on each device, keeps a copy in localStorage
(`bp-beauty-profile`) so pages render without waiting, and removes that copy at sign-out. The newest change wins.
Guests: the profile stays in the browser (same localStorage key) and is saved to the account at the next sign-in;
"Copy profile code" / "Paste profile code" are shown to guests only. Nothing is sent to analytics.

## Refresh
`python3 profile/build_index.py --write` (nightly, after filters/build_filters.py). The version stamp busts the
browser cache.

**Filter IDs.** Options of shade, finish, hair and body also carry `id` (the shared Shopify entry, type `beauty_choice`), `h` (its fixed handle)
and `f` (the storefront filter that uses it), so filters work in every language. The list is `filters/choices.json`; a value without its
entry in Shopify stops the build. New value: add the entry in Shopify, then the line in `choices.json` and its Spanish name in
`translations/data_values_es.json` (`metaobjects.beauty_choice`).
