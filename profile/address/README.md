# Shipping address in My Beauty Profile

Customers edit their **default shipping address** on the My Beauty Profile page. It is saved in Shopify's own
address book (the address checkout and subscriptions use), never in the profile metafield or the browser.

| Part | Where |
| --- | --- |
| Address card and form markup | theme `sections/bp-profile.liquid` (koreancare-theme, branch `profile-address`) |
| Form logic | theme `assets/bp-address.js` |
| Countries, provinces (Shopify codes), labels, field layout | theme `assets/bp-address-countries.json`, built by `build_countries.py` here |
| Styles | theme `assets/bp-profile.css` (end of file) |
| Saving | Beauty Profile Sync app (`profile/sync-app/api/profile.js`): `GET ?addr=1` reads, `POST {addr:"save", address}` creates or updates the customer's default address (`customerAddressCreate` / `customerAddressUpdate`, `setAsDefault: true`). Scopes already granted: read_customers, write_customers. |

Format sent to Shopify: `MailingAddressInput` = firstName, lastName, company, address1, address2, city,
provinceCode, countryCode, zip, phone (countries and provinces as codes). The form shows only the countries the store
ships to (`shop.shipsToCountries`); re-run `python3 build_countries.py > bp-address-countries.json` and copy the file to
the theme when shipping zones change.

## Deploy order (server first, then theme)
1. The live sync app was last deployed from the owner's computer (branch `howto-tutorials-pipeline`, with the
   assistant changes) and that source is not on GitHub. Apply `sync-app-address.patch` there (it adds the
   `address()` block and one routing line, and does not touch the assistant code), then deploy to production.
   If the patch does not apply cleanly, copy the block that starts with `/* ---- Shipping address` and the line that
   calls `address(...)` by hand.
2. Merge the theme branch `profile-address` into `main` in koreancare-theme (the live theme follows `main`).
3. Test with a test customer: add, edit, a country with provinces (Colombia, Spain) and one without (Germany).
