"""Linking official registry records (Minsalud / ReTHUS list) to people found in the other sources.

An official record has the legal full name, the ReTHUS profile and an identity number (kept privately), but no city,
phone or email, so the usual merge rules cannot apply. Deterministic rule, per official record:
  1. The identity number equals a person's professional registration number from another source -> link.
  2. Otherwise, people whose name is compatible (same words in any order, or all of the person's words inside the
     legal name with a given name and a surname among them, or a near-identical spelling) AND whose specialties
     agree (or who have none). If no other official record matches any of them -> link them all: the official
     legal name explains each spelling, so people our sources still had apart are joined. If another official
     record also matches one of them -> candidates for review in the admin, no link.
  3. No one -> the official record becomes a new person.
Pairs decided "different" in the admin (distinct.json) are never linked.
"""
import collections, difflib
from dirlib import normalize as N, private

REGISTRIES = {"minsalud"}

CATEGORIES = [  # first match wins
    ("Dermatology", "dermatologist"),
    ("Aesthetic medicine", "aesthetic_doctor"),
    ("Aesthetician", "aesthetician"),
    ("Plastic surgery", "plastic_surgeon"),
    ("Otorhinolaryngology", "otorhinolaryngologist"),
    ("Maxillofacial surgery", "maxillofacial_surgeon"),
]


def category(specs):
    for spec, cat in CATEGORIES:
        if spec in specs:
            return cat
    return "other"


def _ref(r):
    return f"{r['source']}:{r['ext_id']}"


def compatible(legal, name):
    """'exact' | 'contained' | 'close' | None for an official legal name and a name from another source."""
    a, b = N.name_key(legal).split(), N.name_key(name).split()
    if len(b) < 2:
        return None
    if sorted(a) == sorted(b):
        return "exact"
    if set(b) <= set(a):
        given, surnames = set(a[:-2]) or {a[0]}, set(a[-2:])
        if b and (given & set(b)) and (surnames & set(b)):
            return "contained"
    if difflib.SequenceMatcher(None, " ".join(sorted(a)), " ".join(sorted(b))).ratio() >= 0.92:
        return "close"
    return None


def attach(people, official, distinct=()):
    distinct = {frozenset(p) for p in distinct}
    ids = private.load_identities()
    by_tok = collections.defaultdict(set)
    for i, p in enumerate(people):
        for t in N.name_key(p["name"]).split():
            by_tok[t].add(i)
    by_reg = collections.defaultdict(set)
    for i, p in enumerate(people):
        reg = (p["fields"].get("registration") or {}).get("value")
        if reg:
            by_reg[str(reg).strip().lstrip("0")].add(i)
    proposals, cands, wanted = {}, [], {}
    for r in official:
        if r.get("gone"):
            continue
        rref = _ref(r)
        spec = set(r["fields"].get("specialties", []))
        num = ((ids.get(r["source"]) or {}).get(r["ext_id"]) or {}).get("number", "").lstrip("0")
        hits = {}
        for i in by_reg.get(num, ()) if num else ():
            hits[i] = "same registration number"
        if not hits:
            pool = set()
            for t in N.name_key(r["name"]).split():
                pool |= by_tok.get(t, set())
            for i in pool:
                p = people[i]
                how = compatible(r["name"], p["name"])
                pspec = {s["value"] for s in p["fields"].get("specialties", [])}
                if how and (not pspec or pspec & spec):
                    hits[i] = f"{how} name, specialty agrees"
        hits = {i: w for i, w in hits.items()
                if not any(frozenset((rref, _ref(x))) in distinct for x in people[i]["records"])}
        for i, why in hits.items():
            proposals.setdefault(i, []).append((rref, why))
        wanted[rref] = sorted(hits)
    links = []
    for rref, idx in wanted.items():
        if not idx:
            continue
        contested = [i for i in idx if len(proposals[i]) > 1]
        if not contested:
            # One official record and the people it matches: they are one person (the official legal name
            # explains each spelling), so they are all linked, even when our sources still had them apart.
            links.append(sorted({_ref(people[i]["records"][0]) for i in idx}) + [rref])
        else:  # another official record also points at one of them: a person decides
            for i in idx:
                cands.append({"records": [_ref(people[i]["records"][0]), rref],
                              "why": [proposals[i][0][1], "several official records match"]})
    return links, cands
