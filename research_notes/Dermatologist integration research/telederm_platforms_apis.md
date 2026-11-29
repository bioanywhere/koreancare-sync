# Dermatology telemedicine platforms and telehealth infrastructure providers with APIs / SDKs / white-label / partner programs (state as of Nov 2026)

Reading guide for the report writer:
- "Confirmed (official)" = read on the provider's own site/docs during this research (Nov 2026). "Third-party" = aggregator, trade press or search summary. "Unverified" = not checked or not found; do not present as fact.
- No provider quoted a public price for supplying licensed dermatologists through an API. Every clinician-network vendor requires a sales call. The only published prices found are for software-only or AI-only products and for consumer consults.
- Several providers on the requested checklist could not be researched within the budget; they are listed explicitly in the Gaps of each section rather than filled in from memory.

## Which dermatology-specific teledermatology platforms offer APIs, white-label or partner programs?

### Takeaway
Among dermatology-specific players, only a few expose something a small e-commerce brand can actually plug into: Autoderm (self-serve AI skin-analysis API with public pricing, no human dermatologist), Skinive (AI API from EUR 400/month), Haut.AI (cosmetic skin-analysis SaaS with a Shopify connector), First Derm (global async dermatologist opinions, but only a USD 8 referral/affiliate program was found, no API), and Miiskin (provider-side platform with an embeddable patient widget and a pay-per-use fee, no public API). Classic D2C derm brands (Apostrophe, and by extension Curology-style brands) are closed systems, and Apostrophe was shut down in March 2025.

### Cited Findings

