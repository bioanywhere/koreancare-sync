"""Ministerio de Salud y Protección Social: "Directorio de Talento Humano en Salud habilitado para la realización de
procedimientos médico-quirúrgicos con fines estéticos - Ley 2316 de 2023" (built from ReTHUS).

Official PDF (the Scribd copy at es.scribd.com/document/853579596 is a third-party re-upload of this same file):
  https://www.minsalud.gov.co/sites/rid/Lists/BibliotecaDigital/RIDE/VS/TH/listado-de-profesionales-aplicacion-de-sustancias-modelantes-permitidas.pdf
The version read on 2026-12-12 says "ReTHUS corte 26 de mayo de 2025" (file Last-Modified 2025-11-26).

Every person in the list is processed, whatever the profile: dermatology (M03), aesthetic medicine (M10), plastic
surgery (Q03 and its sub-profiles), otorhinolaryngology (Q08), maxillofacial surgery (OD07...). Each record keeps
the ReTHUS profile code and name, the date of the administrative act and the ethics/disciplinary sanction note.

Identity numbers: the list publishes each person's document type and number. They are kept ONLY in the private,
git-ignored store (dirlib.private.save_identities), never in records, people.json, logs or reports. Record ids are
built from the name and profile code, never from the number.

Text extraction uses pdftotext -raw (poppler/xpdf, deterministic, no network). Rows that wrap across lines are
joined; each record ends at its sanction text ("No reporta" or a suspension note).
"""
import hashlib, os, re, shutil, subprocess, tempfile
from dirlib import http, normalize as N, private

SOURCE = "minsalud"
URL = ("https://www.minsalud.gov.co/sites/rid/Lists/BibliotecaDigital/RIDE/VS/TH/"
       "listado-de-profesionales-aplicacion-de-sustancias-modelantes-permitidas.pdf")

PROFILES = {  # ReTHUS profile code prefix -> directory specialty
    "M03": "Dermatology", "M10": "Aesthetic medicine", "Q03": "Plastic surgery", "Q08": "Otorhinolaryngology",
    "OD07": "Maxillofacial surgery",
}
FURNITURE = re.compile(r"^(Página \||Fuente: Registro|_{5,}|Ministerio de Salud y Protección Social$|Dirección: Carrera 13|"
                       r"Conmutador en|Resto del país|Directorio de Talento Humano|Las personas relacionadas|"
                       r"y especialidades médicas|Nota 1|por el Ministerio de Educación|Nota 2|autorizado para ejercer|"
                       r"Nombres Apellidos|F\. Acto$|Administrativo$|Sanciones ético-$|disciplinarias$|vigentes$)")
ROW = re.compile(
    r"(?P<names>[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ'´`.\- ]*?(?: 0)?) (?P<doc>CC|CE|PT|PA|PE|PEP|PPT|TI) (?P<num>[A-Z0-9]+) "
    r"(?P<code>(?:OD|[A-Z])\d{2,6}) (?P<prof>.+?) (?:(?P<date>\d{4}-\d{2}-\d{2}) )?"
    r"(?P<sanction>No reporta|Suspensi[oó]n.+?Fecha final \d{4}-\d{2}-\d{2}|Cancelaci[oó]n.+?\d{4}-\d{2}-\d{2})(?= |$)")


LOCAL = os.path.join(private.DIR, "minsalud-ley2316.pdf")


def _pdf(max_age_days=None):
    """The official PDF, downloaded by a person. Minsalud's robots.txt disallows automated access to /sites/rid/Lists/,
    so the sync never fetches it. Save it from a browser as data/private/minsalud-ley2316.pdf (git-ignored: it holds
    identity numbers). Returns (path, mtime, sha256)."""
    if not os.path.exists(LOCAL):
        raise http.Blocked(f"save {URL} from a browser as {LOCAL} (robots.txt disallows automated access)")
    with open(LOCAL, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    return LOCAL, os.path.getmtime(LOCAL), digest


def _text(pdf):
    exe = shutil.which("pdftotext")
    if not exe:
        raise RuntimeError("pdftotext is required (poppler-utils / xpdf)")
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "list.txt")
        subprocess.run([exe, "-enc", "UTF-8", "-raw", pdf, out], check=True, capture_output=True)
        with open(out, encoding="utf-8") as f:
            return f.read()


def parse(text):
    """Returns (rows, cut_off). rows: dicts with names, doc, num, code, prof, date, sanction."""
    cut = re.search(r"ReTHUS corte (\d{1,2} de \w+ de \d{4})", text)
    lines = [ln.strip() for ln in text.splitlines()]
    body = " ".join(ln for ln in lines if ln and not FURNITURE.match(ln))
    body = re.sub(r"\s+", " ", body)
    rows, pos = [], 0
    while True:
        m = ROW.search(body, pos)
        if not m:
            break
        row = {k: (v or "").strip() for k, v in m.groupdict().items()}
        row["names"] = re.sub(r"\s+0$", "", row["names"])  # the list writes a missing second surname as "0"
        rows.append(row)
        pos = m.end()
    return rows, cut.group(1) if cut else ""


def specialty(code, prof):
    for k, v in PROFILES.items():
        if code.startswith(k):
            return v
    return prof.title()


def records(max_age_days=None, stats=None):
    pdf, fetched_at, digest = _pdf(max_age_days)
    rows, cut = parse(_text(pdf))
    identities, used = {}, set()
    for r in rows:
        key = N.name_key(r["names"])
        if len(key.split()) < 2:
            if stats is not None:
                stats["skipped_short_name"] += 1
            continue
        ext = f"{key.replace(' ', '-')}~{r['code'].lower()}"
        n = 2
        while ext in used:  # two people with the same name and profile
            ext = f"{key.replace(' ', '-')}~{r['code'].lower()}~{n}"
            n += 1
        used.add(ext)
        identities[ext] = {"type": r["doc"], "number": r["num"], "published": "ReTHUS corte " + cut}
        spec = specialty(r["code"], r["prof"])
        yield {
            "source": SOURCE, "ext_id": ext, "url": URL, "fetched_at": fetched_at,
            "name": N.display_name(r["names"]),
            "fields": {
                "specialties": [spec],
                "rethus_profile": {"code": r["code"], "name": r["prof"].strip().title()},
                "rethus_act_date": r["date"] or None,
                "sanctions": r["sanction"],
                "official_list": {"name": "Ley 2316 de 2023 (Minsalud, ReTHUS)", "cut_off": cut, "pdf_sha256": digest[:16]},
            },
        }
    if stats is not None:
        stats["rows_in_pdf"] = len(rows)
    private.save_identities(SOURCE, identities)
