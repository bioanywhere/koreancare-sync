# Dermatologist directories, doctor marketplaces, telemedicine platforms and licence registries: Latin America and Spain (state as of Nov 2026)

Evidence labels used below:
- **[OFFICIAL]** = read on the provider's / regulator's own page during this research.
- **[PRESS]** = trade or general press, or third-party directory; not verified on the provider's own site.
- **[SNIPPET]** = taken from a search-result summary; the underlying page was not opened. Treat as a lead, not a confirmed fact.
- **[UNVERIFIED]** = from the researcher's background knowledge or inference; no source retrieved.

Research budget note: about 36 search/fetch calls were made. Many named providers (see Gaps under question 2) were not individually researched; absence of a finding there means "not checked", not "does not exist".

## 1. Docplanner group (Doctoralia, MioDottore, ZnanyLekarz): size, dermatologists, online consultation, API, widgets, partner programs

### Takeaway
Doctoralia is the only marketplace with deep dermatologist supply in every target market (Colombia, Mexico, Brazil, Spain, Chile, Peru, Argentina), with per-doctor "Consulta en línea" listings and published prices. Its documented API (Docplanner Integrations API) is explicitly restricted to medical software providers syncing calendars for clinics that are Docplanner customers; no public doctor-search/booking API, affiliate program or white-label for third-party consumer apps was found, so realistic integration is deep-linking to profiles/listings or a negotiated partnership.

