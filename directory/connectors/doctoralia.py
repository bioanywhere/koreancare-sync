"""Doctoralia Colombia (doctoralia.co): dermatologist profile pages.

Used under the owner's partnership (recorded 2026-12-11). If Doctoralia answers 403 or a challenge page,
the run stops for this source and reports it: the partner access route (API or allow-listed client) is then
needed. No workaround is attempted.
Profile: /perfil/<slug>  (JSON-LD Physician + labelled HTML)
Listing: /dermatologo?page=N
"""
import html as H, json, re
from dirlib import http, normalize as N

SOURCE = "doctoralia"
BASE = "https://www.doctoralia.co"


def _text(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parse_profile(body):
    ld = {}
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S):
        try:
            j = json.loads(b)
        except ValueError:
            continue
        if j.get("@type") == "Physician":
            ld = j
    reg = re.search(r"tarjeta profesional:\s*([A-Za-z0-9\-./ ]{3,20}?)\s*<", body)
    doc_id = re.search(r'data-doctor-id="(\d+)"', body)
    photo = re.search(r'<meta property="og:image" content="([^"]+)"', body)
    photo = photo.group(1) if photo and not re.search(r"default|open-graph", photo.group(1)) else None
    if photo and photo.startswith("//"):
        photo = "https:" + photo
    spec = re.search(r'data-test-id="doctor-specializations"[^>]*>(.*?)</span>\s*<span>&middot;', body, re.S)
    addresses, seen = [], set()
    # Both page templates put the street in data-test-id="address-info-street"; look around each one.
    for m in re.finditer(r'data-test-id="address-info-street"\s*>(.*?)</span>', body, re.S):
        before, after = body[max(0, m.start() - 2500):m.start()], body[m.end():m.end() + 2500]
        street = _text(m.group(1)).rstrip(",")
        names = re.findall(r'(?:data-test-id="address-info-name"\s*>|<span class="font-weight-bold">)(.*?)</span>', before, re.S)
        cities = re.findall(r'class="city"\s+content="([^"]*)"', before + after[:300])
        geo = re.search(r"maps/search/\?api=1&(?:amp;)?query=(-?[\d.]+),(-?[\d.]+)", after)
        key = N.fold(street)
        if not street or key in seen:
            continue
        seen.add(key)
        addresses.append({
            "place": _text(names[-1]) if names else "",
            "street": street,
            "city": cities[-1] if cities else "",
            "coords": N.coords(*geo.groups()) if geo else None,
        })
    services = []
    for blk in re.split(r'data-id="service-item"', body)[1:]:
        blk = blk[:3000]
        name = re.search(r'<h3[^>]*>(.*?)</h3>', blk, re.S)
        price = re.search(r'((?:Desde\s+)?\$\s*[\d.]+)', _text(blk))
        if name:
            services.append({"name": _text(name.group(1)), "price": price.group(1).replace("\xa0", " ") if price else ""})
    # "Enfermedades tratadas": the conditions the dermatologist lists (links to /enfermedades/<slug>).
    dis = re.search(r'<ul[^>]*id="disease"[^>]*>(.*?)</ul>', body, re.S)
    conditions = [_text(x) for x in re.findall(r'<a\s+href="/enfermedades/[^"]+"[^>]*>(.*?)</a>', dis.group(1), re.S)] if dis else []
    about = re.search(r'data-test-id="about-description"[^>]*>(.*?)</div>', body, re.S)
    about = _text(about.group(1)) if about else ""
    education = sorted(set(re.findall(r"Universidad (?:Tecnológica |Nacional |Pontificia |Industrial |Militar |Javeriana|del |de |CES|El Bosque)[A-ZÁÉÍÓÚa-záéíóúñ ]{2,40}?(?=[,.;]| y | realic)", about)))
    rating = ld.get("aggregateRating") or {}
    name = ld.get("name") or _text((re.search(r'data-test-id="doctor-header-fullname"\s*>(.*?)</div>', body, re.S) or [None, ""])[1])
    return {
        "name": N.display_name(name),
        "doctor_id": doc_id.group(1) if doc_id else None,
        "registration": reg.group(1).strip() if reg else None,
        # anchors may carry onclick JavaScript containing ">", so keep only the text after the last '">'
        "specialties": [_text(re.split(r'"\s*>', a)[-1]) for a in re.findall(r"<a\b(.*?)</a>", spec.group(1), re.S)] if spec else [],
        "addresses": addresses,
        "services": services,
        "conditions": conditions,
        "online": any("línea" in s["name"].lower() for s in services),
        "education": education,
        "rating": {"value": rating.get("ratingValue"), "count": rating.get("reviewCount")} if rating else None,
        "photo": photo,
    }


def record(slug, max_age_days=None, refresh=False):
    url = f"{BASE}/perfil/{slug}"
    if "-deleted-" in slug:  # Doctoralia keeps removed profiles in its listing; no request needed
        return {"source": SOURCE, "ext_id": slug, "url": url, "gone": True, "fetched_at": 0}
    body, meta = http.get(url, max_age_days=max_age_days, refresh=refresh)
    if meta["status"] != 200 or "-deleted-" in slug:
        return {"source": SOURCE, "ext_id": slug, "url": url, "gone": True, "fetched_at": meta["fetched_at"]}
    p = parse_profile(body)
    a0 = p["addresses"][0] if p["addresses"] else {}
    spec_map = {"dermatólogo": "Dermatology", "dermatóloga": "Dermatology"}
    return {
        "source": SOURCE, "ext_id": slug, "url": url, "fetched_at": meta["fetched_at"],
        "name": p["name"],
        "fields": {
            "registration": p["registration"],
            "specialties": sorted({spec_map.get(s.lower(), s) for s in p["specialties"]}),
            "services": [s["name"] for s in p["services"]],
            "conditions": p["conditions"],
            "prices": [s for s in p["services"] if s["price"]],
            "modalities": ["in_person"] + (["video"] if p["online"] else []),
            "education": p["education"],
            "city": a0.get("city", ""),
            "address": ", ".join(x for x in (a0.get("street"), a0.get("place")) if x),
            "coords": a0.get("coords"),
            "locations": p["addresses"],
            "rating": p["rating"],
            "photo": p["photo"],
            "booking": url,
            "external_id": p["doctor_id"],
        },
    }


def discover(max_age_days=None, start_page=1):
    page, previous = start_page, None
    while page < 1000:  # hard stop; about 84 pages today
        body, _ = http.get(f"{BASE}/dermatologo?page={page}", max_age_days=max_age_days)
        slugs = sorted(set(re.findall(r'href="https://www\.doctoralia\.co/perfil/([a-z0-9\-]+)"', body)))
        if not slugs or slugs == previous:  # past the end: empty, or the site repeats a page
            return
        for s in slugs:
            yield page, s
        previous = slugs
        page += 1
