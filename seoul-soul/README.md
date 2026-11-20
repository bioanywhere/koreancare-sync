# Seoul & Soul (/pages/seoul-and-soul)

Editorial lifestyle page, built 20 Nov 2026.
- Theme: `sections/bp-seoul-soul.liquid`, `snippets/bp-ss-shelf.liquid` (product rows from existing collections),
  `assets/bp-seoul.css`, `templates/page.seoul-soul.json` (copies in `theme/`).
- Copy: shop metafield `bp_seoul.content` (json), built by `build_content.py --write` from `content.json`
  (researched; every item lists its sources; `removed_unverified` lists dropped claims) and `photos.json`.
- Photos: 16 CC-licensed photos (Wikimedia Commons / rawpixel via Openverse) in Shopify Files as `ss-*.jpg`,
  credited on the page ("Sources and photo credits"). The Myeongdong photo was not used (billboard with a face).
  K-pop: only the store's own album product photos (no artist photos).
- Menus: main "Seoul & Soul" (before About), footer "Seoul & Soul".

## Second photo round (20 Nov 2026)
`photos2.json`: 11 slots, each licence confirmed on the photo's own source page (Commons file page/API or Flickr
photo page) on 2026-11-20; all CC BY / CC BY-SA / public domain. Imported 9 as `ss2-*.jpg` (skin basics, sleep &
hydration, balance, hanbang, skip-care, glass skin, sun care, winter, Seongsu café). Not used: lips (only street
scenes with shop brand signs) and sheet mask (only a tea fallback) — those cards keep the store's product photos.
Kimchi photo now used for the food card (the rawpixel banchan image was only 1024 px upstream).
Credits on the page list only the 23 photos actually shown (`build_content.py`).
