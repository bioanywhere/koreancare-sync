"""Consolidation: source records -> people, with every field's sources and conflicts.

Merge rules (deterministic; same input -> same output):
  auto-merge  when two records share a non-shared email, a non-shared phone, or a registration number;
              or the same full name (>= 3 name words) AND the same city, address or phone.
  candidate   (for a person in the admin to decide) when the full name is the same but the city differs,
              or the names differ only slightly and one strong signal agrees.
  never       on a contact marked shared (clinic switchboard, institutional line or email), or when two
              records carry different registration numbers.
A phone or email seen on records with different names is marked shared automatically.
"""
import collections, difflib, hashlib, json
from dirlib import normalize as N

PRIORITY = {"self": 0, "reviewer": 0, "asocolderma": 1, "doctoralia": 2, "agendamedica": 3, "faculty": 3, "patient": 4,
            "minsalud": 5}  # the official list has legal names in capitals; other sources name people better


def _keys(r):
    f = r.get("fields", {})
    emails = {e for e in f.get("emails", [])}
    phones = {p["e164"] for p in f.get("phones", []) if p.get("e164") and not p.get("shared")}
    return emails, phones


def mark_shared(records):
    owners = collections.defaultdict(set)
    for r in records:
        emails, phones = _keys(r)
        for k in emails | phones:
            owners[k].add(N.name_key(r["name"]))
    shared = {k for k, names in owners.items() if len(names) > 1}
    for r in records:
        f = r.get("fields", {})
        for p in f.get("phones", []):
            if p.get("e164") in shared:
                p["shared"] = True
        f["emails"] = [e for e in f.get("emails", []) if e not in shared]
        f.setdefault("shared_emails", []).extend(e for e in _keys(r)[0] if e in shared)
    return shared


def _same_name(a, b):
    ka, kb = N.name_key(a), N.name_key(b)
    if ka == kb and len(ka.split()) >= 3:
        return "exact"
    if ka == kb or difflib.SequenceMatcher(None, ka, kb).ratio() >= 0.92:
        return "close"
    ta, tb = ka.split(), kb.split()
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    if len(short) >= 2 and set(short) <= set(long_) and short[0] == long_[0]:
        return "partial"  # "Adolfo Gomez" vs "Adolfo Gomez Agamez"
    return None


def _km(a, b):
    import math
    dy = (a[0] - b[0]) * 111.0
    dx = (a[1] - b[1]) * 111.0 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


HOMONYMS = set()  # name keys seen more than once inside one source (set by consolidate)


def _pair(a, b):
    if "minsalud" in (a["source"], b["source"]):
        return None, []  # official registry records are linked by dirlib/registry.attach, never by name alone here
    fa, fb = a.get("fields", {}), b.get("fields", {})
    ra, rb = fa.get("registration"), fb.get("registration")
    if ra and rb and ra != rb:
        return None, ["different registration numbers"]
    ea, pa = _keys(a)
    eb, pb = _keys(b)
    why = []
    if ea & eb:
        why.append("same email")
    if pa & pb:
        why.append("same phone")
    if ra and ra == rb:
        why.append("same registration")
    nm = _same_name(a["name"], b["name"])
    ca, cb = N.city_key(fa.get("city", "")), N.city_key(fb.get("city", ""))
    aa, ab = N.address_key(fa.get("address", "")), N.address_key(fb.get("address", ""))
    if nm:
        why.append(f"{nm} name")
        if ca and ca == cb:
            why.append("same city")
        if aa and aa == ab:
            why.append("same address")
    strong = {"same email", "same phone", "same registration"} & set(why)
    if strong and (nm or len(strong) > 1):
        return "merge", why
    if nm == "exact" and ({"same city", "same address"} & set(why) or
                          ((not ca or not cb) and N.name_key(a["name"]) not in HOMONYMS)):
        return "merge", why
    if nm in ("partial", "close") and (strong or "same address" in why):
        return "merge", why  # "Myriam"/"Miryam" or "Adolfo Gomez"/"Adolfo Gómez Agámez" at the same office
    if nm == "exact" or (nm in ("close", "partial") and (strong or "same city" in why)):
        if ca and cb and ca != cb:
            why.append(f"city differs: {fa.get('city')} / {fb.get('city')}")
        return "candidate", why
    return None, why


