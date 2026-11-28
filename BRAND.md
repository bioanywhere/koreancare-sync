# Brand

- Brand name in text: **Korean Care** (two words, capitalised). Logo and domain: **koreancare.ai**. Korean name: **코리안케어**.
  Earlier names: beauty plan, Beauty Planner. Legal entity: Forward S.A.S. (NIT 900.169.778-2), trading as Korean Care.
- Logo (design 7E): "koreancare" + the level-line drop + "ai", with 코리안케어 in bold below. The drop is split straight across into
  equal halves: Korean flag red #CD2E3A on top, flag blue #0047A0 below (on dark backgrounds #FF5C68 / #5B9BFF). Footer version
  adds a thin half-red, half-blue line between the two names (design 7F). Markup: theme `snippets/bp-wordmark.liquid`,
  styles `.bp-wm7` in `assets/bp-topbar.css`; the Hangul uses Noto Sans KR Bold (loaded in `layout/theme.liquid`).
- Favicon (browser tab): the drop alone, transparent background: `brand/kc-favicon-32.png`, `kc-favicon-48.png`.
- App icon (design K1, home screens): the wordmark's "k" + the same drop, on white: `kc-apple-touch-icon-180.png`,
  `kc-icon-192.png`, `kc-icon-512.png`. All are theme assets linked in `layout/theme.liquid` (the favicon setting in Theme settings is no longer used).
- Accent colour across the site: Korean flag blue #0047A0 (`--bp-accent` in theme `assets/bp-theme.css`, white text on it);
  in dark mode the accent is #5B9BFF. Primary buttons are #0047A0 in both modes (light: `--bp-btn-bg` and the
  Horizon `--color-primary-button-*` overrides at the end of `bp-theme.css`, not Theme settings). It replaced the persimmon orange (#FF5A36 / #C5613F).
- Buttons and choice pills: body font (Instrument Sans) at regular weight, like Horizon's Add to cart; rule at the end of
  theme `assets/bp-theme.css`. Small labels and badges stay bold.
- Selected pills, the active side of switches and numbered step circles use the button blue #0047A0 with white text
  (outlined circles: blue outline), in light and dark mode; rule at the end of theme `assets/bp-theme.css`.
  Everything inside a blue fill (subtitles, numbers, small print) is light too: never dark text on the Korean blue.
- Live theme: "koreancare.ai" (a copy of the "beauty plan" theme, published 28 Nov 2026).

Earlier notes (beauty plan):
- Official name: **beauty plan** (always lowercase; never "Beauty Planner", "BeautyPlan" or other variants)
- Website: **beautyplan.ai** (written as one word with the .ai ending)
- Legal entity: Forward S.A.S. (NIT 900.169.778-2), trading as beauty plan

Where the name lives (change it here, not in copies):
- Theme: locale keys `bp_brand.name`, `bp_brand.domain`, `bp_brand.url` in `locales/en.default.json`; the header wordmark reads `bp_brand.name`.
- Shopify store name (Settings → Store details): drives page titles, the footer copyright, social previews, structured data, checkout and emails.
- Brand assets: `brand/` (regenerate with `python3 brand/make_logo.py <InstrumentSans-Bold.ttf> brand`).
- Technical identifiers that intentionally keep the old spelling (renaming them would break links): menu handle `beauty-planner-main`, favicon file `beauty-planner-icon-512.png` (artwork is the "bp." icon), Vercel project and Shopify app handles.
