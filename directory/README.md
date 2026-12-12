# Dermatologist directory sync (Colombia first)

Collects dermatologists from partner sources, consolidates them into people with a permanent ID, and keeps the source of every field.

- The plan is `hammockpreneur/docs/koreancare-dermatologist-directory-plan.md` (branch pro-workspace).
- The owner holds permissions and partnerships with the sources (recorded 2026-12-11).
- It uses the Python standard library only. It is deterministic and cached, and runs without Claude.

## Commands
```
python directory/run.py selftest
python directory/run.py testcases                       # the two validation cases (testcases.json)
python directory/run.py sync --source asocolderma --mode full
python directory/run.py sync --source doctoralia --mode incremental [--max N] [--only <slug>] [--dry-run]
python directory/run.py sync --source faculty
python directory/run.py consolidate                     # -> data/people.json, candidates.json, merges.json
```

## Sources (connectors/)
| Source | Discovery | Per person |
|---|---|---|
| `asocolderma` | Directory listing, 60 per page (about 21 pages) | `/perfil-medico/<slug>`: services, laser, phones with labels, public email, website, address, coordinates, photo |
| `doctoralia` | `/dermatologo?page=N` | `/perfil/<slug>`: registration (tarjeta profesional), prices, video, education, rating, photo, coordinates, booking link |
| `faculty` | Configured staff pages (Univalle) | Affiliation and focus. Contacts on these pages are institutional and marked shared. |

To add a source, write a module with `record(...)` and `discover(...)` (or `records()`), then register it in `run.py`. To add a country, give its records `country` and its phone and city rules in `dirlib/normalize.py`.

## Rules built into the code
- An identified user agent, robots.txt honoured, and at least 2 seconds between requests to a host.
- Every page is cached on disk (`cache/`, not committed). Incremental runs re-fetch only pages older than `refetch_after_days`.
- A 401/403/429 response, a challenge page, a captcha or a cross-domain redirect stops that source with `BLOCKED` in `runs.log`. Nothing is worked around; use the partner's access route instead.
- Merging (`dirlib/match.py`):
  - Records merge automatically when they share a non-shared email, phone or registration number, or have the same full name plus the same city, address or phone.
  - Same name with a different city goes to `candidates.json` for a person to decide.
  - Records never merge on a shared contact, i.e. a phone or email that appears under more than one name, or an institutional line.
  - Records with different registration numbers never merge.
- Permanent IDs: `ids.json` maps each source record to a person ID and is only ever added to. When two people merge, the older ID wins and the other is kept as `merged_ids`.
- `removed.json` holds IDs that are never recreated (opt-out or removal requests). `distinct.json` holds pairs a person decided are different people.
- History and errors:
  - `runs.log`: one line per run.
  - `changes.jsonl`: what changed, per record and field.
  - `errors.jsonl`: one bad profile never stops a run.
  - `state.json`: a cursor, so an interrupted full run resumes where it stopped.
- When a full run completes discovery, records it no longer sees are marked `gone`, never deleted.

## Not here yet
- Writing to the clinical database. Decided in the plan: a signed import endpoint on pro.koreancare.ai, which also enforces "never overwrite what a dermatologist entered or a reviewer verified".
- The nightly schedule hook (`schedule.json` holds the intended cadence).
- REPS open data and Google Place IDs.
