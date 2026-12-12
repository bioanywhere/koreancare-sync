"""Dermatologist directory sync: deterministic, cached, resumable. Runs without Claude.

  python directory/run.py testcases                       # the two validation cases, every source
  python directory/run.py sync --source asocolderma --mode full [--max N] [--dry-run]
  python directory/run.py sync --source doctoralia --mode incremental
  python directory/run.py consolidate                     # records -> people, candidates, coverage
  python directory/run.py selftest

Files (committed): records/<source>.jsonl, people.json, candidates.json, ids.json, removed.json,
state.json, runs.log, changes.jsonl, errors.jsonl, last_run.md. The page cache (cache/) is not committed.
Schedules: schedule.json (read by the nightly routine).
"""
import argparse, collections, datetime, hashlib, json, os, re, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dirlib import http, match, normalize as N  # noqa: E402
from connectors import agendamedica, asocolderma, doctoralia, faculty, minsalud  # noqa: E402
from dirlib import registry  # noqa: E402

DATA = os.environ.get("KC_DIR_DATA", os.path.join(HERE, "data"))
CONNECTORS = {"asocolderma": asocolderma, "doctoralia": doctoralia, "faculty": faculty,
              "agendamedica": agendamedica, "minsalud": minsalud}
WHOLE = {"faculty", "agendamedica", "minsalud"}  # connectors that yield all their records from records()


def _p(*a):
    return os.path.join(DATA, *a)


def load_json(name, default):
    try:
        with open(_p(name), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save_json(name, obj):
    os.makedirs(os.path.dirname(_p(name)), exist_ok=True)
    tmp = _p(name) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, _p(name))


def append(name, obj):
    os.makedirs(DATA, exist_ok=True)
    with open(_p(name), "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n")


