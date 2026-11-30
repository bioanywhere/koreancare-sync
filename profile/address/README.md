# Shipping address in My Beauty Profile

Customers edit their **default shipping address** on the My Beauty Profile page. It is saved in Shopify's own
address book (the address checkout and subscriptions use), never in the profile metafield or the browser.

| Part | Where |
| --- | --- |
| Address card and form markup | theme `sections/bp-profile.liquid` (koreancare-theme, branch `profile-address`) |
| Form logic | theme `assets/bp-address.js` |
| Countries, provinces (Shopify codes), labels, field layout | theme `assets/bp-address-countries.json`, built by `build_countries.py` here |
| Styles | theme `assets/bp-profile.css` (end of file) |
| Saving | Beauty Profile Sync app, its own function `profile/sync-app/api/address.js` (vercel.json sends requests with `?addr=` there; everything else still goes to `api/profile.js`). `GET ?addr=1` reads, `POST ?addr=1 {address}` creates or updates the customer's default address (`customerAddressCreate` / `customerAddressUpdate`, `setAsDefault: true`). Scopes already granted: read_customers, write_customers. |

Format sent to Shopify: `MailingAddressInput` = firstName, lastName, company, address1, address2, city,
provinceCode, countryCode, zip, phone (countries and provinces as codes). The form shows only the countries the store
ships to (`shop.shipsToCountries`); re-run `python3 build_countries.py > bp-address-countries.json` and copy the file to
the theme when shipping zones change.

## Deployed 30 Nov 2026
- Vercel production deployment `dpl_ECoMz9TMTN2TRqorBdNpVC6UPmKT`: adds `api/address.js` and the new `vercel.json`; every
  other file (including `api/profile.js` with the assistant changes, deployed from the owner's computer from branch
  `howto-tutorials-pipeline`) was reused byte for byte by its hash. The repository copy of `api/profile.js` is older
  than the live one; when that branch is merged, keep `api/address.js` and this `vercel.json`.
- Theme: koreancare-theme `main` (commits f68b421, 3b705b2), live.
- Not yet tested with a real signed-in customer saving an address: do it once with a test account (add, edit, a
  country with provinces such as Colombia or Spain, and one without such as Germany).
