"""Agenda Médica Colombiana (agendamedicacolombiana.com): professionals found by specialty search.

Used under the owner's partnership (recorded 2026-12-11). robots.txt allows everything; requests stay polite and cached.

Discovery: /buscar?q=<term> shows at most 24 "older directory" matches and 28 new pages, with no pagination, so each
term is also searched together with every city in the site's own city list ("Dermatologia Bogota"), which narrows
the results below the cap. Truncated searches are counted in the run so the report can say what may be missing.

Two page kinds:
  new pages   /<city>/<specialty>/<slug>    schema.org Physician JSON-LD (name, specialty, phone, address)
  older pages /index.php/buscar_profesional/perfil/<base64>   labelled text (name, specialty, city, address, phone,
              email)

Identity numbers: the older pages' address is a base64 value that embeds the professional's identity number. It is
NEVER decoded, stored or used. The record keeps only an HMAC of that address (dirlib.private.opaque), so the same
person keeps the same record id between runs, and the address itself is fetched again from search on each run.
Clinics and companies (S.A.S., IPS, centro, clínica...) are skipped: the directory lists people.
"""
import html as H, json, re, urllib.parse
from dirlib import http, normalize as N, private

SOURCE = "agendamedica"
BASE = "https://agendamedicacolombiana.com"
TERMS = {"Dermatologia": "Dermatology", "Estetica": "Aesthetic medicine"}
ORG = re.compile(r"\b(s\.?\s?a\.?\s?s|ltda|ips|e\.?s\.?e|clinica|clínica|centro|instituto|fundaci[oó]n|corporaci[oó]n|"
                 r"spa|consultorio|homecare|laser|láser|cl[ií]nic|medical|group|grupo|sede|unidad|dermatol[oó]gica)\b", re.I)
TRAILING_SPECIALTY = re.compile(r"\s+(dermatolog[ií]a|est[eé]tica|medicina est[eé]tica|dermat[oó]log[oa])\s*$", re.I)

# What a listed specialty text means for the directory's categories.
SPECIALTY_MAP = [
    (re.compile(r"dermat", re.I), "Dermatology"),
    (re.compile(r"medicina est[eé]tica|m[eé]dic[oa] est[eé]tic", re.I), "Aesthetic medicine"),
    (re.compile(r"cosmetolog|esteticista|est[eé]tica facial|cosmiatr", re.I), "Aesthetician"),
    (re.compile(r"cirug[ií]a pl[aá]stica", re.I), "Plastic surgery"),
    (re.compile(r"est[eé]tica", re.I), "Aesthetic medicine"),
]


def _text(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def specialties(raw):
    out = []
    for part in re.split(r"\s*[,/\-–]\s*", raw or ""):
        for rx, name in SPECIALTY_MAP:
            if rx.search(part):
                out.append(name)
                break
    return sorted(set(out))


def is_org(name):
    return bool(ORG.search(name or ""))


def clean_name(name):
    return TRAILING_SPECIALTY.sub("", re.sub(r"^\s*(dr\.?|dra\.?|doctor[a]?)\s+", "", name or "", flags=re.I)).strip()


def _search(q, max_age_days):
    url = f"{BASE}/buscar?" + urllib.parse.urlencode({"q": q, "ciudad": ""})
    body, _ = http.get(url, max_age_days=max_age_days)
    t = _text(body)
    shown = re.search(r"Se muestran (\d+) de (\d+)", t)
    truncated = bool(shown and int(shown.group(1)) < int(shown.group(2))) or "escriba más palabras" in t
    found = []
    for art in re.findall(r"<article\b.*?</article>", body, re.S):
        a = re.search(r'<a class="pase__enlace" href="([^"]+)"[^>]*>(.*?)</a>', art, re.S) or \
            re.search(r'<h3>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', art, re.S)
        if not a:
            continue
        href = H.unescape(a.group(1))
        esp = re.search(r'class="pase__esp"[^>]*>(.*?)</p>', art, re.S)
        lugar = re.search(r'class="pase__lugar"[^>]*>(.*?)</p>', art, re.S)
        found.append({"href": href, "name": _text(a.group(2)), "specialty": _text(esp.group(1)) if esp else "",
                      "city": _text(lugar.group(1)) if lugar else ""})
    # New-page cards may use another markup; take their links as well.
    for href in set(H.unescape(h) for h in re.findall(r'href="(/[a-z0-9\-]+/[a-z0-9\-]+/[a-z0-9\-]+)"', body)):
        if not any(f["href"] == href for f in found) and not href.startswith(("/assets", "/ips", "/index.php")):
            found.append({"href": href, "name": "", "specialty": "", "city": ""})
    return body, found, truncated


def cities(max_age_days=None):
    body, _ = http.get(f"{BASE}/buscar?q=Dermatologia&ciudad=", max_age_days=max_age_days)
    sel = re.search(r'<select[^>]*name="ciudad"[^>]*>(.*?)</select>', body, re.S)
    opts = re.findall(r"<option[^>]*>([^<]+)</option>", sel.group(1)) if sel else []
    return [H.unescape(o).strip() for o in opts if o.strip() and "todas" not in o.lower()]


def all_terms(max_age_days=None):
    """Every specialty search the site itself links from /especialidades (about 300), plus TERMS."""
    body, _ = http.get(f"{BASE}/especialidades", max_age_days=max_age_days)
    qs = [urllib.parse.parse_qs(urllib.parse.urlsplit(H.unescape(h)).query).get("q", [""])[0]
          for h in re.findall(r'href="(/buscar\?q=[^"]+)"', H.unescape(body))]
    out = list(TERMS)
    for q in qs:
        q = q.strip()
        if q and len(q) <= 80 and q.lower() not in {t.lower() for t in out}:
            out.append(q)
    return out


def sitemap_pages(max_age_days=None):
    """New-style professional pages listed in the site's sitemap."""
    body, _ = http.get(f"{BASE}/sitemaps/profesionales-1.xml", max_age_days=max_age_days)
    return [urllib.parse.urlsplit(u).path for u in re.findall(r"<loc>([^<]+)</loc>", body)]


def discover(max_age_days=None, stats=None):
    """Unique cards {href, name, specialty, city, term} for every specialty: each search alone, and with each city
    only when the search alone hits the site's cap. Dermatology and aesthetics are always searched per city."""
    seen = {}
    city_list = cities(max_age_days)

    def take(found, term):
        for f in found:
            if f["href"] not in seen:
                seen[f["href"]] = dict(f, term=term)

    for term in all_terms(max_age_days):
        _, found, truncated = _search(term, max_age_days)
        take(found, term)
        if truncated or term in TERMS:
            for c in city_list:
                _, found, still = _search(f"{term} {c}", max_age_days)
                take(found, term)
                if still:  # still capped: split by title, which is part of the listed name
                    for title in ("Dr", "Dra"):
                        _, found, capped = _search(f"{term} {c} {title}", max_age_days)
                        take(found, term)
                        if capped and stats is not None:
                            stats["truncated_searches"] += 1
                            stats.setdefault("truncated", []).append(f"{term} {c} {title}")
    for path in sitemap_pages(max_age_days):
        if path.count("/") == 3 and path not in seen:
            seen[path] = {"href": path, "name": "", "specialty": "", "city": "", "term": ""}
    if stats is not None:
        stats["cards_found"] = len(seen)
    return list(seen.values())


def _legacy(body):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", body, flags=re.S)
    lines = [x.strip() for x in H.unescape(re.sub(r"<[^>]+>", "\n", t)).splitlines() if x.strip()]
    try:
        i = lines.index("Contactenos") + 1
    except ValueError:
        return None
    block = lines[i:i + 12]
    out = {"name": block[0] if block else "", "specialty": block[1] if len(block) > 1 else "",
           "place": block[2] if len(block) > 2 else ""}
    for ln in block:
        m = re.match(r"(Dirección|Telefono|Teléfono|Email|Correo)\s*:\s*(.*)", ln, re.I)
        if m:
            out[m.group(1).lower().replace("é", "e")] = m.group(2).strip()
    return out


def _new(body):
    for j in re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S):
        try:
            g = json.loads(j)
        except ValueError:
            continue
        for node in g.get("@graph", [g]):
            if node.get("@type") == "Physician":
                return node
    return None