def load_records(source):
    out = {}
    try:
        with open(_p("records", source + ".jsonl"), encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                out[r["ext_id"]] = r
    except FileNotFoundError:
        pass
    return out


def save_records(source, recs):
    os.makedirs(_p("records"), exist_ok=True)
    with open(_p("records", source + ".jsonl"), "w", encoding="utf-8") as f:
        for k in sorted(recs):
            f.write(json.dumps(recs[k], ensure_ascii=False, sort_keys=True) + "\n")


def save_state(source, st):
    """Write only this source's entry, so runs of different sources can go in parallel."""
    cur = load_json("state.json", {})
    cur[source] = st
    save_json("state.json", cur)


def fingerprint(r):
    body = {k: v for k, v in r.items() if k not in ("fetched_at",)}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def upsert(source, recs, new, run_id, dry):
    """Store a record if it changed; log the change. Returns 'new' | 'changed' | 'same' | 'gone'."""
    old = recs.get(new["ext_id"])
    new["hash"] = fingerprint(new)
    if old and old.get("hash") == new["hash"]:
        old["fetched_at"] = new["fetched_at"]
        return "same"
    kind = "gone" if new.get("gone") else ("changed" if old else "new")
    if old and old.get("gone") and new.get("gone"):
        return "same"
    if not dry:
        recs[new["ext_id"]] = new
        changed = sorted(k for k in set((old or {}).get("fields", {})) | set(new.get("fields", {}))
                         if (old or {}).get("fields", {}).get(k) != new.get("fields", {}).get(k))
        append("changes.jsonl", {"run": run_id, "source": source, "ext_id": new["ext_id"], "kind": kind, "fields": changed})
    return kind


# ---------------------------------------------------------------- sync
def sync(source, mode, max_n=None, dry=False, only=None):
    conn = CONNECTORS[source]
    sched = load_json("../schedule.json", {}).get(source, {})
    max_age = None if mode == "full" else sched.get("refetch_after_days", 7)
    if mode == "full":
        max_age = 0  # refetch everything (still polite: one request per delay)
    state = load_json("state.json", {})
    st = state.setdefault(source, {})
    run_id = datetime.datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + source
    recs = load_records(source)
    stats = collections.Counter()
    started = time.time()
    seen = set()
    err = None
    try:
        if source in WHOLE:
            extra = collections.Counter()
            gen = conn.records(max_age_days=max_age) if source == "faculty" else conn.records(max_age_days=max_age, stats=extra)
            for r in gen:
                stats[upsert(source, recs, r, run_id, dry)] += 1
                seen.add(r["ext_id"])
            stats.update({k: v for k, v in extra.items() if isinstance(v, int)})
            if source != "faculty" and not max_n:  # a complete pass: anything not seen is gone from the source
                for k, r in list(recs.items()):
                    if k not in seen and not r.get("gone"):
                        stats[upsert(source, recs, dict(r, gone=True, fetched_at=time.time()), run_id, dry)] += 1
            if extra.get("truncated"):
                append("truncated.jsonl", {"run": run_id, "source": source, "queries": extra["truncated"]})
        else:
            start = st.get("cursor_page", 0 if source == "asocolderma" else 1) if st.get("status") == "interrupted" else (0 if source == "asocolderma" else 1)
            items = [(0, {"slug": only})] if only else conn.discover(max_age_days=None if mode == "incremental" else 0, start_page=start)
            for page, item in items:
                slug = item["slug"] if isinstance(item, dict) else item
                st.update(cursor_page=page, status="interrupted")
                try:
                    r = conn.record(slug, row=item, max_age_days=max_age) if source == "asocolderma" else conn.record(slug, max_age_days=max_age)
                except http.Blocked:
                    raise
                except Exception as e:  # a bad profile never stops the run
                    append("errors.jsonl", {"run": run_id, "source": source, "ext_id": slug, "error": repr(e)})
                    stats["error"] += 1
                    continue
                stats[upsert(source, recs, r, run_id, dry)] += 1
                seen.add(slug)
                if max_n and len(seen) >= max_n:
                    break
                if len(seen) % 25 == 0 and not dry:
                    save_records(source, recs)
                    save_state(source, st)
            else:
                st["status"] = "complete"
            if not max_n and not only and mode == "full" and st.get("status") == "complete":
                # discovery finished: anything not seen this run is gone from the source
                for k, r in recs.items():
                    if k not in seen and not r.get("gone"):
                        stats[upsert(source, recs, dict(r, gone=True, fetched_at=time.time()), run_id, dry)] += 1
            if max_n or only:
                st["status"] = "partial"
    except http.Blocked as e:
        err = f"BLOCKED: {e}. Use the partner access route; no workaround attempted."
    except Exception:
        err = traceback.format_exc(limit=3)
    finally:
        if not dry:
            save_records(source, recs)
            st.update(last_run=run_id, last_mode=mode)
            if not err and st.get("status") != "interrupted":
                st["last_good"] = run_id
            save_state(source, st)
            line = {"run": run_id, "source": source, "mode": mode, "seconds": round(time.time() - started),
                    "stats": dict(stats), "error": err}
            append("runs.log", line)
    return stats, err


# ---------------------------------------------------------------- consolidate
def infer_cities(records, max_km=20, min_points=3):
    """Fill a missing city from the record's coordinates: the nearest city centroid built from records that
    state both a city and coordinates (local data only, no geocoding service). Marked city_from="coords"."""
    import math
    pts = collections.defaultdict(list)
    names = collections.defaultdict(collections.Counter)
    for r in records:
        f = r.get("fields") or {}
        if f.get("city") and f.get("coords") and f.get("city_from") != "coords":
            k = N.city_key(f["city"])
            pts[k].append(f["coords"])
            names[k][f["city"]] += 1
    cents = {k: (sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v)) for k, v in pts.items() if len(v) >= min_points}

    def km(a, b):
        dy = (a[0] - b[0]) * 111.0
        dx = (a[1] - b[1]) * 111.0 * math.cos(math.radians(a[0]))
        return math.hypot(dx, dy)
    filled = 0
    for r in records:
        f = r.get("fields") or {}
        if f.get("city") or not f.get("coords") or not cents:
            continue
        k, c = min(cents.items(), key=lambda kv: km(f["coords"], kv[1]))
        if km(f["coords"], c) <= max_km:
            f["city"], f["city_from"] = names[k].most_common(1)[0][0], "coords"
            filled += 1
    return filled