def consolidate(records, sticky=(), distinct=()):
    """sticky: groups of record refs merged in earlier runs (kept together, so IDs never split silently).
    distinct: pairs of record refs a person decided are different people (never merged or proposed)."""
    records = [r for r in records if not r.get("gone")]
    distinct = {frozenset(p) for p in distinct}
    ref = lambda r: f"{r['source']}:{r['ext_id']}"
    mark_shared(records)
    per_source = collections.Counter((r["source"], N.name_key(r["name"])) for r in records)
    HOMONYMS.clear()
    HOMONYMS.update(k for (_, k), n in per_source.items() if n > 1)
    parent = list(range(len(records)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    # Blocking by surname to keep the pairwise step small at national scale.
    blocks = collections.defaultdict(list)
    for i, r in enumerate(records):
        toks = N.name_key(r["name"]).split()
        for t in toks[1:] or toks:
            blocks[t].append(i)
    seen, candidates, merges = set(), [], []
    for idx in blocks.values():
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                i, j = idx[x], idx[y]
                if (i, j) in seen or records[i]["source"] == records[j]["source"] and records[i]["ext_id"] == records[j]["ext_id"]:
                    continue
                seen.add((i, j))
                pair = frozenset((ref(records[i]), ref(records[j])))
                verdict, why = (None, []) if pair in distinct else _pair(records[i], records[j])
                if verdict == "merge":
                    parent[root(i)] = root(j)
                    merges.append((i, j, why))
                elif verdict == "candidate":
                    candidates.append((i, j, why))
    at = {ref(r): i for i, r in enumerate(records)}
    for group in sticky:
        idx = [at[g] for g in group if g in at]
        for i in idx[1:]:
            if frozenset((ref(records[idx[0]]), ref(records[i]))) not in distinct:
                parent[root(i)] = root(idx[0])
    groups = collections.defaultdict(list)
    for i in range(len(records)):
        groups[root(i)].append(records[i])
    people = [_person(g) for g in groups.values()]
    ref = lambda r: f"{r['source']}:{r['ext_id']}"
    pid = {ref(r): p["id"] for p in people for r in p["records"]}
    cands = [{"a": pid[ref(records[i])], "b": pid[ref(records[j])], "records": [ref(records[i]), ref(records[j])], "why": why}
             for i, j, why in candidates if pid[ref(records[i])] != pid[ref(records[j])]]
    return people, cands, [{"records": [ref(records[i]), ref(records[j])], "why": w} for i, j, w in merges]


def _person(recs):
    recs = sorted(recs, key=lambda r: (PRIORITY.get(r["source"], 9), r["source"], r["ext_id"]))
    fields, conflicts = {}, []
    def pick(field, norm=lambda v: v):
        vals = [(r["source"], r["fields"].get(field)) for r in recs if r.get("fields", {}).get(field)]
        if not vals:
            return
        by = collections.defaultdict(list)
        for s, v in vals:
            by[json.dumps(norm(v), ensure_ascii=False, sort_keys=True)].append((s, v))
        # most sources agreeing wins; ties go to the higher-priority source (list is priority-ordered)
        best = max(by.values(), key=lambda lst: (len(lst), -min(PRIORITY.get(s, 9) for s, _ in lst)))
        fields[field] = {"value": best[0][1], "sources": [s for s, _ in best]}
        if len(by) > 1:
            conflicts.append({"field": field, "values": {k: [s for s, _ in v] for k, v in by.items()},
                              "chosen": best[0][1]})
    for f in ("registration", "rating", "profile_text", "rethus_profile", "rethus_act_date", "sanctions", "official_list",
              "specialty_text"):
        pick(f)
    pick("city", N.city_key)
    pick("coords", lambda c: [round(c[0], 3), round(c[1], 3)])
    # Several offices or several photos are not contradictions: keep one primary, list the rest.
    for f in ("address", "photo"):
        pick(f, (lambda a: N.address_key(a) or N.fold(a)) if f == "address" else (lambda v: v))
        if conflicts and conflicts[-1]["field"] == f:
            conflicts.pop()
            others = [r["fields"][f] for r in recs if r.get("fields", {}).get(f) and r["fields"][f] != fields[f]["value"]]
            fields[f]["others"] = list(dict.fromkeys(others))
    # Coordinates a short distance apart agree (pins dropped on the same building or block).
    for c in list(conflicts):
        if c["field"] == "coords":
            pts = [json.loads(k) for k in c["values"]]
            if max(_km(p, q) for p in pts for q in pts) <= 2.0:
                conflicts.remove(c)
    for f in ("specialties", "services", "conditions", "education", "websites", "modalities", "affiliations", "prices", "booking"):
        merged = {}
        for r in recs:
            v = r.get("fields", {}).get(f)
            for item in (v if isinstance(v, list) else [v] if v else []):
                k = json.dumps(item, ensure_ascii=False, sort_keys=True) if not isinstance(item, str) else N.fold(item)
                merged.setdefault(k, {"value": item, "sources": []})["sources"].append(r["source"])
        if merged:
            fields[f] = list(merged.values())
    contacts = {}
    for r in recs:
        for p in r.get("fields", {}).get("phones", []):
            k = p.get("e164") or p["raw"]
            c = contacts.setdefault(("phone", k), {"kind": "phone", "value": k, "type": p["kind"], "label": p.get("label", ""),
                                                   "shared": bool(p.get("shared")), "note": p.get("note", ""), "sources": []})
            c["sources"].append(r["source"])
        for e in r.get("fields", {}).get("emails", []):
            contacts.setdefault(("email", e), {"kind": "email", "value": e, "shared": False, "sources": []})["sources"].append(r["source"])
    names = collections.Counter(N.display_name(r["name"]) for r in recs if r.get("name"))
    best_name = max(names.items(), key=lambda kv: (kv[1], sum(ch in "áéíóúñÁÉÍÓÚÑ" for ch in kv[0])))[0]
    first = recs[0]
    pid = "dir-" + hashlib.sha1(f"{first['source']}:{first['ext_id']}".encode()).hexdigest()[:10]
    return {
        "id": pid, "name": best_name, "country": "CO", "fields": fields,
        "contacts": sorted(contacts.values(), key=lambda c: (c["kind"], c["shared"], c["value"])),
        "has_email": any(c["kind"] == "email" and not c["shared"] for c in contacts.values()),
        "conflicts": conflicts,
        "records": [{"source": r["source"], "ext_id": r["ext_id"], "url": r["url"], "fetched_at": r["fetched_at"]} for r in recs],
    }
