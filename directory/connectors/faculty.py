"""University and hospital staff pages (one page lists several people).

Each configured page yields one record per listed person: name, institution, role and focus.
Contact details on these pages are institutional: they are kept as `shared` and never used to merge people.
"""
import html as H, re
from dirlib import http, normalize as N

SOURCE = "faculty"
PAGES = [
    {"url": "https://medicina.univalle.edu.co/personal/29-seccion-de-dermatologia",
     "institution": "Universidad del Valle, Sección de Dermatología", "city": "Cali"},
]


def _text(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def records(max_age_days=None):
    for cfg in PAGES:
        body, meta = http.get(cfg["url"], max_age_days=max_age_days)
        text = _text(body)
        shared = [{"raw": m.group(0).strip(), "e164": "+5760" + m.group(1) + m.group(2) + m.group(3), "kind": "landline",
                   "note": "institutional"}
                  for m in re.finditer(r"\(?60\)?\s*\(?(\d)\)?\s*(\d{3})\s*(\d{4})", text)]
        for p in shared:
            p["shared"] = True
        # Staff list: <li><strong>Full Name. </strong>Rank. Training. Áreas de profundización: ...</li>
        for m in re.finditer(r"<li>\s*<strong>\s*([^<]{6,80}?)\.?\s*</strong>(.*?)</li>", body, re.S):
            name, after = m.group(1).strip(" ."), _text(m.group(2))
            if len(N.name_key(name).split()) < 2:
                continue
            rank = re.search(r"(Profesor[a]? (?:titular|asociad[oa]|auxiliar|asistente)|Docente[^.,]*)", after, re.I)
            yield {
                "source": SOURCE, "ext_id": N.name_key(name).replace(" ", "-"), "url": cfg["url"],
                "fetched_at": meta["fetched_at"], "name": N.display_name(name),
                "fields": {
                    "affiliations": [{"institution": cfg["institution"], "role": rank.group(1) if rank else ""}],
                    "focus": after[:300], "city": cfg["city"], "phones": shared,
                },
            }