def consolidate(write=True, records=None):
    if records is None:
        records = [r for s in CONNECTORS for r in load_records(s).values()]
    infer_cities(records)
    removed = set(load_json("removed.json", []))
    ids = load_json("ids.json", {})  # record ref -> permanent person id (append-only)
    sticky = collections.defaultdict(list)
    for r, pid in sorted(ids.items()):
        sticky[pid].append(r)
    distinct_pairs = load_json("distinct.json", [])  # [[ref, ref], ...] decided in the admin
    # Official registry records (no city or contacts) are linked by their own deterministic pass, then everything
    # is consolidated together with those links kept as sticky groups (dirlib/registry.py).
    others = [r for r in records if r["source"] not in registry.REGISTRIES]
    base, _, _ = match.consolidate(others, sticky=list(sticky.values()), distinct=distinct_pairs)
    links, reg_cands = registry.attach(base, [r for r in records if r["source"] in registry.REGISTRIES], distinct_pairs)
    people, cands, merges = match.consolidate(records, sticky=list(sticky.values()) + links, distinct=distinct_pairs)
    merges += [{"records": g, "why": ["official registry: name and specialty agree, one match"]} for g in links]
    distinct = set()  # pairs are already excluded inside match.consolidate
    for p in people:
        refs = [f"{r['source']}:{r['ext_id']}" for r in p["records"]]
        known = sorted({ids[r] for r in refs if r in ids})
        p["id"] = known[0] if known else p["id"]
        if len(known) > 1:
            p["merged_ids"] = known[1:]
        for r in refs:
            ids.setdefault(r, p["id"])
    people = [p for p in people if p["id"] not in removed]
    for p in people:  # every professional is kept with a category; all but "other" are listed (dermatology first)
        specs = {s["value"] for s in p["fields"].get("specialties", [])}
        p["category"] = registry.category(specs)
        p["listed"] = p["category"] != "other"
    by_ref = {f"{r['source']}:{r['ext_id']}": p["id"] for p in people for r in p["records"]}
    cands = cands + reg_cands
    cands = [dict(c, a=by_ref.get(c["records"][0]), b=by_ref.get(c["records"][1])) for c in cands
             if tuple(sorted((by_ref.get(c["records"][0], ""), by_ref.get(c["records"][1], "")))) not in distinct]
    if write:
        save_json("ids.json", ids)
        save_json("people.json", sorted(people, key=lambda p: N.name_key(p["name"])))
        save_json("candidates.json", cands)
        save_json("merges.json", merges)
    return people, cands, merges


def coverage(people):
    n = len(people)
    by_city = collections.Counter(N.city_key((p["fields"].get("city") or {}).get("value", "")) or "(unknown)" for p in people)
    c = lambda pred: sum(1 for p in people if pred(p))
    return {
        "people": n,
        "with_email": c(lambda p: p["has_email"]),
        "with_phone": c(lambda p: any(x["kind"] == "phone" and not x["shared"] for x in p["contacts"])),
        "with_registration": c(lambda p: "registration" in p["fields"]),
        "with_coords": c(lambda p: "coords" in p["fields"]),
        "with_conflicts": c(lambda p: p["conflicts"]),
        "multi_source": c(lambda p: len({r["source"] for r in p["records"]}) > 1),
        "top_cities": by_city.most_common(15),
    }


