"""Deterministic normalisation: names, phones (E.164), emails, cities, addresses."""
import re, unicodedata

TITLES = {"dr", "dra", "doctor", "doctora", "md", "mg", "esp", "dermatologo", "dermatologa"}

# Colombia's 2021 fixed-line plan: 60 + area digit + 7 digits. Area digit by city (folded name).
CO_AREA = {
    "bogota": "1", "soacha": "1", "chia": "1", "zipaquira": "1", "sopo": "1", "cajica": "1", "fusagasuga": "1",
    "girardot": "1", "villavicencio": "8", "yopal": "8", "neiva": "8", "florencia": "8",
    "cali": "2", "palmira": "2", "tulua": "2", "buga": "2", "pasto": "2", "popayan": "2", "jamundi": "2",
    "medellin": "4", "envigado": "4", "itagui": "4", "bello": "4", "rionegro": "4", "sabaneta": "4",
    "monteria": "4", "quibdo": "4",
    "barranquilla": "5", "soledad": "5", "cartagena": "5", "santa marta": "5", "sincelejo": "5",
    "valledupar": "5", "riohacha": "5",
    "pereira": "6", "manizales": "6", "armenia": "6", "dosquebradas": "6",
    "bucaramanga": "7", "floridablanca": "7", "cucuta": "7", "tunja": "8", "sogamoso": "8", "duitama": "8",
    "ibague": "8",
}

# Values sources use as placeholders, never as data.
DEFAULT_COORDS = {(4.603118, -74.091797)}  # AsoColDerma geolocation widget default (Bogotá)


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9@.+ ]", " ", s)).strip()


def name_key(name):
    toks = [t for t in fold(name).replace(".", " ").split() if t not in TITLES]
    return " ".join(toks)


def display_name(name):
    """'NATALIA MONTOYA MORENO' -> 'Natalia Montoya Moreno'; keeps accents already present."""
    name = re.sub(r"^\s*(dra?\.?|doctora?)\s+", "", name.strip(), flags=re.I)
    name = re.sub(r"\s+", " ", name)
    if name.isupper() or name.islower():
        small = {"de", "del", "la", "las", "los", "y"}
        name = " ".join(w.lower() if w.lower() in small and i else w.capitalize() for i, w in enumerate(name.split()))
    return name


def city_key(city):
    c = fold(city).replace(".", " ")
    c = re.sub(r"\b(d ?c|colombia|valle del cauca|antioquia|cordoba)\b", "", c).strip(" ,-")
    return {"bogota d c": "bogota", "santafe de bogota": "bogota"}.get(c, c)


def email(s):
    s = (s or "").strip().lower()
    return s if re.fullmatch(r"[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}", s) else None


def phones(text, city=None):
    """Return a list of {raw, e164, kind, note}. Kind: mobile | landline | unknown."""
    out = []
    for raw in re.split(r"[/,;]|\s{2,}|\by\b|\bext\b", text or ""):
        d = re.sub(r"\D", "", raw)
        if not d:
            continue
        if d.startswith("57") and len(d) in (12,):
            d = d[2:]
        if len(d) == 10 and d.startswith("3"):
            out.append({"raw": raw.strip(), "e164": "+57" + d, "kind": "mobile", "note": ""})
        elif len(d) == 10 and d.startswith("60"):
            out.append({"raw": raw.strip(), "e164": "+57" + d, "kind": "landline", "note": ""})
        elif len(d) == 8 and d[0] in "12345678":  # old format: area digit + 7
            out.append({"raw": raw.strip(), "e164": "+5760" + d, "kind": "landline", "note": "old area prefix"})
        elif len(d) == 7:
            area = CO_AREA.get(city_key(city or ""))
            if area:
                out.append({"raw": raw.strip(), "e164": "+5760" + area + d, "kind": "landline",
                            "note": f"area {area} inferred from city"})
            else:
                out.append({"raw": raw.strip(), "e164": None, "kind": "landline", "note": "no area code"})
        else:
            out.append({"raw": raw.strip(), "e164": None, "kind": "unknown", "note": "unparsed"})
    return out


def address_key(addr):
    a = fold(addr).replace(".", " ")
    a = re.sub(r"\b(calle|cl|cll)\b", "cl", a)
    a = re.sub(r"\b(carrera|cra|kr|cr|kra)\b", "kr", a)
    a = re.sub(r"\b(avenida|av)\b", "av", a)
    a = re.sub(r"\b(transversal|tv)\b", "tv", a)
    a = re.sub(r"\b(diagonal|dg)\b", "dg", a)
    a = re.sub(r"\b(nte|norte)\b", "n", a)
    a = re.sub(r"\b(no|numero)\b", " ", a)
    m = re.search(r"\b(cl|kr|av|tv|dg)\s*(\d+\s*[a-z]?\s*(?:bis\s*[a-z]?)?\s*(?:n|sur)?)\s+(\d+\s*[a-z]?)\s+(\d+)", a)
    if not m:
        return None
    via = m.group(1) + " " + re.sub(r"\s+", "", m.group(2)).replace("norte", "n")
    return f"{via} {re.sub(r'\s+', '', m.group(3))}-{m.group(4)}"


def coords(lat, lng):
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return None
    if (round(lat, 6), round(lng, 6)) in DEFAULT_COORDS or not (-5 < lat < 14 and -82 < lng < -66):
        return None
    return [round(lat, 6), round(lng, 6)]
