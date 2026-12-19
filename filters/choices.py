"""Hair, body and makeup values with fixed IDs: the one list (choices.json) joined to the Shopify entries (type beauty_choice)."""
import json, os

C = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "choices.json"), encoding="utf-8"))
FIELDS = C["fields"]          # text field -> field with the IDs, e.g. care_focus -> focus_choice
VALUES = C["values"]          # text field -> {English value: entry handle}
Q = 'query{metaobjects(type:"beauty_choice",first:100){nodes{id handle}}}'

def load(gql):
    """{text field: {English value: entry ID}}. Stops when an entry is missing, so a product never loses a value silently."""
    r = gql(Q)
    if "errors" in r: raise SystemExit("beauty_choice: " + json.dumps(r["errors"])[:300])
    ids = {n["handle"]: n["id"] for n in r["data"]["metaobjects"]["nodes"]}
    missing = [h for v in VALUES.values() for h in v.values() if h not in ids]
    if missing: raise SystemExit("beauty_choice entries missing in Shopify: " + ", ".join(missing))
    return {k: {en: ids[h] for en, h in v.items()} for k, v in VALUES.items()}
