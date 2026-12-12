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

## Sources added 2026-12-12

- **agendamedica**: Agenda Médica Colombiana (partner). Searches "Dermatologia" and "Estetica", alone and with each
  city of the site's own list, because one search shows at most 24 older-directory and 28 new-page results and has no
  pagination. Truncated searches are logged in `data/truncated.jsonl`. Clinics and companies are skipped.
- **minsalud**: the Ministerio de Salud list of professionals authorized for aesthetic procedures under Ley 2316 de
  2023 (built from ReTHUS; all profiles: dermatology, aesthetic medicine, plastic surgery, ENT, maxillofacial).
  Official file: https://www.minsalud.gov.co/sites/rid/Lists/BibliotecaDigital/RIDE/VS/TH/listado-de-profesionales-aplicacion-de-sustancias-modelantes-permitidas.pdf
  The Scribd document 853579596 is a third-party copy of it; use the official file, not Scribd.
  **Manual step:** Minsalud's robots.txt disallows automated access to `/sites/rid/Lists/`, so the sync never
  downloads it. A person saves it from a browser as `data/private/minsalud-ley2316.pdf`, then runs
  `python run.py sync --source minsalud --mode full`. Check the "ReTHUS corte" date on page 1 for a newer version.

Only dermatologists are listed publicly. Everyone else is kept with a category (`registry.category`): dermatologist,
aesthetic_doctor, aesthetician, plastic_surgeon, otorhinolaryngologist, maxillofacial_surgeon, other.

Official-list records have no city or contacts, so `dirlib/registry.py` links them deterministically: same
registration number, or one single person whose name is compatible and whose specialty agrees. Two or more
matches become candidates for the admin, never merges.

## Identity numbers (cédula): safeguards

1. **Only official publications or the professional.** A number is stored only when an official source publishes it
   (today: the Minsalud list above) or the professional gives it while claiming their profile. `private.OFFICIAL`
   and the import's `OFFICIAL` list enforce this.
2. **Never decoded from addresses.** Agenda Médica's older profile addresses embed an identity number in base64.
   It is never decoded, stored or compared; the record id is an HMAC of the address (`private.opaque`).
3. **Never in git, logs or reports.** Numbers live only in `data/private/identity.json` (git-ignored) and, in the
   clinical database, encrypted in `practitioner_identity` (pgp_sym_encrypt with `DIRECTORY_ID_KEY`) with an HMAC
   for matching. Record ids are built from names, not numbers. Reports count people, never show numbers.
4. **Published is not verified.** A stored number means "published by the source". It becomes verified only through
   an authorized check: a ReTHUS public lookup done by a person (the site has a captcha; it is never automated or
   bypassed), or the professional's own document during claiming (`verified_method`).
5. **Purpose-limited.** Used only to link records to the same person and to verify identity when claiming. Never
   shown publicly, to patients, or exported. A professional can ask for it to be deleted (Ley 1581 de 2012).
