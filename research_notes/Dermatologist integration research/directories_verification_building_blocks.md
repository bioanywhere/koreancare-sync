# Global dermatologist directories, licence-verification sources, and marketplace building blocks (state: late November 2026)

Reading conventions used throughout:
- **[OFFICIAL]** = read on the vendor's / regulator's own page in this session.
- **[3P]** = third-party source (review site, blog, aggregator); treat as indicative only.
- **[SNIPPET]** = taken from a search-result summary of an official page, not from a full read of the page; verify before relying on it.
- Anything in "Inferences" is my reasoning, and anything in "Gaps" was not confirmed. Prices not listed here were not found; none are invented.
- Latin American registries (RETHUS etc.) and Doctoralia are out of scope (other researcher).

---

## 1. Directories and registries outside Latin America; how many dermatologists exist

### Takeaway
There is no global dermatologist API. Free, machine-readable sources exist only for the US (NPPES NPI API) and France (Annuaire Santé FHIR API); the UK (GMC) sells a daily bulk download for £815/yr + VAT, Australia (Ahpra PIE) sells contract-based API access with a ~A$4,000 set-up fee, and most other countries offer only a manual web lookup. The best current workforce figure is ~175,600 dermatologists worldwide (ILDS Skin Health Observatory, 2026), with density ranging from 0.37 per 100k in low-income to 5.05 per 100k in high-income countries.

### Cited Findings