def report():
    """data/coverage.md: what the directory holds now (no personal data in the report)."""
    everyone = load_json("people.json", [])
    people = [p for p in everyone if p.get("listed", True)]
    excluded = len(everyone) - len(people)
    cands = load_json("candidates.json", [])
    merges = load_json("merges.json", [])
    recs = {s: load_records(s) for s in CONNECTORS}
    n = len(people) or 1
    pct = lambda k: f"{k} ({100 * k / n:.0f}%)"
    c = lambda pred: sum(1 for p in people if pred(p))
    src_sets = collections.Counter(" + ".join(sorted({r["source"] for r in p["records"]})) for p in people)
    by_city = collections.Counter(((p["fields"].get("city") or {}).get("value") or "(no city)") for p in people)
    city_norm, label = collections.Counter(), {}
    for city, k in sorted(by_city.items(), key=lambda kv: -kv[1]):
        key = N.city_key(city) if city != "(no city)" else city
        label.setdefault(key, re.sub(r"\s*D\.?\s*C\.?$", "", city).strip())
        city_norm[label[key]] += k
    runs = []
    try:
        with open(_p("runs.log"), encoding="utf-8") as f:
            runs = [json.loads(l) for l in f][-6:]
    except FileNotFoundError:
        pass
    lines = [
        f"# Dermatologist directory: coverage ({datetime.date.today()})", "",
        "| Measure | Count |", "|---|---|",
        f"| Unique dermatologists (listed) | {len(people)} |",
        f"| Excluded: not a dermatologist | {excluded} |",
        f"| With a professional email | {pct(c(lambda p: p['has_email']))} |",
        f"| With a phone (not shared) | {pct(c(lambda p: any(x['kind'] == 'phone' and not x['shared'] for x in p['contacts'])))} |",
        f"| With a mobile (possible WhatsApp) | {pct(c(lambda p: any(x.get('type') == 'mobile' and not x['shared'] for x in p['contacts'])))} |",
        f"| With a registration number | {pct(c(lambda p: 'registration' in p['fields']))} |",
        f"| With coordinates | {pct(c(lambda p: 'coords' in p['fields']))} |",
        f"| With a photo | {pct(c(lambda p: 'photo' in p['fields']))} |",
        f"| With prices | {pct(c(lambda p: 'prices' in p['fields']))} |",
        f"| Offering video consultation | {pct(c(lambda p: any(m['value'] == 'video' for m in p['fields'].get('modalities', []))))} |",
        f"| With no contact at all | {pct(c(lambda p: not p['contacts']))} |",
        f"| In more than one source | {pct(c(lambda p: len({r['source'] for r in p['records']}) > 1))} |",
        f"| With a field conflict between sources | {pct(c(lambda p: p['conflicts']))} |",
        f"| Automatic merges this run | {len(merges)} |",
        f"| Possible duplicates for review | {len(cands)} |",
        "", "## Source records", "", "| Source | Records | Gone from source |", "|---|---|---|",
        *[f"| {s} | {len(r)} | {sum(1 for x in r.values() if x.get('gone'))} |" for s, r in recs.items()],
        "", "## People by source combination", "", "| Sources | People |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in src_sets.most_common()],
        "", "## Cities (top 30)", "", "| City | Dermatologists |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in city_norm.most_common(30)],
        f"", f"{len(city_norm)} distinct cities in all.",
        "", "## Latest runs", "", "| Run | Mode | Seconds | Result |", "|---|---|---|---|",
        *[f"| {r['run']} | {r['mode']} | {r['seconds']} | {r.get('error') or r['stats']} |" for r in runs],
    ]
    with open(_p("coverage.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return "\n".join(lines)


# ---------------------------------------------------------------- test cases
def testcases():
    cases = load_json("../testcases.json", [])
    records, log = [], []
    for case in cases:
        for src, ref in case["refs"].items():
            try:
                if src == "asocolderma":
                    rows = asocolderma.find(case["name"])
                    row = next((r for r in rows if r["slug"] == ref), None)
                    log.append(f"{case['name']}: AsoColDerma listing lookup found {len(rows)} row(s); city in listing: {row['city'] if row else '-'}")
                    records.append(asocolderma.record(ref, row=row))
                elif src == "doctoralia":
                    records.append(doctoralia.record(ref))
            except http.Blocked as e:
                log.append(f"{case['name']}: {src} BLOCKED ({e})")
    fac = [r for r in faculty.records() if any(N.name_key(r["name"]) == N.name_key(c["name"]) for c in cases)]
    log.append(f"faculty pages: {len(fac)} matching person(s)")
    records += fac
    people, cands, merges = consolidate(write=False, records=records)
    out = {"log": log, "people": people, "candidates": cands, "merges": merges, "records": records}
    save_json("testcases_result.json", out)
    return out


def selftest():
    assert N.phones("3187750199")[0]["e164"] == "+573187750199"
    assert N.phones("3087551", "Cali")[0]["e164"] == "+576023087551"
    assert N.phones("2415081")[0]["e164"] is None
    assert N.address_key("Calle 36N # 6A-65 World Trade Center") == N.address_key("Calle 36N #6A-65,")
    assert N.coords("4.603118234411", "-74.091796875") is None
    assert N.name_key("Dra. Natalia Montoya Moreno") == N.name_key("NATALIA MONTOYA MORENO")
    a = {"source": "x", "ext_id": "1", "url": "", "fetched_at": 0, "name": "Ana Pérez Gómez", "fields": {"city": "Cali", "phones": N.phones("6025551234")}}
    b = {"source": "y", "ext_id": "2", "url": "", "fetched_at": 0, "name": "Luis Rojas Díaz", "fields": {"city": "Cali", "phones": N.phones("6025551234")}}
    people, cands, _ = match.consolidate([a, b])
    assert len(people) == 2 and not cands, "a shared clinic phone must not merge two people"
    c = dict(a, source="y", ext_id="3", fields={"city": "Medellín", "phones": []})
    people, cands, _ = match.consolidate([dict(a, fields={"city": "Cali", "phones": []}), c])
    assert len(people) == 2 and len(cands) == 1, "same name, different city -> a candidate, not a merge"
    x = dict(a, fields={"city": "Cali", "phones": []})
    y = dict(a, source="y", ext_id="9", fields={"city": "Bello", "phones": []})
    people, cands, _ = match.consolidate([x, y], sticky=[["x:1", "y:9"]])
    assert len(people) == 1, "an earlier merge must stick"
    people, cands, _ = match.consolidate([x, y], sticky=[["x:1", "y:9"]], distinct=[["x:1", "y:9"]])
    assert len(people) == 2 and not cands, "a pair marked distinct is never merged or proposed again"
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sync")
    s.add_argument("--source", required=True, choices=sorted(CONNECTORS))
    s.add_argument("--mode", default="incremental", choices=["full", "incremental"])
    s.add_argument("--max", type=int)
    s.add_argument("--only")
    s.add_argument("--dry-run", action="store_true")
    sp.add_parser("consolidate")
    sp.add_parser("testcases")
    sp.add_parser("selftest")
    sp.add_parser("report")
    a = ap.parse_args()
    if a.cmd == "selftest":
        selftest()
    elif a.cmd == "report":
        print(report())
    elif a.cmd == "testcases":
        out = testcases()
        print("\n".join(out["log"]))
        print(json.dumps(coverage(out["people"]), ensure_ascii=False))
    elif a.cmd == "consolidate":
        people, cands, merges = consolidate()
        print(json.dumps(dict(coverage(people), candidates=len(cands), auto_merges=len(merges)), ensure_ascii=False, indent=1))
    else:
        stats, err = sync(a.source, a.mode, a.max, a.dry_run, a.only)
        print(dict(stats), err or "ok")
        sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