**Miiskin (Miiskin PRO) — provider-side teledermatology platform, US-centred**
- Miiskin describes itself as connecting patients with independent dermatologists on a cash-pay basis; consult mode is primarily asynchronous with video available as needed; it states HIPAA and GDPR compliance; integrated e-prescribing and payments; and a patient widget that can be added to a clinic's website. No white-label or API is mentioned on this page. — [Miiskin: teledermatology software companies](https://miiskin.com/telehealth/teledermatology/software-companies-providers)
- The same page states no monthly or annual platform fee and a USD 10 usage fee per consultation (provider-side fee). — [Miiskin: teledermatology software companies](https://miiskin.com/telehealth/teledermatology/software-companies-providers)
- The official provider pricing page publishes no dollar figure: pay-per-use ("you only pay a fee at fair market value when patients send in consultation requests"), no upfront cost, first 25 consultation requests without upfront invoices; Enterprise is custom-priced with support at additional rates; payments via the provider's own Stripe account. White-label and API are not mentioned. Countries are not specified; the page is US-state focused and links to a Mexican website without details. — [Miiskin PRO plans & pricing](https://miiskin.com/pro/plans-pricing)
- Third-party listings conflict on Miiskin PRO pricing (USD 300/month small clinic and USD 600/month medium on Capterra Ireland; "USD 5 usage based" on Software Advice/GetApp; "contact vendor" on Capterra main). Treat as unreliable. — [Capterra](https://www.capterra.com/p/252069/Miiskin-PRO/); [Software Advice](https://www.softwareadvice.com/dermatology/miiskin-pro-profile)
- Search-result summaries of Miiskin's health-system pages describe a white-label deployment model under the client's brand, and a second model that pairs the platform with an external dermatologist network for organisations lacking dermatology coverage. This is aimed at health systems/HMOs and was read from a search summary, not the page itself. — [Miiskin: how health systems can scale dermatology access](https://miiskin.com/telehealth/teledermatology/how-health-systems-can-scale-dermatology-access/)
- Consumer price reference: USD 39–79 per online consultation, one-time, no subscription (third-party search summary of Miiskin pricing). — [Miiskin pricing](https://miiskin.com/pricing/)

**First Derm (iDoc24) — global async "ask a dermatologist"**
- Consumer service: asynchronous written opinion from two photos plus a description, reply "within 48 hours", from USD 34.95 (GBP 24 / EUR 19) with price depending on response speed; described as "available globally"; site languages English, Swedish, Spanish, Norwegian, German, Italian (whether the consult itself is delivered in Spanish is not confirmed on the page). It states it gives no formal diagnosis or prescription. No API/SDK/embed documentation appears. — [First Derm](https://www.firstderm.com/api/)
- Third-party comparison gives a price range of USD 34.95–69.99 and notes that because the service is anonymous it cannot issue prescriptions. — [Miiskin comparison of teledermatology services](https://miiskin.com/?p=93652)
- Partner program (official): a referral/affiliate model paying USD 8 per paid consultation booked through the partner's link, aimed at pharmacies, primary-care providers and health websites; no setup cost; contact hello@firstderm.com. No white-label or API offering is described. A Boots "Ask a clinician" link appears in the menu, suggesting (not stating) a Boots relationship. — [First Derm partners](https://www.firstderm.com/partners/)
- First Derm also markets a corporate-wellness program based on company promo codes. — [First Derm corporate wellness](https://www.firstderm.com/corporate-wellness/)
- The Android package ID is com.idoc24.firstderm, tying the brand to iDoc24. — [First Derm](https://www.firstderm.com/api/)

**Autoderm — white-label AI dermatology API (self-serve)**
- Positioned as a white-label AI dermatology API for clinical decision support/triage, aimed at telemedicine, pharmacy and digital-health platforms; public docs at docs.autoderm.ai; "Start Free" sign-up. Regulatory claims on the site: CE-marked Class I medical device under MDD with MDR Class IIa in progress, MHRA-registered in the UK, FDA Breakthrough Device Designation with clearance pending. Named partners: Bra Liv nara (Sweden), MedinyX Technologies GmbH. The site does not state that a human dermatologist reviews cases. — [Autoderm](https://autoderm.ai/); [Autoderm docs](https://docs.autoderm.ai/en)
- Published pricing: Trial free with 5 one-time detections, no credit card; Basic USD 100/month including 100 detections, then USD 1.00 per extra call, with reseller and customer-portal rights; Enterprise custom with unlimited volume and custom SLAs. The API returns "informational condition suggestions". — [Autoderm pricing](https://autoderm.ai/pricing)

**Skinive — AI skin-condition API**
- B2B SaaS accessed via API ("100 lines of code", integration "in one day"); 50+/55+ skin conditions; pricing by monthly usage "starts from EUR 400/month"; "Skinive Apps are CE-Marked medical software" (refers to the apps); languages include English, Spanish, French, German, Polish, Italian, Portuguese, Hindi, Ukrainian; a "smart referral" feature recommends booking an online or in-person specialist depending on the integrator's backend (it does not supply the doctor). — [Skinive for developers](https://skinive.com/for-developers/); [API description](https://skinive.com/for-developers/api-description/)
- A third-party listing quotes pricing from EUR 0.30 per analysis; this conflicts in form with the official EUR 400/month floor. — [OMR Reviews](https://omr.com/en/reviews/product/skinive-ai)

**Haut.AI — cosmetic AI skin analysis for beauty brands (not telemedicine)**
- Products: AI Skin Analysis, Skin.Chat, SkinGPT, Face/Body/Hair Analysis; plug-and-play SaaS for mid-size brands and co-built tools for enterprise; API included with subscriptions; usage-based pricing on request (no figures). Shopify and WooCommerce get automatic product-inventory transfer. Named brands: Ulta Beauty, Beiersdorf, Neutrogena, NAOS Bioderma, Grupo Boticario, Noom and others. No dermatologist service for end users, and no explicit GDPR/HIPAA or medical-device claim on the homepage. Metric counts on the site are inconsistent (20+ metrics vs 150+ biomarkers vs 48 biomarkers / 230 parameters). — [Haut.AI](https://haut.ai/)

**Perfect Corp (YouCam) — adjacent cosmetic skin-analysis API/SDK**
- Offers white-label skin analysis via Web SDK, iOS/Android SDK and REST API, used by "more than 600 brands" per its own marketing; targets skincare brands, retailers, clinics and med spas. — [Perfect Corp skin analysis API](https://yce.perfectcorp.com/de/features/skin-analysis-api); [Perfect Corp white-label skin analysis](https://www.perfectcorp.com/business/blog/ai-skincare/white-label-skin-analysis-solution)

**DermatologistOnCall — US async dermatology network with partner channel**
- More than 100 board-certified dermatologists; licensed in all 50 states and DC (patients in NM, RI, WV must complete a brief compliance video call first); primarily asynchronous message-based care; typical visit about USD 95; HIPAA-secure, SOC 2 and HITRUST certified, NCQA-aligned credentialing. Partner offerings are embedded care through existing telehealth platforms or co-branded environments and direct-to-member access, aimed at health plans; named connections with UnitedHealthcare, MDLIVE and Amwell. No public API or white-label is mentioned. — [DermatologistOnCall health-plan partners](https://dermatologistoncall.com/partners/health-plans)
- Retail precedent: Walgreens partnered with Iagnosis to offer DermatologistOnCall consultations through its site and app (older announcement). — [MobiHealthNews](https://www.mobihealthnews.com/news/walgreens-partners-iagnosis-offer-teledermatology-through-web-mobile-app)

**DermEngine (MetaOptima) — clinician-facing imaging/telederm software**
- Per Miiskin's comparison: dermatology-specific platform for dermatology chains and health systems, enterprise licensing, async and live video, HIPAA and GDPR compliant, e-prescribing via EHR integration, no integrated payments. — [Miiskin comparison](https://miiskin.com/telehealth/teledermatology/software-companies-providers)
- MetaOptima published an enterprise-solutions blog post in April 2026, so the product is active; no public or partner API documentation was found. — [DermEngine blog](https://www.dermengine.com/blog/enterprise-dermatology-solutions-scaling-care-with-ai-technology)

**Apostrophe — DISCONTINUED**
- Hims & Hers announced in March 2025 that it was shutting down Apostrophe, folding dermatology into its own Hims & Hers offering. Not a candidate. — [Fierce Healthcare](https://www.fiercehealthcare.com/telehealth/hims-hers-shutters-apostrophe-favor-its-own-tele-dermatology-offerings); [BeautyMatter](https://beautymatter.com/articles/hims-hers-shuts-down-teledermatology-platform-apostrophe)
- Coverage of the closure named Curology, Musely, Dermatica, Script and Honeydew as D2C rivals picking up Apostrophe's customers. — [Beauty Independent](https://www.beautyindependent.com/weight-loss-hims-hers-teledermatology-closure-apostrophe/)

**Piction Health — virtual clinic, not a platform**
- AI-assisted virtual dermatology clinic (formerly LuminDx) launched for Massachusetts residents in August 2023; patient-facing; no API or B2B offer found. — [Business Wire](https://www.businesswire.com/news/home/20230810524023/en/Groundbreaking-AI-Powered-Dermatology-Practice-Launches-in-Massachusetts-Meets-Unprecedented-Demand)

**DermaSensor — hardware device, not relevant to remote consults**
- Still operating: announced four new industry partnerships on 1 Sept 2026 (per a law-firm news summary); an FDA Class 2 recall initiated 13 Oct 2025 is listed as open. It is a handheld clinician device, not a teleconsultation service. — [Knobbe summary](https://www.knobbe.com/?p=66406); [FDA recall record](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRes/res.cfm?id=216559)

**Precedent for a beauty app becoming a telederm business**
- Musely started as a beauty-tips app and became a prescription teledermatology company claiming around a million patients. — [BeautyMatter](https://beautymatter.com/articles/how-musely-built-a-million-patient-prescription-skincare-empire)

### Inferences
- There is no dermatology-specific vendor that offers, self-serve, "licensed dermatologist consult as an API" with international coverage. The realistic dermatology-specific options split into (a) AI triage/analysis APIs (Autoderm, Skinive, Haut.AI, Perfect Corp) and (b) referral/co-brand deals with a dermatologist service (First Derm, DermatologistOnCall, Miiskin).
- First Derm is the best-fitting dermatology-specific human-consult partner for an international, Spanish-speaking audience on paper: global availability, a Spanish-language site, anonymous async opinions without prescriptions (which sidesteps cross-border prescribing), and a zero-cost referral program. The integration would be a tracked link or co-branded landing page, not an embedded API, unless a custom B2B deal is negotiated (the Boots link and Autoderm's "pharmacy chain" deployments suggest such deals exist).
- Autoderm and First Derm appear to be sister products of the same company (iDoc24): the First Derm site references an "AI derm powered autoderm bot" and "Skin Image Search (AI)". Neither site states the relationship explicitly, so treat it as likely but unconfirmed.
- AI skin-condition APIs that carry medical-device status (Autoderm, Skinive) change the regulatory posture of a cosmetics store that embeds them; Haut.AI and Perfect Corp position as cosmetic analysis and are the lower-risk fit for product recommendation.
- Miiskin's USD 10 per-consult platform fee and embeddable widget make it a low-cost way to give partner dermatologists a store-and-forward tool, but it requires the brand to bring (or recruit) the dermatologists and is US-oriented.

### Gaps
- Not researched within budget (no claims should be made): SkinVision, Skin Analytics (DERM), Dermatica, Klira, Honeydew, Curology, Dermavision. From general background (unverified here): Curology, Dermatica, Klira and Honeydew are closed D2C prescription brands serving US/UK markets with no public API; SkinVision and Skin Analytics are skin-cancer-focused and sell to insurers/health systems. These statements need verification before use.
- Whether First Derm offers a true white-label or API to partners (beyond the USD 8 referral) and at what wholesale price: not published; requires contacting hello@firstderm.com.
- Number of dermatologists at First Derm and Miiskin: not published on the pages read.
- Whether First Derm consults are answered in Spanish, and which countries it legally serves: not confirmed.
- Number of conditions covered by Autoderm: not stated on the pages read.
- Miiskin's Mexican site: linked but not examined (Latin America is covered by another researcher).

## Which telehealth-as-a-service / clinician-network APIs could supply licensed dermatologists on demand?

### Takeaway
Four US "clinical backend" vendors explicitly support the brand-in-front / clinicians-behind model with an API, and three of them name dermatology: MD Integrations (public docs, sandbox endpoints, Shopify checkout extension, async and video), Beluga Health (async dermatology listed, flat per-visit fee, "no revenue cut"), and OpenLoop (2,000+ clinicians, 50 states, Partner API v0.1 with staging). Wheel and SteadyMD are larger and more enterprise-leaning and do not mention dermatology on their homepages. All are US-only and sales-gated on price. Healthie, Canvas, Akute and Medplum are software only: they provide the EHR/API layer but no clinicians.

### Cited Findings

**MD Integrations (MDI) — white-label clinical network + API**
- Markets itself as a white-label telehealth platform for dermatology brands ("brand on top, clinical engine underneath"); describes image capture, structured dermatology intake, asynchronous provider review, condition-specific pathways (acne, eczema, rosacea, hyperpigmentation, psoriasis, hair loss are named as teledermatology-suited); embedded checkout, custom domains, e-commerce storefront, subscription billing and pharmacy connectivity. Certifications claimed: HIPAA, SOC 2 Type II, ISO 27001, LegitScript. No pricing, clinician count or international coverage is stated. — [MDI dermatology white-label guide (2026)](https://mdintegrations.com/md-integrations-blog/the-best-white-label-telehealth-platform-for-dermatology-brands-2026-guide)
- "Integrate with us via our simple API and use our white labeled apps for a branded customer experience." — [MDI solutions](https://mdintegrations.com/solutions)
- Public developer docs exist. The API reference covers partners, cases, patients, offerings and questionnaires; guides cover offerings, forms, automations, branding and commerce integrations; access goes through a "Contact and Access Request" page (i.e. not open self-serve). — [MDI docs](https://docs.mdintegrations.com/)
- Docs index shows: partner access-token auth; patient magic-link / verification-code flows; webhooks as HTTP POST JSON with optional HMAC-SHA256 signature, covering case, voucher, patient, prescription, charges, video-consult and clinician events; sandbox test endpoints (create sandbox encounters/patients/messages); case webhooks that flag synchronous vs asynchronous care; video consult events (meeting, recording, transcript); patient-app/portal/embeddable-portal URL endpoints; a multi-language patient app (changelog); a "Shopify Checkout Extension Update" (2025 changelog) and Stripe payments; state/city metadata endpoints (US states). — [MDI docs index](https://docs.mdintegrations.com/llms.txt)

**Beluga Health — physician-led clinical infrastructure**
- Clinical, compliance, prescribing and pharmacy routing behind the partner's brand; "No merchant lock-in. No forced pharmacy. No revenue cut."; "hundreds" of partner brands; 70+ visit types; physician coverage in all 50 states and DC (availability varies by state); HIPAA and LegitScript certified; partner can run intake/checkout on its own stack or have Beluga host it on a subdomain; API docs are provided on request via a contact form. — [Beluga Health](https://www.belugahealth.com/)
- Pricing structure (no dollar amounts published; set on a 30-minute scoping call): flat fee per async visit tiered by monthly volume, with dermatology explicitly listed under async; sync visits priced separately; one-time integration fee "fully applied to your future visit volume"; flat monthly platform fee covering API access, dashboard and Slack support; pharmacy at pass-through cost; no cut of customer revenue. — [Beluga pricing](https://www.belugahealth.com/pricing)
- A consent form of a Beluga client describes asynchronous telemedicine visits with a Beluga practitioner via Bask (a third-party storefront/intake platform). — [Trimi consent to telehealth](https://trytrimi.com/consent-to-telehealth)

**OpenLoop Health — white-label telehealth operating system**
- Over 2,000 clinicians licensed across all 50 states, 35+ specialties; dermatology is listed as a clinical program; white-label delivery under the client's brand; "Launchpad" builds a branded site, intake and patient portal in as little as 24 hours; claims 400+ virtual-care brands and 1M+ patients per month; HIPAA, NCQA accreditation and LegitScript badges; pricing not published and varies by services. — [OpenLoop Health](https://openloophealth.com/)
- Partner API: surface is /v0.1 with no SDKs yet; a staging environment acts as sandbox (credentials exchanged for a token); the partner starts the patient's clinical workflow (create patient, submit program intake, checkout session, scheduling, refills) and OpenLoop runs clinical review and fulfilment ("you do not orchestrate the clinical workflow"); order status arrives only via signed prescription webhooks (prescription.created / ordered / shipped / cancelled); an MCP server exposes the same surface. — [OpenLoop Partner API docs](https://openloop.mintlify.app/)
- G2 lists no OpenLoop pricing. — [G2](https://www.g2.com/products/openloop/pricing)

**Wheel — enterprise care-orchestration platform**
- Current positioning: "Horizon" enterprise care orchestration platform, a nationwide clinician network, 9M+ completed visits, 100+ treatment areas; featured programs are weight management, menopause, sexual health, urgent/everyday care, cardiometabolic and a longevity offering ("Pathway by Wheel"). Dermatology is not mentioned on the homepage; no public docs link (only API Terms of Use); pricing via sales. Targets consumer health, wearables, payers, retail/pharmacy and pharma. — [Wheel](https://www.wheel.com/)
- Third-party description: usage-based per-consult pricing plus platform access, with rates, minimums and setup fees unpublished. — [FitGap](https://us.fitgap.com/products/060685/wheel)

**SteadyMD — clinician workforce + APIs, now a DocGo company**
- "A DocGo company"; hundreds of board-certified doctors and nurse practitioners; all 50 states; phone, messaging and video, async and sync; 200k+ telehealth visits a month, 24/7; listed specialties are urgent care, primary care, family medicine, weight management and "other specialties" (dermatology not named); a Telehealth APIs page exists but no public developer docs or pricing. — [SteadyMD](https://www.steadymd.com/)
- DocGo's acquisition of SteadyMD was reported by MobiHealthNews (date not captured in this research). — [MobiHealthNews](https://www.mobihealthnews.com/news/docgo-acquires-steadymd)

**Truepill / LetsGetChecked — pharmacy and diagnostics infrastructure**
- LetsGetChecked completed its acquisition of Truepill in October 2024; Truepill operates as a wholly owned subsidiary. — [Business Wire](https://www.businesswire.com/news/home/20241001340533/en); [MobiHealthNews](https://www.mobihealthnews.com/news/letsgetchecked-finalizes-acquisition-truepill)
- A May 2025 item reports the launch of "Fuze Health" uniting Truepill, LetsGetChecked and Alto (from a search summary of trade press; not verified on a primary source). — [Mediformatica tag page](https://www.mediformatica.com/tags/letsgetchecked)

**Teladoc Health and Amwell — enterprise, gated**
- Teladoc lists dermatology at USD 89 per review for self-pay patients (consumer price, per search summary of its help centre). — [Teladoc dermatology FAQs](https://www.teladochealth.com/helpcenter/article/dermatology-faqs)
- Third-party API catalogues describe Teladoc's developer surface as partner-gated (Solo External API, API-key auth) with no public developer portal, and Amwell's Converge REST/FHIR API, SDKs (iOS, Android, web) and sandbox as sitting behind a partner login. — [apis.io Teladoc](https://apis.io/providers/teladoc/); [apis.io Amwell](https://apis.io/providers/amwell/)
- Teladoc's partner page covers "connected care partners" (device/programme partners), not developer access. — [Teladoc connected care partners](https://www.teladochealth.com/organizations/connected-care-partners)

**Babylon / eMed — DEFUNCT as Babylon**
- Babylon's US entities filed Chapter 7 in August 2023 and its UK business was sold to eMed Healthcare UK. Not a candidate API provider. — [Fierce Healthcare](https://www.fiercehealthcare.com/digital-health/babylon-closes-us-business-lays-employees-after-mindmaze-take-private-deal-collapses); [MobiHealthNews](https://www.mobihealthnews.com/news/babylon-health-sells-majority-uk-assets-emed)

**Software-only layers (no clinicians supplied)**
- Healthie: Essentials USD 49.99/month, Plus USD 129.99, Group USD 149.99+ (USD 50/month per extra clinician), Enterprise custom with white labelling and API access; API access is an add-on with "additional fees apply"; HIPAA and SOC 2 compliant. — [Healthie pricing](https://gethealthie.com/pricing)
- Canvas Medical: Builder USD 4,000/month (first 1,000 monthly active patients, unlimited API calls, 8-week onboarding); Enterprise by quote; minimum subscription fee applies and contracts are generally two-year initial terms; US certifications (ONC, HITRUST, Surescripts, DEA EPCS). — [Canvas pricing](https://canvasmedical.com/pricing)
- Akute Health: Launch USD 100/month (1 clinician, 50 patients), Essentials USD 300, Premium USD 550; API keys only on the custom-quoted Developer plan, which also offers a white-label patient portal; e-prescribing and telemedicine included. — [Akute pricing](https://akutehealth.com/pricing)
- Medplum (open source, FHIR): Free USD 0 for prototyping; Production from USD 2,000/month; Premium from USD 6,000/month; Enterprise custom, hosted or self-hosted; SOC 2 Type II and HITRUST e1 for its hosted platform; provides no clinicians. — [Medplum pricing](https://www.medplum.com/pricing)
- Doctolib: telehealth was built on Vonage's video API (2020 coverage), and a 2019 report put its teleconsultation add-on at EUR 79/month for practitioners; this is a practitioner-side scheduling product, and no partner API for third-party consumer apps was found. — [UC Today](https://www.uctoday.com/unified-communications/cpaas/vonage-video-api-supports-doctolib-telehealth/); [TechCrunch](https://techcrunch.com/2019/01/16/doctolib-details-how-telemedicine-appointments-work/amp/)

### Inferences
- For the US market, the practical shortlist for "dermatologist behind my brand via API" is MD Integrations, Beluga and OpenLoop. MDI is the most developer-transparent (public reference, sandbox endpoints, webhooks, Shopify checkout extension, explicit dermatology marketing). Beluga's commercial model (flat per-visit fee, flat platform fee, integration fee credited to volume, no revenue share) is the most small-brand-friendly as described. OpenLoop is the most turnkey but its API is early (v0.1, no SDKs) and oriented around prescription programmes.
- These networks are built around prescribing workflows (visit leads to an Rx routed to a pharmacy). The platform's use case, advice on a cosmetic routine without prescribing, is atypical for them; a "consult-only, no Rx" dermatology visit type would need to be scoped with the vendor. Clinicians reviewing async dermatology cases at these vendors may be nurse practitioners or non-dermatologist physicians rather than board-certified dermatologists; the vendor pages read do not specify, so this must be asked directly.
- Wheel, SteadyMD, Teladoc and Amwell are enterprise-oriented: no public docs or pricing, and none foregrounds dermatology. They are unlikely fits for a small Colombian-operated store.
- Software-only platforms (Healthie, Akute, Medplum, Canvas) only make sense if the company contracts its own dermatologists (e.g. Colombian or other Spanish-speaking dermatologists) and needs a compliant chart, intake, messaging and video layer. Healthie and Akute are affordable at the entry level but gate API access to custom or enterprise plans; Medplum is the only one with a free tier and self-hosting; Canvas is priced out for a small company.

### Gaps
- Not researched within budget: Doctor On Demand (Included Health), Kry/Livi, Zava, Medici, Elation, Zocdoc API, Practo. One search summary noted that insurer Alan partners with Kry's Livi for teleconsultations, which implies a partner channel, but no API details were found. No claims should be made about the others.
- Per-consult prices at MDI, Beluga, OpenLoop, Wheel and SteadyMD: not published anywhere official. A G2 "USD 35/month" figure attributed to MD Integrations appears to describe a different product and should be ignored. — [G2](https://www.g2.com/products/md-integrations/pricing)
- Whether MDI, Beluga or OpenLoop staff async dermatology with board-certified dermatologists versus general clinicians: not stated.
- MDI clinician count and exact state coverage: not stated on the pages read.
- Current status of Truepill's telehealth/clinician offering under LetsGetChecked/Fuze Health: not verified on a primary source.
- Exact date of DocGo's acquisition of SteadyMD: not captured.
- Canvas third-party figures (Clinic USD 499 / Builder USD 3,950 / Enterprise USD 9,950 on Capterra) conflict with the official USD 4,000 Builder price; use the official page. — [Capterra](https://www.capterra.com/p/248163/Canvas/pricing/)

## Which have real international coverage vs. US-only? Which cover Latin America or Spanish speakers?

### Takeaway
Every clinician-network API found (MD Integrations, Beluga, OpenLoop, Wheel, SteadyMD, DermatologistOnCall) is US-only, because it is built on US state licensure. The only human-dermatologist service found that describes itself as global and has a Spanish-language site is First Derm; the AI APIs (Autoderm, Skinive, Haut.AI, Perfect Corp) are geography-agnostic software, and Skinive lists Spanish and Portuguese. No provider examined advertises a Latin America clinician network.

### Cited Findings
- First Derm describes its service as "available globally" and offers its site in English, Swedish, Spanish, Norwegian, German and Italian; prices are quoted in USD, GBP and EUR. — [First Derm](https://www.firstderm.com/api/)
- Skinive's API supports Spanish and Portuguese among nine listed languages, with others on request. — [Skinive for developers](https://skinive.com/for-developers/)
- Autoderm's regulatory footprint is European/UK (CE Class I under MDD, MHRA registration) with FDA clearance pending; partners named are Swedish and German. — [Autoderm](https://autoderm.ai/)
- Haut.AI names Grupo Boticario (Brazil) among the brands using it. — [Haut.AI](https://haut.ai/)
- Miiskin's provider pages are organised by US state and link to a Mexican website without further detail. — [Miiskin PRO plans & pricing](https://miiskin.com/pro/plans-pricing)
- MD Integrations exposes US state/city metadata endpoints and documents a multi-language patient app; no non-US coverage is stated. — [MDI docs index](https://docs.mdintegrations.com/llms.txt)
- Beluga: physician coverage in all 50 states and DC. — [Beluga Health](https://www.belugahealth.com/)
- OpenLoop: clinicians licensed across all 50 states. — [OpenLoop Health](https://openloophealth.com/)
- SteadyMD: all 50 states. — [SteadyMD](https://www.steadymd.com/)
- DermatologistOnCall: licensed in all 50 states and DC. — [DermatologistOnCall](https://dermatologistoncall.com/partners/health-plans)
- Babylon's former UK business now operates as eMed in the UK. — [MobiHealthNews](https://www.mobihealthnews.com/news/babylon-health-sells-majority-uk-assets-emed)

### Inferences
- Coverage map as supported by the pages read: US-only clinician networks = MDI, Beluga, OpenLoop, Wheel, SteadyMD, DermatologistOnCall, Teladoc/Amwell (as partner channels). Global consumer-facing human derm opinions = First Derm. Global software/AI (no clinicians) = Autoderm, Skinive, Haut.AI, Perfect Corp, Medplum. US-oriented software = Healthie, Akute, Canvas.
- Latin America: none of the providers read publishes a LatAm dermatologist network. The partial signals are Miiskin's Mexican site, First Derm's Spanish site and Skinive's Spanish/Portuguese support. For Colombia and wider LatAm, a local telemedicine provider or directly contracted dermatologists (on a software-only layer) is likely required; the dedicated LatAm researcher should confirm.
- A US clinician-network vendor could serve US Spanish-speaking customers only if it staffs Spanish-speaking clinicians; MDI's multi-language patient app suggests UI localisation but says nothing about clinician language.

### Gaps
- Spanish-speaking clinician availability at any US network: not published.
- Europe/UK/India/LatAm consumer telehealth players on the checklist (Kry/Livi, Zava, Doctolib partner programmes, Practo) were not examined in enough depth to state coverage or partner terms.
- Whether First Derm legally limits service in any country, and the language of responses: not confirmed.

## For each: public developer docs URL, sandbox/self-serve vs. sales contract, and typical published pricing

### Takeaway
Truly self-serve (sign up, get a key, published price) exists only for AI and software layers: Autoderm (free trial, USD 100/month for 100 detections), Medplum (free tier), and entry plans of Healthie and Akute (without API). Clinician-network APIs have public or semi-public docs (MDI, OpenLoop) but credentials and prices require a sales conversation.

### Cited Findings

| Provider | Docs / entry URL | Self-serve or sales | Published pricing | Source |
|---|---|---|---|---|
| Autoderm | docs.autoderm.ai | Self-serve "Start Free" | Free 5 detections; USD 100/mo incl. 100, then USD 1.00/call; Enterprise custom | [Pricing](https://autoderm.ai/pricing) |
| Skinive | skinive.com/for-developers/api-description/ | Demo call | From EUR 400/month, usage-based | [Developers](https://skinive.com/for-developers/) |
| Haut.AI | None public found | Sales ("Request Pricing"); SaaS with Shopify connector | Usage-based, undisclosed | [Haut.AI](https://haut.ai/) |
| First Derm | None found | Email hello@firstderm.com | Consumer from USD 34.95; partner earns USD 8 per paid consult | [Partners](https://www.firstderm.com/partners/) |
| Miiskin PRO | None found (web widget) | Demo; pay-per-use onboarding | USD 10 usage fee per consult (per comparison page); no monthly fee | [Miiskin](https://miiskin.com/telehealth/teledermatology/software-companies-providers) |
| DermatologistOnCall | None found | Partnerships team | Typical visit about USD 95 | [Partners](https://dermatologistoncall.com/partners/health-plans) |
| MD Integrations | docs.mdintegrations.com | Access request; sandbox endpoints exist | None published | [Docs](https://docs.mdintegrations.com/) |
| Beluga Health | On request (belugahealth.com/contact?topic=api-docs) | 30-minute scoping call | Structure only: per-visit + flat monthly + integration fee credited to volume | [Pricing](https://www.belugahealth.com/pricing) |
| OpenLoop | openloop.mintlify.app | Sales; staging environment with issued credentials | None published | [Docs](https://openloop.mintlify.app/) |
| Wheel | No public docs (API Terms of Use only) | Sales | None published | [Wheel](https://www.wheel.com/) |
| SteadyMD | No public docs | Sales | None published | [SteadyMD](https://www.steadymd.com/) |
| Teladoc / Amwell | Partner-gated portals | Enterprise partnership | Teladoc consumer derm USD 89 per review | [apis.io Teladoc](https://apis.io/providers/teladoc/); [apis.io Amwell](https://apis.io/providers/amwell/) |
| Healthie | API is paid add-on / Enterprise | Self-serve plans; API via sales | USD 49.99 / 129.99 / 149.99+ per month; API extra | [Pricing](https://gethealthie.com/pricing) |
| Akute | API on Developer plan | Self-serve plans; API via quote | USD 100 / 300 / 550 per month | [Pricing](https://akutehealth.com/pricing) |
| Canvas Medical | SDK and FHIR API included in plans | Sales; 2-year terms typical | Builder USD 4,000/month | [Pricing](https://canvasmedical.com/pricing) |
| Medplum | medplum.com docs / GitHub | Self-serve free tier | USD 0; from USD 2,000/mo; from USD 6,000/mo | [Pricing](https://www.medplum.com/pricing) |

- Healthie offers a 14-day free trial on paid plans (page title). — [Healthie pricing](https://gethealthie.com/pricing)
- Comparison sites advise verifying per-consult rates, minimums, setup fees, integration scope, pharmacy/lab add-ons, clinical governance and exit/data-portability terms before signing with a clinician network. — [rfp.wiki Wheel comparison](https://www.rfp.wiki/specialty-industries/healthcare-life-sciences/healthcare/virtual-care-solutions/wheel/mdlive)

### Inferences
- A prototype can be built today without any contract using Autoderm's trial (AI triage) and Medplum's free tier (data layer); anything involving a licensed human clinician requires at least one sales conversation.
- Consumer price anchors for a single async dermatology opinion sit at roughly USD 35–95 (First Derm from USD 34.95; Miiskin USD 39–79; Teladoc USD 89; DermatologistOnCall about USD 95). Wholesale per-visit fees from Beluga/MDI/OpenLoop are unknown but would need to sit below these for a resale margin.

### Gaps
- Whether Medplum's Free tier includes a BAA (needed for real US patient data): the pricing page is unclear.
- Healthie sandbox availability and API add-on price: not on the pricing page.
- Rate limits, SLAs and data-residency options for all providers: not collected.

## Which are realistic for a small e-commerce company (low minimums) vs. enterprise-only?

### Takeaway
Realistic now: First Derm referral (zero cost, global, Spanish site), Autoderm API (USD 100/month), Haut.AI or Perfect Corp for cosmetic analysis on Shopify, and Miiskin if the brand brings its own dermatologists. Realistic with a sales process and US-only scope: Beluga and MD Integrations, then OpenLoop. Enterprise-only or out of scope: Wheel, SteadyMD, Teladoc, Amwell, Canvas, DermEngine, DermatologistOnCall's health-plan channel; Apostrophe and Babylon no longer exist.

### Cited Findings
- First Derm partner program: no setup cost, USD 8 per paid consultation, uncapped. — [First Derm partners](https://www.firstderm.com/partners/)
- Autoderm Basic: USD 100/month with reseller and customer-portal rights. — [Autoderm pricing](https://autoderm.ai/pricing)
- Miiskin: no upfront costs, no charge without platform activity. — [Miiskin PRO plans & pricing](https://miiskin.com/pro/plans-pricing)
- Beluga: flat monthly platform fee that does not scale with seats or volume, integration fee credited against future visits, no revenue cut, "hundreds" of partner brands. — [Beluga pricing](https://www.belugahealth.com/pricing); [Beluga Health](https://www.belugahealth.com/)
- MD Integrations argues brands can launch in weeks rather than building clinical networks over years, and documents a Shopify checkout extension. — [MDI guide](https://mdintegrations.com/md-integrations-blog/the-best-white-label-telehealth-platform-for-dermatology-brands-2026-guide); [MDI docs index](https://docs.mdintegrations.com/llms.txt)
- OpenLoop claims 400+ virtual-care brands and a Launchpad that can stand up a branded site in as little as 24 hours. — [OpenLoop Health](https://openloophealth.com/)
- Wheel targets payers, retail/pharmacy, pharma and enterprise consumer health and describes its product as an "enterprise care orchestration platform". — [Wheel](https://www.wheel.com/)
- Canvas requires a USD 4,000/month minimum and typically a two-year initial term. — [Canvas pricing](https://canvasmedical.com/pricing)
- DermatologistOnCall's partner page targets health plans. — [DermatologistOnCall](https://dermatologistoncall.com/partners/health-plans)
- Apostrophe was discontinued in March 2025. — [Fierce Healthcare](https://www.fiercehealthcare.com/telehealth/hims-hers-shutters-apostrophe-favor-its-own-tele-dermatology-offerings)

### Inferences
- Integration complexity, lowest to highest (author's assessment from the documented integration surfaces):
  1. Referral link / co-branded landing page to First Derm (hours; no PHI handled by the store).
  2. Cosmetic AI skin analysis embedded in Shopify (Haut.AI connector or Perfect Corp SDK; days).
  3. Autoderm or Skinive API call from the routine app (days; brings medical-device and health-data obligations, including GDPR for EU users).
  4. Miiskin widget or a software-only layer (Healthie, Akute, Medplum) with the company's own contracted dermatologists (weeks; the company carries clinician contracting, licensure and malpractice questions).
  5. Full clinician-network API (MDI, Beluga, OpenLoop) with intake, case creation, webhooks and a patient portal (weeks to months; US-only; contract, fees and LegitScript-style compliance review).
- A staged approach fits the company's size and geography: start with a referral/co-brand partner that works globally and in Spanish, add cosmetic AI analysis for routine personalisation, and only contract a US clinician network if US volume justifies the fixed fees. Latin American coverage will most likely come from a regional provider identified by the LatAm researcher.
- Because the store operates from Colombia and sells internationally, the lowest-risk design keeps health data with the clinical partner (redirect or embedded partner portal) rather than in Shopify, which is not a HIPAA-covered environment by default. This is a general compliance inference, not a finding from a source read here.

### Gaps
- Actual minimum commitments at Beluga, MDI and OpenLoop (monthly platform fee amounts, integration fee size): unknown until quoted.
- Whether any US clinician network will contract with a non-US (Colombian) entity: not addressed on any page read.
- Evidence of beauty/skincare retailers (beyond Walgreens-DermatologistOnCall, the apparent Boots-First Derm link, and Musely's own pivot) integrating third-party teledermatology in 2025–2026: none found.
- Providers on the requested checklist left unverified and therefore unranked here: SkinVision, Skin Analytics, Dermatica, Klira, Honeydew, Curology, Dermavision, Doctor On Demand, Kry/Livi, Zava, Medici, Elation, Zocdoc, Practo.