**Global workforce counts**
- The ILDS "Skin Health Observatory" study (with L'Oréal Dermatological Beauty; published in JAMA Dermatology 2026, preprint Feb 2026) collected reports from 158 countries: 169,366 reported dermatologists, plus an estimated 6,267 in the 39 non-responding countries, for a global estimate of 175,633 (95% PI 173,598–177,668). — [medRxiv preprint](https://www.medrxiv.org/content/10.64898/2026.02.06.26345759v1.full.pdf); [JAMA Dermatology DOI](https://doi.org/10.1001/jamadermatol.2026.3112)
- Mean density across responding countries is 2.66 dermatologists per 100,000; country-level range 0 to 13.96 per 100,000 (Greece highest; nine countries reported zero dermatologists). — [medRxiv preprint](https://www.medrxiv.org/content/10.64898/2026.02.06.26345759v1.full.pdf)
- By income group: mean 0.37 per 100,000 in low-income countries vs 5.05 per 100,000 in high-income countries. — [medRxiv preprint](https://www.medrxiv.org/content/10.64898/2026.02.06.26345759v1.full.pdf)
- WHO African region averages 0.26 per 100,000 (about one dermatologist per 383,000 people). — [Practical Dermatology](https://practicaldermatology.com/news/global-study-maps-wide-disparities-in-access-to-dermatologic-care/2488213/) [3P summary of the study]
- The study's "sufficiency" benchmark is 5.63 per 100,000; only 27 countries (17%) meet it. No country in the WHO African or South-East Asian regions meets it; 51% of European-region countries do. — [medRxiv preprint](https://www.medrxiv.org/content/10.64898/2026.02.06.26345759v1.full.pdf); [Healio](https://www.healio.com/news/dermatology/20260916/global-gaps-more-than-40-of-countries-have-poor-access-to-dermatologic-care)
- 79% of dermatologists work in urban settings; 62% of reported dermatologists are female; 21% of responding countries have no dermatology training programme. — [medRxiv preprint](https://www.medrxiv.org/content/10.64898/2026.02.06.26345759v1.full.pdf); [Practical Dermatology](https://practicaldermatology.com/news/global-study-maps-wide-disparities-in-access-to-dermatologic-care/2488213/)
- Limitation: figures were supplied by national dermatology society leaders and are sometimes estimates rather than audited workforce statistics. A public "Skin Observatory Data Explorer" dashboard holds per-country values. — [HealthDay](https://www.healthday.com/healthpro-news/skin-health/considerable-global-disparities-found-in-access-to-dermatological-care)
- Individual country data points reported in coverage of the study: Australia 2.38 per 100,000 (more than 600 dermatologists); Japan more than 7,000; Ethiopia about 200; Niger 18. — [Medical Republic](https://www.medicalrepublic.com.au/?p=129800); [London Dermatology Centre blog](https://www.london-dermatology-centre.co.uk/blog/dermatologist-statistics-worldwide/) [3P]
- Saudi Arabia had 2,678 practising dermatologists (7.82 per 100,000) as of September 2020. — [Human Resources for Health, 2022](https://doaj.org/article/f98b065cd9c141acbda387b3c66640a8)

**United States**
- NPPES NPI Registry API: the only active version is 2.1, at `https://npiregistry.cms.hhs.gov/api/?version=2.1`; versions 1.0 and 2.0 are retired. It returns JSON, at most 200 results per request, and `skip` can page up to 1,000 further records (1,200 records maximum per query). A `taxonomy_description` search parameter is supported. — [rOpenSci npi package docs](https://docs.ropensci.org/npi/); [CMS API page (JS-rendered, not readable by fetch)](https://npiregistry.cms.hhs.gov/api-page) [3P documentation of an official API]
- The NPPES API is a public per-record query interface and does not provide bulk export through the API (bulk is a separate downloadable file). — [Brown BCBI dataset notes](https://docs.bcbi.brown.edu/codiac-for-health/ursa-ri/datasets/national-plan-and-provider-enumeration-system-nppes)
- FSMB DocInfo (docinfo.org) is a free public physician search tool. — [FSMB statement](https://www.fsmb.org/siteassets/advocacy/pdf/2020-3-16-pdc-statement.pdf/)
- FSMB Physician Data Center (PDC) offers API integration, managed file transfer and a documents portal; API usage is billed against the user's active PDC contract and pricing is by enquiry (pdc@fsmb.org), not published. A Swagger spec is public. — [FSMB API and File Transfers](https://www.fsmb.org/api-file-transfers/); [FSMB PDC](https://www.fsmb.org/PDC); [PDC Swagger](https://services-pdc.fsmb.org/swagger/v1/swagger.json); [fsmb/pdc-api on GitHub](https://github.com/fsmb/pdc-api)
- ABMS Solutions sells CertiFACTS Online, covering more than 900,000 medical professionals; no public price was found. — [Vendr listing](https://www.vendr.com/marketplace/abms-solutions) [3P]

**United Kingdom**
- GMC "Download our registers" service: standard licence £815 per year + VAT (£978 inc. VAT); files regenerated every morning at 02:00; subscribers can download the full register or only records changed in the previous 24 hours. — [GMC download service](https://www.gmc-uk.org/registration-and-licensing/our-registers/download-the-register); [GMCSI order form](https://www.gmc-uk.org/cdn/documents/mrds-gmcsi-order-form-license-agreement-v4_8_pdf-113470955.pdf) [SNIPPET]
- The standard GMC licence limits use to validating registration status and research and forbids republication/redistribution; a separate, enquiry-only "republication" licence exists (price not published) and the GMC reviews intended use. — [GMCSI order form](https://www.gmc-uk.org/cdn/documents/mrds-gmcsi-order-form-license-agreement-v4_8_pdf-113470955.pdf) [SNIPPET; the snippet cites an older form version]
- No official GMC bulk/query API was found; the documented routes are per-doctor web lookup pages and the file download. — [GMC download service](https://www.gmc-uk.org/registration-and-licensing/our-registers/download-the-register); [GMC checks for employers](https://www.gmc-uk.org/registration-and-licensing/the-medical-register/a-guide-to-the-medical-register/checks-for-employers)

**Australia**
- Ahpra Practitioner Information Exchange (PIE): API access carries a one-off installation fee of A$4,000 (browser access A$800), a support fee of A$1,000 per service per year (browser A$200), plus a data-usage fee for Find/Alert; fees are cost-recovery. The page was last reviewed June 2023. — [Ahpra PIE](https://www.ahpra.gov.au/Registration/Employer-Services/Practitioner-information-exchange.aspx) [SNIPPET]
- PIE requires prior approval and a legal contract with Ahpra; the API is a SOAP web service returning XML; queries require the practitioner's Ahpra registration number; data is limited to the public register (National Law s.225), no contact details; overseas organisations may apply subject to Ahpra approval. — [Ahpra PIE FAQ](https://www.ahpra.gov.au/Registration/Employer-Services/Practitioner-information-exchange/PIE-FAQ.aspx) [SNIPPET]

**France (EU example with a real API)**
- The Agence du Numérique en Santé publishes a public FHIR R4 API over the Annuaire Santé (RPPS + FINESS); a new version has been live since April 2025. Only data designated freely accessible by the 18 April 2017 RPPS order is exposed, and reuse is subject to a reuse charter. — [esante.gouv.fr announcement](https://esante.gouv.fr/actualites/nouvelle-version-api-fhir-donnees-acces-public-annuaire-sante); [data.gouv.fr API listing](https://www.data.gouv.fr/dataservices/api-fhir-annuaire-sante)
- Access needs a free API key obtained from the ANS Gravitee portal, sent in an `ESANTE-API-KEY` header. — [omnistate/annuaire-sante package](https://packagist.org/packages/omnistate/annuaire-sante) [3P]
- Bulk extracts are also published; the legacy RPPS zip extract is being discontinued at end of 2026 in favour of a newer extraction. — [data.gouv.fr dataset](https://www.data.gouv.fr/fr/datasets/6aaace635061abc0468090bb/)

**India**
- The NMC's Indian Medical Register is a free public web search (name, registration number, year, State Medical Council; includes a blacklisted-doctor search) with no login. No public API was found. Coverage has gaps (one mirror says data runs to 2021 and NMC notes the data is being updated); guides advise confirming with the State Medical Council. — [MedBound Times guide](https://www.medboundtimes.com/medicine/verify-doctor-registration-india); [Indian Medical Register mirror](https://nmcn.org.in/) [3P]

**Canada**
- No official API was found for provincial colleges; third parties scrape/normalise the CPSO (Ontario) register (an unofficial Apify actor; a commercial weekly-updated CPSO-derived dataset). — [Apify actor](https://apify.com/hashem277/canada-healthcare-clinic-api); [Datarade listing](https://datarade.ai/search/products/physician-databases) [3P]

### Inferences
- **What NPPES does and does not verify (from prior knowledge, not re-verified this session):** an NPI is an administrative identifier. Taxonomy codes are self-selected by the provider (dermatology is 207N00000X, with sub-codes such as 207ND0101X MOHS surgery, 207ND0900X dermatopathology, 207NP0225X paediatric dermatology, 207NS0135X procedural dermatology). The licence number and state shown in an NPI record are self-reported and not validated against the state board, and an NPI does not prove an active licence, board certification or absence of sanctions. NPPES is therefore suitable as a free pre-fill / identity-anchor step, not as licence verification.
- A realistic free US verification chain is: NPI API (identity + claimed licence) -> state medical board lookup or FSMB DocInfo (licence status and actions, manual) -> ABMS Certification Matters (board certification, manual). Automating the last two requires a paid FSMB PDC contract, ABMS CertiFACTS, or a credentialing vendor (section 3).
- At 1,200 records per query, enumerating US dermatologists through the NPI API needs slicing by state/city/postal code; the monthly bulk NPPES file is the practical route for building a local index.
- For a small platform recruiting tens of dermatologists, per-country manual lookups with a screenshot/audit trail are feasible; paying £815/yr for GMC data or A$4,000+ for Ahpra PIE only makes sense once volume in those countries justifies it.
- The global total (~175k) implies the recruitable pool is tiny compared with general practice; Spanish/English-speaking supply sits mostly in the Americas and Europe, where density is highest.

### Gaps
- **Per-region densities (WHO regions) and per-country counts** (US, China, India, Brazil, Korea, Germany, UK) are in a figure/supplement of the ILDS study that could not be text-extracted; the Skin Observatory Data Explorer was not opened. No sourced figure was found for the US (commonly cited at roughly 12,000–13,000 practising dermatologists), India, China or South Korea.
- **CMS's own statement** on NPI data verification could not be read (the API page is JavaScript-rendered). The limits above come from third-party documentation.
- **State medical board lookups**: not individually researched; no evidence of a uniform API.
- **ABMS Certification Matters**: terms of use and whether it may be used for credentialing (ABMS historically directs organisations to paid CertiFACTS) were not confirmed; CertiFACTS price not found.
- **AAD "Find a Dermatologist"** and **British Association of Dermatologists** directories: no information on API, data licensing or member counts was retrieved. Both are understood to be member directories without public APIs (unverified).
- **ILDS and EADV**: no member-level directory or API was found; EADV membership counts not retrieved.
- **South Korea**: nothing found on a public specialist-verification lookup (Ministry of Health and Welfare licence check, HIRA, or Korean Dermatological Association) or dermatologist counts. Needs a Korean-language search.
- **Germany, Spain (CGCOM), Italy, Netherlands (BIG register)** and other EU national registers: not retrieved in this session. Spain's CGCOM is relevant to the brief (paying dermatologists in Spain) and should be covered separately if the Latin America researcher does not include it.
- **Canada**: no official statement found on CPSO/CPSBC/Collège des médecins data access; Royal College directory not confirmed.
- Ahpra fee figures date from a page last reviewed in 2023; the GMC licence wording comes from an older order-form version.

---

## 2. Commercial doctor-data and booking APIs

### Takeaway
None of the commercial provider-data vendors is a practical fit for a small non-US company: the enterprise datasets are quote-only (Definitive Healthcare median contract ~US$50k/yr) and are built for pharma/payer use, Doximity explicitly forbids database querying, and Healthgrades has no public API. Zocdoc is the only one with a published developer API, but access is partner-approved and US-only in practice.

### Cited Findings
- **Zocdoc** has a public developer platform ("Zocdoc for Developers", launched 2022) with sandbox and production environments and endpoints for providers, facilities and schedulable entities; partners can integrate through data feeds, the real-time search/availability/booking API, or a Zocdoc MCP server. — [Zocdoc announcement](https://www.zocdoc.com/about/news/zocdoc-launches-its-first-ever-public-api-platform-zocdoc-for-developers/); [Zocdoc API docs](https://api-docs.zocdoc.com/apis); [Zocdoc AI/LLM info page](https://www.zocdoc.com/about/ai-llm-info/)
- Zocdoc publishes no fee for API access and no approval/go-live timeline; practices pay a per-booking fee whose amount is not public. — [Nirmitee guide](https://nirmitee.io/blog/zocdoc-api-integration/) [3P]
- **Healthgrades**: no public developer API found; Healthgrades' own doctor search and booking is now powered by Zocdoc's Care Access Network (other named partners: Gemini, Yelp, Blue Shield of California, WellHive). — [Zocdoc AI/LLM info page](https://www.zocdoc.com/about/ai-llm-info/)
- **Doximity**: the API exists for partners to verify a user's identity through Doximity's verification engine (OAuth-style login); Doximity states "we do not allow broad querying of our database". — [Doximity documentation](https://www.doximity.com/documentation)
- **Definitive Healthcare**: no published tiers; priced per named user per year plus modules and data depth. Buyer-reported median is about US$50,150/yr (range roughly US$20,500–260,000). — [Vendr](https://www.vendr.com/marketplace/definitive-healthcare) [3P]
- **IQVIA OneKey**: sold as full-universe subscriptions, partial subsets or ad-hoc packages; price depends on client segment and data layout; no published price. — [IQVIA OneKey brochure 2026](https://www.iqvia.com/-/media/iqvia/pdfs/us/brochures/iqvia-onekey-product-description-brochure-2026.pdf); [Gartner listing](https://www.gartner.com/reviews/product/onekey)
- **Veeva / IQVIA**: under their partnership IQVIA data can be used in all Veeva applications including Veeva Network. — [Veeva–IQVIA partnership page](https://www.veeva.com/iqvia)

### Inferences
- These datasets answer "who are the dermatologists and where do they practise" for sales targeting; none of them constitutes licence verification, and none grants rights to republish profiles on a consumer site without a specific licence.
- For recruiting, the free NPI bulk file (US) plus national-society directories is a better starting list than any paid dataset at this company's scale.
- Zocdoc-style integration solves "book a US in-network dermatologist", which is a different product from "independently recruited dermatologists reviewing skincare routines"; it would be an alternative, not a building block.

### Gaps
- **Ribbon Health** (provider-directory API; reported in the trade press as acquired by H1), **H1**, **Veeva OpenData**, **Vitals/WebMD**, **Practo**: no pricing or API-access terms retrieved. All are understood to be sales-led (unverified). Practo has no confirmed public partner API.
- No vendor in this group was found to publish a small-business or self-serve tier.

---

## 3. Credential-verification-as-a-service

### Takeaway
The US credentialing platforms (Medallion, Verifiable, CertifyOS, Verisys, Modio, Andros) are built for US payer enrolment, are quote-only, and third-party data puts typical contracts in the tens of thousands of dollars per year; no international coverage was found for any of them. For non-US doctors the only productised primary-source-verification options found are DataFlow Group (about US$100 per document) and its sister TrueProfile.io, which do verify issuing authorities worldwide but are oriented to Gulf/Singapore regulators and migrating professionals.

### Cited Findings
- **Verifiable**: no published pricing; one directory lists "starting at US$20,000 per year" with per-provider packages; Vendr's buyer-reported median contract is US$147,767. — [Elion](https://www.elion.health/vendors/verifiable); [Vendr](https://vendr.com/marketplace/verifiable) [3P]
- **Medallion**: no published pricing; custom enterprise pricing; buyer-reported median contract about US$44,430–45,000/yr. — [G2](https://www.g2.com/products/medallion/pricing); [Vendr via CB Insights comparison](https://cbinsights.com/compare/medallion-vs-verifiable); [rfp.wiki](https://www.rfp.wiki/specialty-industries/healthcare-life-sciences/healthcare/healthcare-provider-network-management-software/medallion/certifyos) [3P]
- **CertifyOS**: no official per-provider or tiered list prices on its site. In September 2026 it launched a national shared credentialing programme with UnitedHealthcare, Cigna and Centene (i.e. a US payer focus). — [rfp.wiki](https://www.rfp.wiki/specialty-industries/healthcare-life-sciences/healthcare/healthcare-provider-network-management-software/medallion/certifyos); [HIT Consultant](https://hitconsultant.net/2026/09/23/certifyos-launches-national-shared-credentialing-program-unitedhealthcare-cigna-centene/) [3P]
- Benchmark: US payers spend US$200–500 per provider per recredentialing cycle (internal cost, not a vendor price). — [HIT Consultant](https://hitconsultant.net/2026/09/23/certifyos-launches-national-shared-credentialing-program-unitedhealthcare-cigna-centene/)
- **Verisys (CheckMedic, FACIS)**: custom enterprise quotes only. Third-party estimates conflict: US$20–50 per provider per month for monitoring, or US$5–15 per person per month monitoring plus US$50–200 per provider per full credentialing transaction. — [rfp.wiki](https://www.rfp.wiki/specialty-industries/healthcare-life-sciences/healthcare/healthcare-provider-network-management-software/certifyos/verisys); [PayerReady](https://payerready.com/blog/credentialing-tracking-software-small-practices); [Carezano](https://carezano.com/legal-compliance-risk/verisys) [3P, unverified]
- **Modio Health (OneView)**: custom subscription, per-provider SaaS fee; estimates of US$50–100 per provider or a US$120/month entry price are unverified. — [rfp.wiki](https://www.rfp.wiki/specialty-industries/healthcare-life-sciences/healthcare/healthcare-provider-data-management-software/modio-health/madaket-health); [Spry](https://www.spryhealth.ai/blog/credentialing-software-healthcare-solutions) [3P]
- **Andros**: NCQA-certified CVO with a Credentialing API ("add providers and immediately start the credentialing process"); output via PDF, portal or API; no public pricing. — [Andros Credentialing API](https://andros.co/credentialing-api/); [Andros](https://andros.co/)
- **Mesh Verify**: a single API (plus no-code hosted flow and batch) for real-time professional-licence verification from "100+ government agencies"; healthcare practitioners are listed as a use case but its stated 100% coverage is for categories such as contractors and cosmetology; the site refers only to US licences; advertises free verifications / free trial; no price list. — [Mesh Verify](https://meshverify.com/) [OFFICIAL]
- **DataFlow Group** (international primary source verification): its own customer reference for Norway's Helsedirektoratet lists US$100 per document and US$80 for each additional document. Singapore's Ministry of Manpower FAQ lists SGD 105 + GST per document. UAE/Saudi applicant fees vary by regulator (roughly AED 300–900 or SAR 300–365 per document, per third-party guides). — [DataFlow customer reference](https://dataflowgroup.com/wp-content/uploads/2025/01/Customer-Reference-for-the-Helsedirektoratet-EN.pdf); [MOM FAQ](https://d1oi3s9sr6ymrv.cloudfront.net/wp-content/uploads/2023/09/04073504/2023-MOM-FAQ-EN.pdf); [Allocation Assist](https://www.allocationassist.com/dataflow-verification-cost/) [last item 3P]
- **TrueProfile.io** (DataFlow's member-facing platform): offers "API Integration" to partners and a Verification-as-a-Service offering; identity verification (TrueIdentity, via IDnow) is priced at US$59; document verification ("TrueProof") fees are shown to the candidate at request time; existing DataFlow reports transfer free. — [TrueProfile partner page](https://www.trueprofile.io/partner); [The Paypers](https://thepaypers.com/payments/news/trueprofileio-expands-into-identity-verification-with-idnow-solution); [DataFlow](https://dataflowgroup.com/why-do-you-need-to-transfer-your-dataflow-report-to-trueprofile-io/)

### Inferences
- None of the US platforms is priced or scoped for a platform onboarding a few dozen dermatologists, most of them outside the US. Their value (NCQA-grade files, payer enrolment, sanctions monitoring) is largely irrelevant to a non-insurance skincare-advice product.
- A proportionate approach is in-house verification: collect licence number + ID + diploma, check the national register manually (or via the free NPI/RPPS APIs), store evidence and a re-check date, and use an identity-verification vendor for the selfie/ID match. DataFlow/TrueProfile at roughly US$100 per document is a reasonable escalation path for countries without an online register.
- Mesh Verify is the only self-serve-looking API in the list, but its healthcare and non-US coverage is unproven; it should be tested against a real dermatologist licence before being counted on.

### Gaps
- No vendor published per-check prices; every figure above except DataFlow's US$100/document and TrueIdentity's US$59 is third-party.
- International coverage of Medallion, Verifiable, CertifyOS, Verisys, Modio and Andros was not confirmed either way; nothing found suggests they verify non-US licences.
- A report that Medallion acquired Andros appeared in one search summary without a primary source; unconfirmed.
- TrueProfile API documentation and per-verification pricing for business customers not found.
- Whether DataFlow will contract with a small private company (most clients are regulators) is unknown.

---

## 4. Scheduling

### Takeaway
Cal.com is no longer the obvious open-source choice: in April 2026 its core moved to a closed-source model, leaving a reduced MIT-licensed community edition (Cal.diy) and paid hosted plans from US$12/user/month with HIPAA listed from the Teams tier. Calendly's API and webhooks work for simple embeds, but plan gating is disputed between its own sources.

### Cited Findings
- **Cal.com plans** (official pricing page): Individuals free (one user); Teams US$12/user/month billed yearly or US$16 monthly; Organizations US$28/user/month yearly or US$37 monthly; Enterprise custom. Teams includes "custom APIs"; Organizations adds extended APIs; API v2 is the build surface. HIPAA compliance is listed for Teams, Organizations and Enterprise, not Individuals. — [Cal.com pricing](https://cal.com/platform/pricing) [OFFICIAL]
- The same page directs marketplaces and platforms to a separate product, "coss.com Scheduling", whose pricing is not listed there. — [Cal.com pricing](https://cal.com/platform/pricing) [OFFICIAL]
- Older/third-party descriptions of a "Platform Starter" tier (free, 25 bookings/month, US$0.99 per extra booking) and a US$2,499/month Scale tier could not be confirmed on the current page. — [Zeeg](https://zeeg.me/en/blog/post/cal-com-pricing); [meetergo](https://www.meetergo.com/en/magazine/cal-com-pricing) [3P, possibly outdated]
- **Licence change (flag):** in April 2026 Cal.com moved its commercial codebase to a private repository (previously AGPLv3), citing AI-related security concerns, and released Cal.diy under MIT as the open-source edition, without Teams, Workflows, Insights, SSO and API v1. Cal.diy self-hosting is "at your own risk"; existing self-hosters are offered access to a private on-prem repository. The last public image of the old code is v6.2.0 (2 March 2026). — [Cal.com blog](https://cal.com/blog/cal-diy-open-source-to-closed-source); [It's FOSS](https://itsfoss.com/news/cal-com-goes-proprietary/); [AlternativeTo](https://alternativeto.net/news/2026/4/cal-com-is-going-closed-source-with-a-major-shift-in-its-license-strategy/); [Pinggy](https://pinggy.io/blog/self_hosted_calendly_alternatives/)
- Cal.com lists a "BAA for HIPAA" app in its app store. — [Cal.com apps](https://cal.com/apps/baa-for-hipaa)
- **Calendly API**: Calendly's help centre (updated 20 March 2026) says GET/POST API calls work on any plan, but webhooks and Scheduling API endpoints require a paid plan (Standard, Teams, Enterprise or legacy Professional). A Calendly developer-community announcement says the Scheduling API (POST /invitees) and webhooks are now available on the Free plan, limited to 5 bookings per user per day and 50 requests per user per minute. The two official sources conflict. — [Calendly API overview](https://calendly.com/help/calendly-api-overview.html); contradicted by [Calendly community announcement](https://community.calendly.com/developer-faq-62/scheduling-api-post-invitees-and-webhooks-now-available-on-the-free-plan-6162)
- Calendly Standard is reported at US$10/user/month annual or US$12 monthly. — [Zeeg](https://zeeg.me/post/calendly-standard-plan) [3P]
- Healthcare-specific: Cliniko, Healthie and similar practice platforms include their own scheduling (see section 8).

### Inferences
- With only a handful of dermatologists, per-seat cost is trivial (5 practitioners on Cal.com Teams is about US$60–80/month); the real decision is whether practitioners manage availability in a hosted tool that is embedded in the Shopify storefront, or whether the platform builds a thin slot table itself on Vercel using Google/Microsoft calendar free/busy.
- Scheduling data for a "routine review" consult is low-sensitivity, but if the booking form captures skin conditions it becomes health data under GDPR/Colombian Law 1581, so the HIPAA-tier plan or a self-hosted option is the safer default.
- Cal.diy (MIT) can still be self-hosted and embedded freely, but it lacks team features and long-term maintenance is uncertain.

### Gaps
- **Acuity Scheduling** (Squarespace), **SimplyBook.me**, **Cronofy**, **Nylas** (scheduler/calendar API): no pricing, API or BAA facts retrieved this session. Acuity is understood to offer a BAA only on its top plan and Nylas/Cronofy to be usage- or account-priced (unverified).
- Whether Cal.com signs a BAA on Teams or only Enterprise, and coss.com Scheduling pricing, were not confirmed.
- Current Calendly list prices were not read from calendly.com.

---

## 5. Video

### Takeaway
Raw usage is cheap and nearly identical across vendors (about US$0.004 per participant-minute, i.e. roughly US$0.24 for a 30-minute two-person consult); the differentiator is the price of HIPAA/BAA coverage, which ranges from US$16.99/month (Whereby Embedded add-on) through US$500/month (Daily add-on, LiveKit Scale plan) to enterprise-only (Twilio editions, Vonage, Agora). Twilio Video is not deprecated: the end-of-life was reversed in October 2024.

### Cited Findings
- **Twilio Video status:** Twilio first extended Programmable Video's end-of-life to 5 December 2026, then reversed the decision; Video "will remain a standalone product" and the FAQ says it is fully supported and under active development. — [Twilio changelog (EOL extension)](https://static0.twilio.com/en-us/changelog/Extension-of-Twilio-Programmable-Video-End-of-Life-to-December-5-2026); [Twilio changelog (remains standalone)](https://static1.twilio.com/en-us/changelog/-twilio-video-will-remain-a-standalone-product); [Twilio Video FAQ](https://www.twilio.com/docs/video/faq); [BlogGeek.me](https://bloggeek.me/twilio-programmable-video-back/)
- **Twilio Video pricing:** US$0.004 per participant per minute; recordings US$0.004 per participant-minute; compositions US$0.01 per composed minute; storage US$0.00167 per GB per day after 10 GB free; listed as "HIPAA eligible". — [Twilio Video pricing](https://www.twilio.com/en-us/video/pricing) [OFFICIAL]
- **Twilio HIPAA:** HIPAA accounts (BAA) are available only with Twilio's Security or Enterprise Editions, and only for products on its HIPAA-eligible services list. — [Twilio HIPAA accounts docs](https://www.twilio.com/docs/iam/twilio-editions/hippa); [Twilio and HIPAA](https://www.twilio.com/en-us/hipaa)
- **Daily:** US$0.004 per participant-minute after 10,000 free participant-minutes per month; Healthcare (HIPAA + BAA) add-on US$500/month, applied for via a form and enabled per account. Recording is reported at US$0.01349/min by some sources and US$0.01 by others. — [Daily pricing](https://www.daily.co/pricing/video-sdk/); [Daily HIPAA docs](https://docs.daily.co/docs/guides/privacy-and-security/hipaa.md); [usagepricing.com](https://usagepricing.com/blueprint/daily) [prices via SNIPPET/3P]
- **Whereby Embedded:** HIPAA compliance and BAA are included at no extra cost on Enterprise plans, and available as a US$16.99/month add-on on the Build plan (purchased through sales). Features using Whereby-provided storage are not HIPAA-compliant; cloud recording must go to the customer's own S3 bucket. — [Whereby blog](https://whereby.com/blog/best-hipaa-compliant-video-call-apis/); [Whereby HIPAA setup docs](https://docs.whereby.com/whereby-101/faq-and-troubleshooting/hipaa-compliant-setup)
- **LiveKit Cloud:** Scale plan starts at US$500/month, includes 1.5M WebRTC participant-minutes, then US$0.0004 per minute; a BAA requires an eligible plan (Scale or higher), is not guaranteed, and covers LiveKit Cloud only (not self-hosted). — [LiveKit pricing](https://livekit.io/pricing); [LiveKit HIPAA docs](https://docs.livekit.io/deploy/admin/hipaa/); [LiveKit community](https://community.livekit.io/t/how-to-get-a-baa-signed-with-livekit-process-requirements-timeline/1297)
- **Zoom Video SDK:** priced per minute with 10,000 free minutes per month, then US$0.0035/min; Zoom states the SDK supports HIPAA compliance for customers with a BAA. Third-party sources disagree on packaging (pay-as-you-go vs "Build Platform" credit packs of US$100 or US$450/month) and on whether the BAA needs a healthcare plan or a US$500/month add-on. — [Zoom developer blog](https://developers.zoom.us/blog/video-sdk-fact-sheet/); [TRTC blog](https://trtc.io/blog/details/zoom-video-sdk-pricing-2026) [second 3P]
- **Healthie** bundles a "HIPAA-compliant Zoom integration at no additional cost" (see section 8). — [Healthie pricing](https://gethealthie.com/pricing)
- **Vonage Video API:** reported at US$0.0041 per participant-minute (higher tiers above 25 publishers); HIPAA compliance with BAA is "contact sales" on the pricing page and applies to US traffic only. — [Vonage pricing](https://www.vonage.com/communications-apis/video/pricing/); [Vonage HIPAA page](https://www.vonage.com/communications-apis/healthcare/hipaa-compliance/); [Front Desk Review](https://frontdeskreview.com/software/video-api/vonage-video/) [price 3P]
- **Agora:** BAA reported on enterprise plans; HD video about US$3.99 per 1,000 minutes. — [Fora Soft](https://www.forasoft.com/learn/telemedicine/articles-telemedicine/build-vs-buy-video-layer-cpaas) [3P only]
- **Doxy.me:** free tier and a Premium plan (reported at US$29–35 per user/month) and a Clinic plan (reported from US$50/month); public API documentation is reported as gated or absent. — [Doxy.me pricing](https://doxy.me/en/pricing/); [xpay agent-ready index](https://www.xpay.sh/agent-ready-index/doxy-me/) [prices and API status 3P]

### Inferences
- At this platform's likely volume (hundreds of consult-minutes a month), every vendor's usage fits inside a free tier or costs a few dollars; the BAA fee dominates total cost. Whereby Embedded (US$16.99/month add-on) is the cheapest confirmed BAA route, but it needs a sales contact.
- HIPAA only applies if US patients are treated by covered entities. For a Colombian operator serving international customers with non-US dermatologists, the binding regimes are more likely GDPR (EU/Spain users), Colombia's Law 1581/2012 and telehealth rules; a BAA is a useful proxy for vendor security posture, and a GDPR DPA with EU data residency may matter more. This is a legal question, not settled here.
- The simplest zero-integration option is to let each dermatologist use their own Doxy.me/Zoom link and store only the URL, at the cost of a fragmented user experience and no platform-side audit trail.

### Gaps
- Whether Programmable Video is on Twilio's current HIPAA-eligible services list: the pricing page says "HIPAA eligible" but the 2024 eligible-services PDF seen in search did not list it; the live list was not read.
- **100ms** and **Jitsi / Jitsi-as-a-Service (8x8)**: no pricing or BAA facts retrieved. Self-hosted Jitsi is open source (unverified this session), which shifts compliance entirely to the operator.
- **Zoom for Healthcare** plan pricing not retrieved.
- Vonage, Agora and Zoom per-minute figures come from secondary sources.
- Doxy.me's API/embedding capabilities need direct confirmation.

---

## 6. Secure chat / messaging and async photo review

### Takeaway
All mainstream chat APIs state HIPAA support but put the BAA on an upper tier: Stream on its Elevate plan (about US$599–675/month), Sendbird on quote-only Enterprise, CometChat on a "HIPAA-ready" tier with no public price. For a small volume of asynchronous photo reviews, a chat SDK is likely over-specified.

### Cited Findings
- **Stream Chat:** Stream's own blog says signing a BAA requires the Chat Elevate plan; trackers list Elevate at about US$599/month (annual) or US$675 monthly. — [Stream HIPAA chat blog](https://getstream.io/blog/hipaa-chat/); [Front Desk Review](https://frontdeskreview.com/software/chat-api/stream-chat/) [price 3P]
- **Sendbird:** HIPAA/BAA is reported on the quote-only Enterprise tier; published tiers are Starter US$399/month (US$349 annual) and Pro US$599 (US$499 annual); older comparisons cite US$499/US$749 at 10K MAU. — [Front Desk Review](https://frontdeskreview.com/software/chat-api/sendbird/); [Stream comparison](https://getstream.io/blog/sendbird-alternatives/) [3P; conflicting]
- **CometChat:** its pricing reference describes a HIPAA-ready tier that includes encryption, audit logging, BAA and certifications; no dollar figure found. — [CometChat pricing reference](https://www.cometchat.com/pricing.md)
- **Twilio Conversations:** declared HIPAA-eligible (with Programmable Chat and Sync) on 31 August 2020; a BAA still requires the Security or Enterprise Edition. — [Twilio changelog](https://www.twilio.com/en-us/changelog/twilio-conversations--programmable-chat--and-sync-are-now-hipaa-); [Twilio HIPAA accounts docs](https://www.twilio.com/docs/iam/twilio-editions/hippa)
- **TalkJS:** priced by monthly active users and feature tier; no HIPAA/BAA statement found. — [Stream/DEV comparison](https://dev.to/getstreamhq/talkjs-alternatives-comparing-the-top-7-competitors-3gde) [3P]
- A directory of HIPAA chat tools lists Ably, CometChat, PubNub, Sendbird and Stream as stating BAA availability; TalkJS is not on that list. — [eesel.ai](https://www.eesel.ai/blog/hipaa-live-chat-software) [3P]
- Healthie and Cliniko-type platforms include a secure client messenger as a core feature (see section 8). — [Healthie pricing](https://gethealthie.com/pricing)

### Inferences
- "Async photo review of a skincare routine" is a store-and-forward workflow: user uploads photos + product list, dermatologist writes a structured response. That is a form, encrypted object storage with signed URLs, a database row and an email/push notification, all of which fit the existing Vercel backend (e.g. private Blob storage) without a chat vendor. Real-time chat adds cost (US$400–700/month for BAA tiers) and moderation burden for little benefit at launch.
- If threaded follow-up messaging is wanted later, a messaging feature inside a practice platform (section 8) or a mid-tier chat SDK without BAA plus a DPA may be sufficient, depending on the legal analysis of which privacy regimes apply.

### Gaps
- **PubNub** pricing and BAA tier, **TalkJS** compliance posture, and **MediQuo SDK** (Spanish medical-chat SDK): nothing retrieved. MediQuo's API/SDK terms and pricing need a direct enquiry.
- GDPR posture (EU data residency, DPA terms) was not checked for any chat vendor.
- No vendor price in this section was read from an official pricing page.

---

## 7. Marketplace payments and practitioner payouts (Colombia, Mexico, Spain, US)

### Takeaway
Stripe (and therefore Stripe Connect) is not available to businesses established in Colombia, so the standard marketplace stack is closed unless the company operates through an entity in a supported country (e.g. US, Mexico or Spain). With a Colombian entity only, the realistic pattern is "collect through Shopify/a LatAm PSP, then pay practitioners separately" via PayPal Payouts, Payoneer, or a LatAm payout provider (dLocal, Mercado Pago, Wompi, EBANX); each of these needs direct confirmation of eligibility and fees.

### Cited Findings
- **Stripe availability:** Stripe's global page lists 51 countries for business sign-up, including Mexico, Spain, the US and Brazil; Colombia is not listed (India and Indonesia are preview-only; Nigeria, Ghana, Kenya, South Africa and Côte d'Ivoire are "extended network" via Paystack). — [Stripe Global](https://stripe.com/global) [OFFICIAL]
- **Connect cross-border payouts:** only platforms based in the US, UK, EEA, Canada or Switzerland can transfer to connected accounts in those same regions; self-serve cross-border payouts outside those regions are not supported; they cannot be used with recipient-service-agreement accounts; supported flows are separate charges and transfers, top-ups and transfers, and destination charges without `on_behalf_of`. — [Stripe Connect cross-border payouts](https://docs.stripe.com/connect/connect-cross-border-payouts) [OFFICIAL]
- **Stripe Global Payouts:** sends to 160+ markets, requires Stripe Treasury, and is described as best for businesses that already hold the licences to move money. Sender businesses must be in the US or GB; a private preview covers 22 EU countries including Spain; Colombia and Mexico are not sender countries. — [Stripe Global Payouts](https://docs.stripe.com/global-payouts) [OFFICIAL]
- Colombia was added as a Global Payouts recipient country in March 2026 (`co_bank_account`), alongside Argentina and Egypt. — [Stripe changelog 2026-03-25](https://docs.stripe.com/changelog/dahlia/2026-03-25/cross-border-payouts-new-countries)
- A third party (Polar) lists Colombia among countries where Stripe Connect Express payouts to recipients work. — [Polar docs](https://polar.sh/docs/merchant-of-record/supported-countries.md) [3P]
- **PayPal Payouts:** PayPal's country table (updated 10 September 2026) lists Colombia as "send, receive and withdraw", but a footnote and the currency table say Colombia can only send and receive cross-border payouts; Latin American payouts can be sent in USD and recipients withdraw in local currency to their bank; PayPal Colombia supports withdrawal to Nequi. Unclaimed payouts return after 30 days. — [PayPal Payouts countries and features](https://developer.paypal.com/payouts/supported-features); [PayPal Colombia Nequi](https://www.paypal.com/co/webapps/mpp/withdraw-funds/nequi)
- **Payoneer:** mass payouts are API-enabled (fund, then pay); payments between Payoneer accounts are free; Payoneer says users in Colombia can send and receive international payments with other Payoneer users at no cost and withdraw to a Colombian bank account in COP, and it has a Nequi alliance; full fee schedules are visible only after login. — [Payoneer mass payouts](https://www.payoneer.com/mass-payouts/); [Payoneer fees](https://www.payoneer.com/about/fees/); [Payoneer Colombia](https://www.payoneer.com/es/resources/buenas-noticias-colombia-ya-se-puede-recibir-y-enviar-pagos-internacionales-sin-costo); [Payoneer developer docs](https://www.payoneer.com/developers-docs/mass-payout/)
- **Wise:** Batch Payments allows up to 1,000 payouts via CSV or API batch groups; API funding of transfers is limited to business accounts in the US, Canada, Australia, New Zealand, Singapore and Malaysia; batch payments are unavailable to Brazilian businesses. — [Wise payouts](https://wise.com/payouts/); [Wise batch group API](https://docs.wise.com/api-docs/api-reference/batch-group); [Wise SMB payouts guide](https://docs.wise.com/guides/product/send-money/use-cases/payouts-smbs)
- **dLocal:** markets a marketplace product that distributes and splits payments to any number of users in local currency, with instant payouts; sales-led. — [dLocal marketplaces](https://www.dlocal.com/our-industries/shared-economy-and-marketplaces-industry)
- **Mercado Pago:** Split Payments 1:1 is a marketplace solution providing PSP services to sellers, integrated via OAuth and a split checkout; Colombian-domain documentation exists. — [Mercado Pago Colombia split docs](https://www.mercadopago.com.co/developers/es/docs/split-payments/split-1-1/overview); [Mercado Pago integration configuration](https://www.mercadopago.com.ar/developers/en/docs/split-payments/integration-configuration)
- **Colombian domestic payout rails** surfaced in search: Wompi (Bancolombia) has a third-party payments API and Bre-B disbursements; EBANX, Worldpay (COP domestic, T+1) and Cybrid (via PSE/ACH) document payouts to Colombia. — [Wompi third-party payments](https://docs.wompi.co/en/docs/colombia/introduccion-pagos-a-terceros/); [EBANX Colombia payouts](https://docs.ebanx.com/docs/payout/countries/countries-colombia); [Worldpay Colombia coverage](https://developer.worldpay.com/products/account-payouts/v2/coverage/latam/colombia); [Cybrid](https://docs.cybrid.xyz/docs/payouts-to-colombia)
- Healthie processes payments at 2.9% + US$0.30 via its Stripe integration, which implies practitioners must themselves be in Stripe-supported countries. — [Healthie pricing](https://gethealthie.com/pricing)

### Inferences
- **Can a Colombian company collect internationally and pay dermatologists in Colombia, Mexico, Spain and the US?** Collecting: yes, through whatever gateway the Shopify store already uses (Shopify Payments is Stripe-based and is not expected to be available in Colombia, so the store presumably uses PayPal, Mercado Pago, dLocal or similar; unverified). Automated split/marketplace payouts under a Colombian entity through Stripe: no. Payouts by separate transfer: plausible via PayPal Payouts (cross-border, USD) or Payoneer to all four countries, and via Wompi/Bre-B or bank transfer inside Colombia. None of these was confirmed end to end.
- Operating the consultation product from a US LLC or a Spanish/Mexican entity would unlock Stripe Connect (Mexico and Spain are both supported Stripe countries; cross-border Connect payouts cover US/UK/EEA/Canada/Switzerland but not Mexico or Colombia), with Colombian dermatologists paid through Global Payouts (US/GB senders only) or outside Stripe. This is a corporate/tax structuring decision with exchange-control implications in Colombia and needs professional advice.
- A lower-complexity commercial model is for the platform to be merchant of record, sell the consultation as its own service, and pay dermatologists monthly as contractors against invoices. That removes the need for split payments entirely and reduces payouts to a small batch of transfers.
- Mercado Pago split requires each practitioner to hold a Mercado Pago account in the same country as the marketplace, so it would only cover Colombian dermatologists (standard Mercado Pago behaviour; not confirmed on the Colombia page).

### Gaps
- Whether Mercado Pago Split Payments is actually enabled for Colombia (the country-availability section could not be read) and its fees, including for foreign-issued cards.
- Whether a Colombian company can open Wise Business and Payoneer mass-payout sender accounts; fees for each corridor (COP, MXN, EUR, USD).
- The exact PayPal Payouts capability for Colombian business accounts (PayPal's own tables conflict) and its fees.
- dLocal minimum volumes and pricing (sales-led; typically aimed at larger merchants).
- Stripe Connect payout pricing per recipient country was not read.
- Tax and regulatory points not researched: Colombian exchange-regime rules for paying foreign service providers, withholding tax on cross-border professional fees, VAT on digital health services, and whether holding and forwarding client funds triggers payment-facilitator licensing.

---

## 8. All-in-one practice / telehealth platforms that could serve as the dermatologist-side portal

### Takeaway
Healthie is the closest off-the-shelf fit (scheduling, telehealth, secure messaging, payments, GraphQL API) but API access is Enterprise/add-on and nothing confirms support for non-US practitioners; Medplum is free and open source to self-host but its hosted production tier starts around US$2,000/month; Canvas starts at US$4,000/month; Cliniko is the cheapest (from US$45/month with telehealth included) and is genuinely international; Jane has no open API.

### Cited Findings
- **Healthie** (official pricing page): Essentials US$49.99/month (US$45 annual), 250 active clients; Plus US$129.99 (US$115 annual), unlimited clients, group telehealth; Group US$149.99+ (US$135+ annual), additional clinicians US$50/month each; Enterprise by quote with white-labelling and API access. API access is listed under Enterprise and as an add-on with additional fees. Core features include individual telehealth video, secure client messenger, scheduling and invoicing; payments 2.9% + US$0.30. The page references US-specific features (CMS-1500, ClaimMD) and says nothing about availability outside the US. — [Healthie pricing](https://gethealthie.com/pricing) [OFFICIAL]
- Third-party sources also list a US$19.99 entry plan and a 1% surcharge on international cards. — [Capterra](https://www.capterra.com/p/167439/Healthie/pricing/) [3P; not on the official page read]
- **Medplum:** open source under Apache 2.0, no licence fee to self-host; hosted plans as of late October 2026: Free (prototyping), Production from US$2,000/month, Premium from US$6,000/month, Enterprise by quote; a BAA template is available for the hosted service. — [Nirmitee](https://nirmitee.io/blog/building-an-ehr-on-medplum/); [CapMinds](https://www.capminds.com/blog/medplum-vs-aidbox-which-fhir-platform-fits-digital-health-product-development/); [Shyft](https://shyft.ai/tools/medplum) [3P reporting of official pricing]
- **Canvas Medical:** Builder plan US$4,000/month with unlimited API calls and pre-built integrations; pricing scales with monthly active patients rather than seats; Enterprise custom; FHIR R4 API plus a Python plugin SDK. — [Canvas pricing](https://www.canvasmedical.com/pricing); [Canvas article](https://www.canvasmedical.com/articles/how-patient-based-emr-pricing-supports-team-based-care) [SNIPPET]
- **Cliniko:** priced by practitioner count, from US$45/month for one practitioner up to US$395/month for 26–200; telehealth included at no extra charge; SMS prepaid at about 10 cents per message; available globally with strongest adoption in Australia, the UK and New Zealand. Sources conflict on the API: most say a public, free API has existed since 2013, one says there is none. — [Pabau review](https://pabau.com/blog/cliniko-review/); [SchedulingKit](https://schedulingkit.com/pricing-guides/cliniko-pricing); [MedicalRecords.com](https://www.medicalrecords.com/emr/cliniko/pricing) [3P]
- **Jane App:** "Jane doesn't currently have an open API or provide API keys, and there aren't any plans to make these available"; a Jane Developer Platform REST API exists only for vetted technology partners. — [Jane Integrations Hub FAQ](https://jane.app/guide/integrations-hub-faq); [Integuru](https://www.integuru.com/platform-api-guides/jane-app)
- **Doxy.me:** see section 5; video-only, API documentation gated or absent. — [xpay agent-ready index](https://www.xpay.sh/agent-ready-index/doxy-me/) [3P]

### Inferences
- These are EHR/practice-management systems designed for US (or AU/UK/CA) clinical practice; using one as the dermatologist portal brings charting, consent forms and audit trails "for free" but also US-centric assumptions (insurance, US payments via Stripe) that do not fit a Colombian operator with practitioners in several countries.
- Rough cost ordering for a pilot with five dermatologists: Cliniko (about US$100–150/month, exact tier not confirmed) < Healthie Group without API (about US$350/month) << Medplum hosted (US$2,000+) < Canvas (US$4,000+). Self-hosted Medplum is free in licence terms but adds FHIR modelling and DevOps work that is disproportionate for routine reviews.
- For the stated scope (routine review + occasional video consult), a custom thin portal on the existing Vercel backend, using Shopify customer accounts for identity, a scheduling embed and a video embed, is likely cheaper and simpler than any of these, provided the service is positioned as cosmetic/skincare advice rather than diagnosis and treatment. If it crosses into medical practice (diagnosis, prescriptions), a proper clinical record system and local telemedicine compliance become necessary, and the calculus changes.

### Gaps
- **SimplePractice** and **Practice Better**: not researched this session (SimplePractice is understood to be US-focused with no general public API; Practice Better to be Canada/US-oriented; both unverified).
- No platform's policy on non-US practitioners, non-USD payouts, or Spanish-language client interfaces was confirmed. Healthie's and Canvas's payment features depend on Stripe, which constrains practitioner countries.
- Medplum pricing was not read from medplum.com directly; Cliniko API status and pricing not read from cliniko.com.
- Data-residency options (EU/LatAm hosting) for any of these platforms were not checked.
