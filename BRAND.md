# Brand

- Official name: **beauty plan** (always lowercase; never "Beauty Planner", "BeautyPlan" or other variants)
- Website: **beautyplan.ai** (written as one word with the .ai ending)
- Legal entity: Forward S.A.S. (NIT 900.169.778-2), trading as beauty plan

Where the name lives (change it here, not in copies):
- Theme: locale keys `bp_brand.name`, `bp_brand.domain`, `bp_brand.url` in `locales/en.default.json`; the header wordmark reads `bp_brand.name`.
- Shopify store name (Settings → Store details): drives page titles, the footer copyright, social previews, structured data, checkout and emails.
- Brand assets: `brand/` (regenerate with `python3 brand/make_logo.py <InstrumentSans-Bold.ttf> brand`).
- Technical identifiers that intentionally keep the old spelling (renaming them would break links): menu handle `beauty-planner-main`, favicon file `beauty-planner-icon-512.png` (artwork is the "bp." icon), Vercel project and Shopify app handles.
