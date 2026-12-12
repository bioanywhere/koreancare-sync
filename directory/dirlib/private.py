"""Private, never-committed data for the directory sync (data/private/, git-ignored).

- key           a random secret for opaque(): stable record ids for pages whose address embeds a personal number.
- identity.json identity documents published by an official source (today: the Ministerio de Salud list under
                Ley 2316 de 2023, built from ReTHUS), keyed by source record. The import copies them into the
                restricted practitioner_identity table; they never enter people.json, git, logs or reports.

Safeguards (see README "Identity numbers"):
  * Only an official publication may supply a number (source must be in OFFICIAL). Numbers decoded from website
    addresses or guessed from other identifiers are never stored.
  * A stored number is "published", not "verified": it is verified only when an authorized check confirms it
    (ReTHUS lookup by a person, or the professional's own document during claiming in Korean Care Pro).
  * Numbers are only used to link records to the same person and to verify identity; never shown or exported.
"""
import hashlib, hmac, json, os, secrets

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("KC_DIR_PRIVATE", os.path.join(HERE, "data", "private"))
OFFICIAL = {"minsalud"}


def _key():
    os.makedirs(DIR, exist_ok=True)
    p = os.path.join(DIR, "key")
    if not os.path.exists(p):
        with open(p, "w") as f:
            f.write(secrets.token_hex(32))
    with open(p) as f:
        return f.read().strip().encode()


def opaque(value):
    """A stable, non-reversible id for a value that must not be stored (HMAC-SHA256, 16 hex characters)."""
    return hmac.new(_key(), str(value).encode(), hashlib.sha256).hexdigest()[:16]


def save_identities(source, rows):
    """rows: {ext_id: {"type": "CC", "number": "...", "published": "YYYY-MM-DD"}} from an official source only."""
    if source not in OFFICIAL:
        raise ValueError(f"{source} is not an official source; identity numbers are not stored from it")
    os.makedirs(DIR, exist_ok=True)
    p = os.path.join(DIR, "identity.json")
    data = load_identities()
    data[source] = rows
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def load_identities():
    p = os.path.join(DIR, "identity.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)
