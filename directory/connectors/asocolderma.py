"""AsoColDerma (asocolderma.org.co): directory listing + member profile pages (Drupal 10).

Used under the owner's partnership with AsoColDerma (recorded 2026-12-11).
Listing:  /directorio-dermatologos?items_per_page=60&page=N  (rows: city, office address, phones, name+link)
          /directorio-dermatologos?nombre=<surname>          (lookup for a single person)
Profile:  /perfil-medico/dermatologo-<slug>  (Drupal user fields field--name-field-*)
"""
import html as H, re, urllib.parse
from dirlib import http, normalize as N

SOURCE = "asocolderma"
BASE = "https://asocolderma.org.co"
LIST = BASE + "/directorio-dermatologos"


def _text(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parse_listing(body):
    """Rows of the directory table -> list of dicts (name, slug, city, address, phones_raw)."""
    out = []
    i = body.find("view-display-id-page")
    for row in re.split(r'<div class="item-row">', body[i:])[1:]:
        cells = re.findall(r'<div class="item-content">(.*?)</div>', row, re.S)
        link = re.search(r'href="/perfil-medico/([^"]+)"', row)
        if len(cells) < 4 or not link:
            continue
        out.append({"slug": link.group(1), "name": _text(cells[3]), "city": _text(cells[0]),
                    "address": _text(cells[1]), "phones_raw": _text(cells[2])})
    last = re.findall(r'[?&]page=(\d+)', body[i:])
    return out, max(map(int, last)) if last else 0


KNOWN_CITIES = None


def city_from_text(text):
    """Find a known city name inside an address or a phone label (city list from the directory's own filter)."""
    global KNOWN_CITIES
    if KNOWN_CITIES is None:
        body, _ = http.get(LIST)
        sel = body[body.find("edit-ciudad"):body.find("edit-especialidad")]
        KNOWN_CITIES = sorted({H.unescape(c) for c in re.findall(r'<option value="\d+">([^<]+)</option>', sel)}, key=len, reverse=True)
    t = N.fold(text)
    for c in KNOWN_CITIES:
        if re.search(r"\b%s\b" % re.escape(N.fold(c)), t):
            return c
    return ""


def _field(body, name):
    m = re.search(r'<div class="field field--name-%s[^"]*"[^>]*>(.*?)(?=<div class="field field--name-|<footer|</article)' % re.escape(name), body, re.S)
    if not m:
        return None
    inner = m.group(1)
    items = re.findall(r'<div class="field__item">(.*?)</div>', inner, re.S)
    return inner if not items else items


def parse_profile(body):
    get = lambda n: _field(body, n)
    def one(n):
        v = get(n)
        return _text(v[0] if isinstance(v, list) else v) if v else ""
    first, s1, s2 = one("field-first-name"), one("field-first-surname"), one("field-second-surname")
    name = first
    for s in (s1, s2):  # some members typed their whole name into the first-name field
        if s and N.fold(s) not in N.fold(name):
            name += " " + s
    phones = [_text(x) for k in ("field-phone-one", "field-phone-two") for x in (get(k) or [])]
    services = [_text(x) for x in (get("field-services-specialties") or [])]
    laser = [_text(x) for x in (get("field-laser") or [])]
    mail = re.findall(r'mailto:([^"]+)"', " ".join(get("field-mail-public") or []))
    web = re.findall(r'href="([^"]+)"', " ".join(get("field-website") or []))
    geo = re.search(r'data-lat="([^"]+)" data-lng="([^"]+)"', body)
    pic = re.search(r'field--name-user-picture.*?<img[^>]+src="([^"]+)"', body, re.S)
    photo = None if not pic or "default_images" in pic.group(1) else urllib.parse.urljoin(BASE, pic.group(1).split("?")[0])
    return {
        "name": N.display_name(name),
        "degree": one("field-university-degree"),
        "profile_text": one("field-profile"),
        "services": [s for s in services if s],
        "laser": [s for s in laser if s],
        "phones_raw": phones,
        "emails": mail,
        "websites": web,
        "address": one("field-address-office"),
        "coords": N.coords(*geo.groups()) if geo else None,
        "photo": photo,
    }


def record(slug, row=None, max_age_days=None, refresh=False):
    """One person -> source record. `row` is the listing row when known (it holds the city)."""
    url = f"{BASE}/perfil-medico/{slug}"
    body, meta = http.get(url, max_age_days=max_age_days, refresh=refresh)
    if meta["status"] != 200:
        return {"source": SOURCE, "ext_id": slug, "url": url, "gone": True, "fetched_at": meta["fetched_at"]}
    p = parse_profile(body)
    row = row or {}
    city = row.get("city") or ""
    address = p["address"] or row.get("address", "")
    if not city:
        city = city_from_text(address) or next((city_from_text(x) for x in p["phones_raw"]), "")
    phones = []
    for raw in p["phones_raw"] or [row.get("phones_raw", "")]:
        label = re.search(r"\(([^)]+)\)", raw)
        for ph in N.phones(re.sub(r"\([^)]*\)", "", raw), label.group(1) if label else city):
            ph["label"] = label.group(1).title() if label else ""
            phones.append(ph)
    specialty = []
    if re.search(r"cirug", p["profile_text"], re.I):
        specialty.append("Dermatologic surgery")
    return {
        "source": SOURCE, "ext_id": slug, "url": url, "fetched_at": meta["fetched_at"],
        "name": p["name"] or N.display_name(row.get("name", "")),
        "fields": {
            "specialties": ["Dermatology"] + specialty,
            "services": p["services"] + [f"Láser: {x}" for x in p["laser"]],
            "profile_text": p["profile_text"],
            "city": city, "address": address, "coords": p["coords"],
            "phones": phones, "emails": [e for e in map(N.email, p["emails"]) if e],
            "websites": p["websites"], "photo": p["photo"],
        },
    }


def find(name, max_age_days=None):
    """Look a person up by surname on the listing; returns the rows whose name matches."""
    key = N.name_key(name)
    surname = key.split()[-2] if len(key.split()) >= 3 else key.split()[-1]
    body, _ = http.get(f"{LIST}?nombre={urllib.parse.quote(surname)}&items_per_page=60", max_age_days=max_age_days)
    rows, _ = parse_listing(body)
    return [r for r in rows if N.name_key(r["name"]) == key] or \
           [r for r in rows if set(key.split()) <= set(N.name_key(r["name"]).split())]


def discover(max_age_days=None, start_page=0):
    """Yield every listing row, page by page (60 per page). Resumable through start_page."""
    page, previous = start_page, None
    while page < 500:  # hard stop: the directory has about 21 pages of 60
        body, _ = http.get(f"{LIST}?items_per_page=60&page={page}", max_age_days=max_age_days)
        rows, _ = parse_listing(body)
        slugs = [r["slug"] for r in rows]
        if not rows or slugs == previous:  # past the end Drupal returns nothing (or repeats the last page)
            return
        for r in rows:
            yield page, r
        previous = slugs
        page += 1