def record(card, max_age_days=None):
    href = card["href"]
    url = urllib.parse.urljoin(BASE, href)
    legacy = "/buscar_profesional/perfil/" in href
    # Older pages: the address embeds an identity number; the record id is an HMAC of it and the address is not kept.
    ext_id = ("am-" + private.opaque(href)) if legacy else href.strip("/").replace("/", "~")
    keep_url = BASE + "/buscar?q=" + urllib.parse.quote(card.get("term", "")) if legacy else url
    if is_org(card.get("name", "")):
        return {"source": SOURCE, "ext_id": ext_id, "skip": "organization"}
    body, meta = http.get(url, max_age_days=max_age_days)
    if meta["status"] != 200:
        return {"source": SOURCE, "ext_id": ext_id, "url": keep_url, "gone": True, "fetched_at": meta["fetched_at"]}
    phones, emails, address, city, raw_spec, name = [], [], "", "", card.get("specialty", ""), card.get("name", "")
    if legacy:
        p = _legacy(body) or {}
        name = p.get("name") or name
        raw_spec = p.get("specialty") or raw_spec
        city = (p.get("place") or card.get("city", "")).split(" - ")[0].strip().title()
        address = p.get("direccion", "")
        if p.get("telefono"):
            phones = N.phones(p["telefono"], city)
        e = N.email(p.get("email", ""))
        emails = [e] if e else []
    else:
        node = _new(body) or {}
        name = node.get("name") or name
        raw_spec = card.get("specialty") or href.strip("/").split("/")[1].replace("-", " ")
        adr = node.get("address") or {}
        city = adr.get("addressLocality") or card.get("city", "")
        address = adr.get("streetAddress", "")
        if node.get("telephone"):
            phones = N.phones(node["telephone"], city)
    if is_org(name):
        return {"source": SOURCE, "ext_id": ext_id, "skip": "organization"}
    name = clean_name(name)
    if len(N.name_key(name).split()) < 2:
        return {"source": SOURCE, "ext_id": ext_id, "skip": "no person name"}
    return {
        "source": SOURCE, "ext_id": ext_id, "url": keep_url, "fetched_at": meta["fetched_at"],
        "name": N.display_name(name),
        "fields": {
            "specialties": specialties(raw_spec) or [raw_spec.strip().capitalize()],
            "specialty_text": raw_spec.strip(),
            "city": city, "address": address, "phones": phones, "emails": emails,
            "booking": url if not legacy else keep_url,
        },
    }


def records(max_age_days=None, stats=None):
    for card in discover(max_age_days, stats):
        try:
            r = record(card, max_age_days)
        except http.Blocked:
            raise
        except Exception as e:  # one bad page never stops the run
            if stats is not None:
                stats["error"] += 1
                stats.setdefault("errors", []).append(f"{card['href'][:60]}: {e!r}"[:200])
            continue
        if r.get("skip"):
            if stats is not None:
                stats["skipped_" + r["skip"].replace(" ", "_")] += 1
            continue
        yield r