### Cited Findings
**Size**
- Docplanner states it operates in 13 countries, with more than 2.8 million healthcare professionals in its network and over 20 million bookings per month [SNIPPET of its LinkedIn company page] — [LinkedIn: Docplanner](https://linkedin.com/company/docplannergroup)
- Brazilian trade press (2026) reports about 55 million unique users served and more than 21 million bookings per month across 13 countries; an undated article in the same outlet gives 2.3 million professionals, which conflicts with the 2.8 million LinkedIn figure (probably older) [PRESS/SNIPPET] — [Medicina S/A: Doctoralia Panorama 2026](https://medicinasa.com.br/doctoralia-panorana-2026/); [Medicina S/A: Doctoralia](https://medicinasa.com.br/doctoralia/)
- Mexico: Doctoralia reports more than 390,000 registered specialists, more than 600 clinics, more than 20.4 million monthly unique users and more than 2.2 million appointments booked per month [PRESS/SNIPPET]. Its Mexican App Store listing instead claims roughly 180,000 registered verified professionals; the two figures conflict (registered/listed profiles versus verified ones, or different dates) — [DPL News](https://dplnews.com/el-medico-que-no-adopte-la-tecnologia-quedara-rezagado-doctoralia/); [App Store: Doctoralia Mexico](https://apps.apple.com/MX/app/id1471632318)
- Chile: about 3 million visits per month [PRESS/SNIPPET, July 2026] — [Forbes Chile](https://forbes.cl/negocios/2026-07-01/una-polaca-y-una-espanola-el-tripadvisor-de-los-medicos-suma-3-millones-de-visitas-al-mes-en-chile-y-hub-clave-para-ia/)
- Country listings for dermatologists exist at least for Colombia, Mexico, Chile, Spain, Brazil and Argentina (Argentina runs on the domain doctoraliar.com) — [doctoralia.co/dermatologo](https://www.doctoralia.co/dermatologo); [doctoralia.com.mx/dermatologo](https://www.doctoralia.com.mx/dermatologo); [doctoralia.cl/dermatologo](https://www.doctoralia.cl/dermatologo); [doctoralia.es/dermatologo](https://www.doctoralia.es/dermatologo); [doctoralia.com.br/dermatologista](https://doctoralia.com.br/dermatologista); [doctoraliar.com/dermatologo](https://www.doctoraliar.com/dermatologo)

**Dermatologists offering online consultation**
- Colombia: the "Dermatólogos online" listing showed 42 entries on page 1 of 6 result pages when fetched (Nov 2026) [OFFICIAL]. No total count is printed on the page — [doctoralia.co/dermatologo/online](https://www.doctoralia.co/dermatologo/online)
- Equivalent online-dermatologist listings exist for Mexico, Chile and Spain — [doctoralia.com.mx/dermatologo/online](https://www.doctoralia.com.mx/dermatologo/online); [doctoralia.cl/dermatologo/online](https://www.doctoralia.cl/dermatologo/online); [doctoralia.es/dermatologo/online](https://www.doctoralia.es/dermatologo/online)

**Online consultation features** [OFFICIAL, Mexico FAQ]
- The specialist chooses the format: video, phone or chat. Video may use a link or an app the specialist asks the patient to download; chat may use a link or WhatsApp/Messenger — [Doctoralia MX FAQ: Consulta en línea](https://www.doctoralia.com.mx/faq/consulta-en-linea)
- Payment methods and timing are set by each specialist ("Cada especialista es responsable de proporcionar más detalles sobre los métodos de pago"); cancellation/refund policy also varies per specialist — [Doctoralia MX FAQ](https://www.doctoralia.com.mx/faq/consulta-en-linea)
- Implication stated by the FAQ: the consultation is delivered by the individual doctor with heterogeneous tools; Doctoralia is the booking layer, not a uniform telehealth room — [Doctoralia MX FAQ](https://www.doctoralia.com.mx/faq/consulta-en-linea)

**Docplanner Integrations API** [OFFICIAL]
- "The Docplanner API is exclusively available to medical software providers." "The Docplanner API enables medical software providers to synchronize doctor appointment slots and bookings." "Access is limited to a specific set of resources authorized individually by each customer." — [Docplanner Integrations guide](https://integrations.docplanner.com/guide/)
- Process: request sandbox credentials via a form, kick-off meeting with a Docplanner specialist, build, then joint acceptance session. "Only integrations with all required methods implemented will be approved." Minimum flows: mapping of all resources, synchronising all bookings, real-time updates of doctors' schedules. Activation is per clinic, with the clinic's approval. No fees are published — [Integration process](https://integrations.docplanner.com/guide/integration-process.html)
- Resources are facilities, doctors, addresses, services and calendars of the integrator's client clinics; booking notifications are pushed (webhooks, retries at 1, 5 and 15 minutes) or pulled; there is a PHP SDK and Postman collection [SNIPPET of official docs] — [API docs](https://integrations.docplanner.com/docs); [Push vs pull](https://integrations.docplanner.com/guide/callbacks/push-vs-pull.html); [PHP SDK](https://integrations.docplanner.com/guide/tools-and-libraries/sdk-php.html)
- Third-party API catalogs list the spec's base URL as www.znanylekarz.pl/api/v3/integration [PRESS/SNIPPET; verify against official docs]. Unified.to offers a Docplanner connector (still requires a Docplanner customer's authorisation) — [apis.io](https://apis.io/apis/znanylekarz/docplanner-integrations-api/); [Unified.to](https://unified.to/integrations/docplanner)

**Booking channels / widgets**
- Doctoralia's product pages describe online booking on the doctor's Doctoralia profile plus booking via social channels (Facebook, WhatsApp) and "Doctoralia Phone" [SNIPPET] — [pro.doctoralia.es: reserva online](https://pro.doctoralia.es/productos/funcionalidades-populares/reserva-online-de-cita-0)

### Inferences
- The API is not usable by a third-party consumer app to search doctors or create bookings across the marketplace. It is a calendar-sync API for PMS/EHR vendors acting on behalf of specific clinics. The official guide does not explicitly prohibit other uses, but the "exclusively available to medical software providers" wording, per-customer authorisation and the absence of any search endpoint in the documented resources make this a firm reading.
- At about 42 entries per page across 6 pages, Doctoralia Colombia lists on the order of 200-250 dermatology entries offering online consultation (upper bound; page includes clinics and duplicates).
- Practical options for the K-beauty platform with Doctoralia: (a) outbound deep links to country "dermatólogo/online" listings or to selected doctors' profiles; (b) curate a panel of dermatologists who themselves hold Doctoralia subscriptions and link/embed their booking; (c) approach Docplanner for a commercial partnership. None gives in-app video.
- Because video tooling and payment are per-doctor, a Doctoralia-based flow cannot guarantee a uniform in-routine consultation experience or USD payment.

### Gaps
- **Booking widget for external websites**: [UNVERIFIED] The researcher recalls that Doctoralia lets subscribing doctors embed a booking button/calendar widget on their own website (a script served from platform.docplanner.com with `data-zlw-*` attributes), but three searches failed to surface official documentation. Needs confirmation in the Doctoralia professional help centre; if confirmed, it is a per-doctor embed tied to that doctor's paid profile, not a marketplace search widget.
- No affiliate/referral program for third-party publishers was found (not proven absent).
- Total dermatologist counts per country are not published on listing pages retrieved; Peru, Brazil and Argentina online-dermatology listings were not fetched.
- MioDottore (Italy) and ZnanyLekarz (Poland) are outside the target region and were not researched beyond sharing the same platform/API.
- Doctoralia subscription pricing for doctors was not researched.

## 2. Other regional players: which offer B2B / white-label / API

### Takeaway
The only provider found with public developer documentation suited to embedding consultations inside a third-party app is mediQuo (Barcelona): native/web SDKs plus an API, gated by organisation approval. Doc24 and Doutor ao Vivo market white-label telemedicine platforms but publish no developer docs or prices; 1DOC3, Doc-Doc, Conexa, Meddi and Top Doctors are B2B/B2C services with no public API found. Miiskin is a dermatology-specific asynchronous option, but only in Mexico and the US.

### Cited Findings
**mediQuo (Spain; white-label chat/video)**
- "This SDK offers the possibility of including the main functionalities of the mediQuo platform" in your own apps or websites: professional list, chat, call, video call, medical history, reports and prescriptions. Native Android and iOS SDKs, a Web SDK (widget) and an SDK API for managing patients [OFFICIAL] — [mediQuo developer docs](https://developer.mediquo.com/docs/introduction/)
- Access: apply for an organisation account and have the use case validated; then an API key and secret are issued. Patients must be registered through the API before they can authenticate in the SDK. No pricing and no country list are published [OFFICIAL] — [mediQuo developer docs](https://developer.mediquo.com/docs/introduction/); [SDK intro](https://developer.mediquo.com/docs/sdk/introduction)
- Official iOS SDK repository (Swift Package Manager / XCFramework); a server-side `@mediquo/core` package for web components [SNIPPET] — [GitHub: mediquo-ios-sdk](https://github.com/mediquo/mediquo-ios-sdk); [mediQuo web components reference](https://wc-showcase.mediquo.com/api-reference/core)
- Third-party directory describes mediQuo as a Barcelona telemedicine company selling medical services and white-label software to insurers, hospitals and companies, with video, chat, e-prescription, 22+ specialties and ISO 27001 [PRESS, secondary] — [European Purpose](https://europeanpurpose.com/tool/mediquo)

**Doc24 (Argentina, Brazil, Mexico)**
- Founded 2016 in Rosario/Santa Fe; operates in Argentina, Brazil and Mexico; offers a 24-hour telehealth platform and customisable white-label solutions; main customers in Argentina are health financiers and insurers; platform designed for Argentine Law 25.326 and Brazil's LGPD [PRESS; the Forbes piece is sponsored content] — [Forbes Argentina BrandVoice](https://www.forbesargentina.com/brandvoice/de-telemedicina-transaccional-bienestar-inteligente-evolucion-doc24-transformar-organizaciones-n93482/); [Medicina S/A: DOC24 Mexico](https://medicinasa.com.br/?p=70392); [CB Insights](https://www.cbinsights.com/company/doc24)
- No public API documentation, SDK or pricing found.

**1DOC3 (Colombia; also Mexico, Peru, Ecuador)**
- Colombian digital health platform reported at over 1.5 million Spanish-speaking users per month [PRESS/SNIPPET] — [World Economic Forum profile](https://www.weforum.org/organizations/1doc3/)
- B2B employer model; 2021 pricing was USD 3-4 per employee per month (dated) — [TechCrunch, Apr 2021](https://techcrunch.com/2021/04/16/1doc3-a-colombian-telemedicine-startup-raises-3-million)
- A 2026 LinkedIn post by a team member claims large corporate clients, 23,000+ employees added in a quarter and first US clients [SNIPPET, self-promotional, unverified] — [LinkedIn](https://co.linkedin.com/in/nicolasduranl)
- No developer page or public API found.

**Doc-Doc (Colombia)**
- Consumer app for video and chat consultations; markets plans to partner companies/corporate wellbeing; press reported 30,000 users and "largest virtual hospital in the region" (older articles) [PRESS/SNIPPET] — [App Store: doc-doc](https://apps.apple.com/co/app/doc-doc-citas-m%C3%A9dicas-online/id1494543903); [Portafolio](https://www.portafolio.co/negocios/emprendimiento/el-hospital-virtual-mas-grande-de-latinoamerica-hecho-por-colombianos-558356); [La República](https://www.larepublica.co/empresas/startup-doc-doc-creo-el-hospital-virtual-mas-grande-de-la-region-con-30000-usuarios-3252196)
- No API or white-label program found.

**Saludtools (Colombia)**
- SaaS for independent doctors (agenda, records, prescriptions, telemedicine); an older article cites 460 registered users in five countries [PRESS/SNIPPET, dated] — [Portafolio](https://www.portafolio.co/negocios/empresas/medicos-independientes-contaran-con-aliado-para-atencion-de-pacientes-534670)
- It is practice software for doctors, not a patient marketplace; no API docs found.

**Doctoranytime (Greek-origin marketplace; Mexico, Colombia, Ecuador, Guatemala)**
- Entered Mexico in 2019; acquired Doctorisy, adding Ecuador and Guatemala to Mexico and Colombia; about 16,000 doctors and medical centres registered (scope of the figure unclear); an older article gives 3,800+ professionals and 300,000 monthly patient visits in Mexico [PRESS/SNIPPET; newest source about 2024] — [Primicias](https://www.primicias.ec/branded/doctoranytime-medicina-salud-ecuador-80157/); [El Financiero](https://www.elfinanciero.com.mx/opinion/de-jefes/exito-en-mexico-impulsa-a-doctoranytime/); [Edición Médica Colombia](https://www.edicionmedica.com.co/secciones/empresas/doctoranytime-llega-a-colombia-para-seguir-revolucionando-la-industria-de-la-salud-1278)
- Presence in Chile and Peru (as stated in the brief) could not be confirmed. No API/affiliate information found.

**Top Doctors (Spain, Mexico, Colombia, also Italy, UK, US)**
- Offers telemedicine with private chat and video consultation in Mexico and Spain, including a dermatology online-consultation listing; in Spain telemedicine is charged separately from in-person visits/insurance [SNIPPET of official pages] — [topdoctors.mx/telemedicina](https://www.topdoctors.mx/telemedicina/); [topdoctors.mx dermatology telemedicine](https://www.topdoctors.mx/telemedicina/dermatologia/); [topdoctors.es/telemedicina](https://www.topdoctors.es/telemedicina/)
- Company claims 15 million+ patients across Spain, Italy, UK, Mexico, Colombia and US [SNIPPET] — [topdoctors.es: Quiénes somos](https://topdoctors.es/quienes-somos)
- Colombia: 750 doctors in 63 specialties (undated article, likely old) [PRESS] — [Enter.co](https://www.enter.co/chips-bits/apps-software/top-doctors-para-buscar-especialistas)
- No public API found.

**Miiskin (dermatology-specific, asynchronous; Mexico and US)**
- Photo-based asynchronous consultations at 499 MXN; treatment plan in 1-2 business days (often same day); doctors "certificados por el Consejo Mexicano de Dermatología"; prescriptions sent to third-party pharmacies; independent dermatologists; Mexico operations started mid-2024; no partner/white-label offer mentioned [OFFICIAL, provider's own comparison page, marketing] — [Miiskin MX](https://miiskin.com/mx/telemedicina/dermatologos-en-doctoralia-vs-miiskin/)

**Brazil**
- Conexa Saúde: telemedicine/mental health/primary care ecosystem; about 6.5 million lives after acquiring iMedicina; strengthened B2B sales and partner-ecosystem leadership; uses Sofya AI [PRESS/SNIPPET]. No public API or white-label terms found — [Medicina S/A: Conexa](https://medicinasa.com.br/conexa/); [Startupi](https://startupi.com.br/?p=192243); [Medicina S/A: Conexa B2B](https://medicinasa.com.br/?p=161826)
- Doutor ao Vivo: licenses a white-label SaaS telemedicine platform (own domain, logo, colours) to professionals, clinics, hospitals and health plans; a software directory lists API access; founded 2019, Barueri SP; no prices published [PRESS/directory] — [Medicina S/A: Doutor ao Vivo](https://medicinasa.com.br/doutor-ao-vivo/); [SourceForge listing](https://www.sourceforge.net/software/product/Doutor-Ao-Vivo)
- Dr. Consulta has a dedicated online dermatology consultation page [SNIPPET; page not opened, price not captured] — [drconsulta.com dermatologia online](https://drconsulta.com/servicos/consultas/dermatologia-online)

**Mexico**
- Meddi: Zapopan-based corporate-health SaaS (telemedicine, certified EHR, e-prescriptions); 600,000+ users and 200+ companies; GNP Seguros (via Médica Móvil) invested more than 137 million pesos in 2026 [PRESS/SNIPPET] — [Emprendedor](https://emprendedor.com/meddi-healthtech-mexico-inversion-gnp-medica-movil-ecosistema-salud/); [descubre.vc](https://www.descubre.vc/meddi)
- Sofía: Mexico City insurtech (digital health insurance for individuals and companies), not a marketplace or API provider [PRESS/SNIPPET] — [descubre.vc: Sofía](https://www.descubre.vc/e/Sofia)

### Inferences
- For in-app virtual consultations embedded in the routine experience, mediQuo is the most integration-ready candidate found (web widget + mobile SDKs + API). Open questions to raise with them: whether its own doctors include dermatologists licensed for Colombia/Mexico etc., or whether the platform's own contracted dermatologists can be onboarded as professionals; LatAm coverage; pricing.
- White-label platform vendors (Doc24, Doutor ao Vivo) fit a "bring your own dermatologists" model and are sold to insurers/enterprises; expect quote-based pricing and sales-led onboarding.
- Employer-benefit telemedicine (1DOC3, Meddi, Conexa) is priced per covered life and centred on general medicine; dermatology depth is unconfirmed.
- Miiskin's async photo model at about 499 MXN shows the price point for store-and-forward dermatology, well below live video.

### Gaps
- Not researched within the call budget (no finding either way): Sofía (beyond profile), Docway, Welbi, Vittal, Llamando al Doctor, Keiron, MediClic, Doctorya / Doctor Aki, DermApp, Skinder, Dermatólogos Online, Colombia-specific teledermatology services, EMI, and US-Hispanic-focused services.
- No closures or acquisitions among the named players were confirmed or ruled out, apart from Doctoranytime acquiring Doctorisy and Conexa acquiring iMedicina (both press-reported).
- mediQuo: countries served, dermatologist availability, and commercial terms unknown.
- Doctor/dermatologist counts are unpublished for almost all of these providers.

## 3. Official professional registries for licence verification

### Takeaway
Every target country has a free public lookup, but only Brazil (CFM web service, by formal petition) offers a documented official machine interface; Chile has granted API access by agreement. Elsewhere verification is manual lookup or a commercial scraping intermediary, and no terms-of-use on automated access were retrieved.

### Cited Findings
**Colombia: ReTHUS (Ministerio de Salud)**
- ReTHUS is run by the Ministry of Health; public consultation is online through SISPRO (historically web.sispro.gov.co); regulated by Resolución 1359 de 2023; contact rethus@minsalud.gov.co [OFFICIAL pages listed; details from SNIPPET] — [Minsalud: ReTHUS](https://www.minsalud.gov.co/salud/PO/paginas/registro-unico-nacional-del-talento-humano-en-salud-rethus.aspx); [Resolución 1359 de 2023](https://www.minsalud.gov.co/Normatividad_Nuevo/Resoluci%C3%B3n%20No%201359%20de%202023.pdf)
- 2026 press explains how patients can verify a professional in ReTHUS via SISPRO [PRESS/SNIPPET] — [RCN Radio](https://newsroom.rcnradio.com/colombia/re-thus-asi-puedes-verificar-si-un-medico-o-profesional-de-salud-esta-autorizado-para-ejercer-en-colombia)

**Mexico: Cédula Profesional (SEP, Registro Nacional de Profesionistas)**
- Public, free lookup at cedulaprofesional.sep.gob.mx by name or cédula number, no account needed; since Sept/Oct 2025 a downloadable "Constancia de Situación Profesional" with a QR code allows online authenticity verification [PRESS/SNIPPET] — [Expansión](https://politica.expansion.mx/mexico/2025/10/08/constancia-de-situacion-profesional); [Cultura Colectiva guide 2026](https://news.culturacolectiva.com/noticias/mexico/consultar-cedula-profesional-rnp-sep-guia-2026/)
- Miiskin's reference to doctors "certificados por el Consejo Mexicano de Dermatología" confirms board certification is the specialty-level credential used in market — [Miiskin MX](https://miiskin.com/mx/telemedicina/dermatologos-en-doctoralia-vs-miiskin/)

**Brazil: CFM / CRM**
- CFM offers an official web service that provides public data on physicians for system integration, over HTTPS (JAX-WS/SOAP); access is requested by petition in SEI-Medicina; specification manual v1.3 dated 10/04/2019 [OFFICIAL pages; details from SNIPPET] — [CFM Webservice: Listagem de médicos](https://sistemas.cfm.org.br/listamedicos/informacoes); [Manual](https://sistemas.cfm.org.br/listamedicos/arquivos/manualwebservices.pdf); [Petition page](https://sistemas.cfm.org.br/listamedicos/informacoes/peticionamento)
- Resolução CFM 2.309/2022 governs publication of physicians' data and mentions the WebServices system for automated consultation [SNIPPET] — [Resolução CFM 2.309/2022](https://sistemas.cfm.org.br/normas/arquivos/resolucoes/BR/2022/2309_2022.pdf)
- Public "Busca por Médicos" by name or CRM number and state; commercial intermediary Infosimples sells a JSON API over the CFM lookup (not an official CFM API) — [CFM news](https://portal.cfm.org.br/noticias/voce-sabe-se-quem-esta-te-atendendo-e-mesmo-medico-veja-como-se-proteger); [Infosimples](https://infosimples.com/consultas/cfm-cadastro/)

**Argentina: SISA / REFEPS**
- Public lookup in the SISA "Buscador de establecimientos y profesionales", REFEPS tab, by document or licence (matrícula) number; returns matrículas and authorisation status; REFEPS is fed by provincial registries and professional colleges; e-prescription platforms must verify prescribers against REFEPS [OFFICIAL, SNIPPET] — [argentina.gob.ar: receta electrónica, profesionales](https://www.argentina.gob.ar/receta-electronica/profesionales)

**Chile: Registro Nacional de Prestadores Individuales (Superintendencia de Salud)**
- Public search at rnpi.superdesalud.gob.cl by name, region, profession and RUT; shows the provider's record and issues a certificate [OFFICIAL, SNIPPET] — [Superintendencia de Salud: Registro](https://www.superdesalud.gob.cl/registro/); [ChileAtiende](https://www.chileatiende.gob.cl/fichas/3511-consultar-el-registro-nacional-de-prestadores-individuales-de-salud)
- A 2021 agreement gave a private software company access to registry data "mediante la aplicación API de esta Superintendencia" [SNIPPET; document not identified/opened]; a Dec 2025 presentation cites about 65,487 registered specialties and a planned system modernisation — [Superintendencia presentation, Dec 2025](https://www.superdesalud.gob.cl/app/uploads/2025/12/registro-nacional-de-prestadores-individuales-de-salud_r.pdf)

**Spain: CGCOM / colegios**
- Colleges and CGCOM offer public consultation of registered doctors on their websites; a 2010 BOE resolution created a nationwide list configured as a publicly accessible source, containing name, college number, specialty and province [OFFICIAL, SNIPPET] — [BOE-B-2010-40541](https://www.boe.es/boe/dias/2010/11/25/pdfs/BOE-B-2010-40541.pdf); [CGCOM brochure](https://www.cgcom.es/media/5708/download)
- Provincial colleges run their own lookups, e.g. Barcelona's daily-updated register — [COMB registre de metges](https://comb.cat/es/serveis/registre-metges)
- Spain's Ministry of Health also has a state register of health professionals (REPS) with a citizen-facing page [SNIPPET; not examined] — [Sanidad: REPS](https://www.sanidad.gob.es/areas/profesionesSanitarias/registroEstatal/ciudadanosREPS.htm)

**Peru: Colegio Médico del Perú**
- CMP grants the colegiatura and the Registro Nacional de Especialista (RNE); certification/recertification handled by SISTCERE [OFFICIAL brochure, SNIPPET] — [CMP recertification brochure](https://www.cmp.org.pe/wp-content/uploads/2020/02/Diptico-Recertificaci%C3%B3n-M%C3%A9dica-20190507.pdf)

### Inferences
- A workable verification design: store each dermatologist's national identifier (ReTHUS/ID in Colombia, cédula de especialidad in Mexico, CRM+UF and RQE in Brazil, matrícula in Argentina, RUT in Chile, número de colegiado in Spain, CMP+RNE in Peru) and verify manually at onboarding with periodic re-checks; automate only Brazil (official web service after petition) and possibly Chile (API by agreement).
- Most lookups confirm the medical licence; specialty confirmation is explicit in Chile (registered specialties), Spain (specialty field in the public list), Peru (RNE) and Brazil (RQE on CFM lookup [UNVERIFIED]); for Mexico a separate cédula de especialidad plus Consejo Mexicano de Dermatología certification is the relevant check [UNVERIFIED detail].
- Using a marketplace's own vetting (e.g. Doctoralia "verified" profiles, Miiskin's board-certification claim) shifts but does not remove the platform's own due-diligence duty.

### Gaps
- No terms of use restricting or permitting automated/scraped access were retrieved for any registry; CAPTCHA presence not checked.
- No bulk/open-data download was found for ReTHUS, SEP, REFEPS, RNPI or CGCOM (not proven absent). ReTHUS API: none found.
- Current exact URLs for the ReTHUS consultation, CGCOM national search and CMP "Conoce a tu médico" lookup were not confirmed.
- Consejo Mexicano de Dermatología certified-member directory: not found/researched.
- Whether REFEPS exposes specialty data and any web service for third parties: not found.

## 4. National dermatology societies, member directories and dermatologist counts

### Takeaway
Rough scale: Spain about 3,300 AEDV members; Brazil about 10,000-12,000 SBD members; Colombia in the mid-hundreds to low thousands (only dated figures found). Society "find a dermatologist" directories were not confirmed in this research.

### Cited Findings
- Spain: AEDV comprises about 3,300 dermatologists (May 2026 press); a 2021 article put Spain at around 3,000; roughly 100 new dermatologists per year (AEDV president, 2022) [PRESS/SNIPPET] — [El Español, May 2026](https://www.elespanol.com/invertia/observatorios/sanidad/20260522/polemica-elecciones-dermatologos-quejas-voto-telematico-email-masivo-propaganda/1003744255170_0.amp.html); [El Español, 2021](https://elespanol.com/ciencia/salud/20211101/mejores-dermatologos-espana-grandes-sabios-piel-pais/622967713_3.amp.html); [IM Médico Hospitalario, 2022](https://www.immedicohospitalario.es/uploads/2022/06/espana_32197_20220610113129.pdf)
- Brazil: SBD is reported with "more than 12,000 associated dermatologists" (around 2025) and is described as the only dermatology society recognised by CFM and AMB; an undated education site says "almost 10,000" [PRESS/SNIPPET; the exact page carrying the 12,000 figure was not pinned down, likely SBD's "Brasil à Flor da Pele" dossier coverage] — [Sopa Cultural on SBD dossier](https://sopacultural.com/sociedade-brasileira-de-dermatologia-e-loreal-beleza-dermatologica-lancam-o-dossie-brasil-a-flor-da-pele/); [SBD dossier PDF](https://d1xe7tfg0uwul9.cloudfront.net/sbd-portal-2024/wp-content/uploads/2025/10/16134840/Dossie-Brasil-a-Flor-da-Pele.pdf); [Medway](https://www.medway.com.br/conteudos/sociedade-brasileira-de-dermatologia/)
- Brazil: an SBD congress in Sept 2026 gathered more than 3,000 dermatologists [PRESS/SNIPPET] — [Correio da Manhã](https://www.correiodamanha.com.br/nacional/2026/09/318252-congresso-reune-mais-de-tres-mil-dermatologistas-de-todo-pais.html)
- Colombia: an AsoColDerma journal analysis estimates about 1.25 dermatologists per 100,000 inhabitants and says the association groups about 90% of the country's dermatologists; another source cites 567 dermatologists enrolled in AsoColDerma (date unclear, likely old); annual graduates rose from 18 to 24 after 2010 [SNIPPET; dated] — [Rev Asoc Colomb Dermatol (a)](https://revista.asocolderma.org.co/index.php/asocolderma/article/download/207/186/398); [Rev Asoc Colomb Dermatol (b)](https://revista.asocolderma.org.co/index.php/asocolderma/article/download/222/200/426); [Universidad EAN repository](https://repository.universidadean.edu.co/bitstreams/ac4963fa-1c49-488a-9f04-18206814b90b/download)
- AsoColDerma has published a teledermatology document and Colombian reviews note few local studies on teledermatology [SNIPPET] — [AsoColDerma teledermatología PDF](https://asocolderma.org.co/sites/default/files_d7/teledermatologia.pdf)

### Inferences
- Colombia's dermatologist supply is small relative to Spain or Brazil, which supports a curated-panel model rather than an open marketplace for the home market.
- If 1.25 per 100,000 still held against roughly 50 million inhabitants it would imply on the order of 600+ dermatologists, but the density figure is old; current numbers are probably higher. Treat as order-of-magnitude only.

### Gaps
- Member directories ("encuentra tu dermatólogo") of AsoColDerma, SBD, AEDV: existence, searchability and reuse terms not confirmed.
- Sociedad Mexicana de Dermatología, Academia/Consejo Mexicano de Dermatología, CILAD, and societies in Argentina (SAD), Chile (SOCHIDERM) and Peru: not researched; no dermatologist counts for Mexico, Argentina, Chile or Peru.
- Brazil's official specialist count (Demografia Médica) not retrieved.

## 5. Typical price of an online dermatology consultation

### Takeaway
Live video dermatology runs roughly COP 150,000-350,000 in Colombia, MXN 700-1,500 in Mexico, BRL 180-550 in Brazil, CLP 35,000-65,000 in Chile and EUR 60-150 in Spain; asynchronous photo consults are cheaper (499 MXN on Miiskin). Argentina has a single data point. All are listing prices set by individual doctors, not official tariffs.

### Cited Findings
- Colombia: on Doctoralia's online-dermatologist listing (fetched Nov 2026) "Consulta en línea" prices ranged from COP 150,000 to COP 350,000; most common values were 150,000, 200,000-230,000 and 250,000; one at 300,000, one at 340,000, one at 350,000 [OFFICIAL listing] — [doctoralia.co/dermatologo/online](https://www.doctoralia.co/dermatologo/online)
- Mexico: Doctoralia video consultations listed around MXN 1,000-1,500 [SNIPPET]; Miiskin states Doctoralia video consultations cost 700-1,500 pesos and its own async photo consultation 499 MXN (list 699) [OFFICIAL, competitor marketing] — [doctoralia.com.mx/dermatologo/online](https://www.doctoralia.com.mx/dermatologo/online); [Miiskin MX](https://miiskin.com/mx/telemedicina/dermatologos-en-doctoralia-vs-miiskin/)
- Brazil: Doctoralia listings show dermatology teleconsultations between about BRL 250 and BRL 550 (Brasília, Belo Horizonte), and from BRL 180 at a Cuiabá profile (in-person from BRL 300) [SNIPPET] — [doctoralia.com.br/dermatologista](https://doctoralia.com.br/dermatologista); [Cuiabá profile](https://www.doctoralia.com.br/jessica-tauani-ferreira-costa/dermatologista/cuiaba)
- Chile: Doctoralia online dermatology consultations about CLP 35,000-65,000; one mid-2026 profile lists CLP 55,000 (Isapre/private) and 50,000 (Fonasa), prepaid; in-person private range CLP 40,000-120,000 per a price comparator (May 2026) [SNIPPET] — [doctoralia.cl/dermatologo/online](https://www.doctoralia.cl/dermatologo/online); [cuantomecuesta.com](https://cuantomecuesta.com/cl/dermatologo/)
- Spain: Doctoralia online dermatology consultations listed from EUR 60 to EUR 150; private in-person consultations EUR 60-150, average about EUR 80 (Selectra); Fixando's EUR 10-60 range conflicts and looks unreliable [SNIPPET] — [doctoralia.es/dermatologo/online](https://www.doctoralia.es/dermatologo/online); [Selectra](https://selectra.es/seguros/seguros-salud/precio-consulta-dermatologo-privado); [Fixando](https://www.fixando.es/en/dermatologo/precio)
- Argentina: one listing shows teleconsultation at ARS 42,000 in CABA (undated; inflation makes this volatile) [SNIPPET] — [doctoraliar.com CABA](https://www.doctoraliar.com/dermatologo/ciudad-autonoma-de-buenos-aires)

### Inferences
- Approximate USD equivalents were not computed because exchange rates were not sourced; the report writer should convert at a dated rate. Order of magnitude: Colombia and Chile roughly USD 40-90, Mexico roughly USD 40-85, Spain USD 65-165 [UNVERIFIED arithmetic].
- A USD-priced, internationally sold consult would sit above local Colombian prices if benchmarked on Spain/US levels; local-currency doctor payouts with USD customer pricing leaves margin but raises cross-border practice questions (a doctor licensed in Colombia consulting a patient in Mexico or Spain), which were not researched.

### Gaps
- Peru prices not researched; Argentina based on one undated data point.
- Mexico, Brazil, Chile, Spain and Argentina figures come from search summaries of listing pages, not page fetches.
- No source gives median or average online-dermatology prices; ranges are from samples of listings.
