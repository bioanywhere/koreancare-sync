#!/usr/bin/env python3
"""Step 3 of the ingredient database: parse and normalise supplier ingredient text.

Offline and deterministic. Reads  ../parsed/products.jsonl  (the `raw` field only),
the CosIng inventory CSV in  reference/  and  manual_aliases.tsv , and writes:

  ingredients_master.tsv, product_ingredients.jsonl, review_unmatched.tsv,
  review_space_splits.tsv, reference_synonyms_used.tsv, stats.json,
  NORMALIZATION_REPORT.md

Run:  python3 -I normalize.py      (no arguments, no network, no Shopify access)

The reference file is treated as data only: it is read with the csv module.
"""
import collections
import csv
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
PRODUCTS = os.path.join(HERE, '..', 'parsed', 'products.jsonl')
REF_CSV = os.path.join(HERE, 'reference', 'COSING_Ingredients-Fragrance_Inventory_v2.csv')
ALIASES = os.path.join(HERE, 'manual_aliases.tsv')
SPOTCHECK = os.path.join(HERE, 'spotcheck.tsv')
AUDIT_DISTINCT_NAMES = 12045      # from ../REPORT.md
AUDIT_WATER = 1681                # products with "Water" in ../REPORT.md
CANDIDATE_MIN_PRODUCTS = 3        # "appears in several products"
CANDIDATE_MIN_BRANDS = 2          # ...from more than one brand (shade variants share one text)
NON_COSMETIC_TAGS = {'colorlens', 'regulated-contact-lens'}   # lens material text, not INCI lists
SHORT_LIST = 5                    # fewer linked ingredients than this is never "complete"

# --------------------------------------------------------------------------- helpers


def key(s):
    """Comparison key: ignores case, whitespace, punctuation and hyphens."""
    return re.sub(r'[^A-Z0-9]', '', unicodedata.normalize('NFKC', s).upper())


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def squash(s):
    return re.sub(r'\s+', ' ', s).strip()


# --------------------------------------------------------------------------- reference

class Reference:
    def __init__(self):
        self.entries = {}          # ref_no -> dict
        self.key_to_id = {}        # key(INCI name) -> ref_no
        self.redirect = {}         # ref_no of a US/trivial-name entry -> ref_no of the EU INCI entry
        self.syn = {}              # key -> (ref_no, source text)
        self.manual = {}           # key -> (ref_no, alias text)
        self.collisions = 0
        self.loaded = False
        self.latest_update = ''

    def load(self):
        if not os.path.exists(REF_CSV):
            return
        with open(REF_CSV, encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        latest = None
        for r in rows:
            inci = squash(r['INCI name'])
            no = r['COSING Ref No'].strip()
            if not inci or not no:
                continue
            e = dict(no=no, inci=inci, cas=squash(r['CAS No']), functions=squash(r['Function']),
                     restriction=squash(r['Restriction'].replace('\n', '; ')),
                     desc=r['Chem/IUPAC Name / Description'].strip(),
                     inn=r['INN name'].strip(), pheur=r['Ph. Eur. Name'].strip())
            self.entries[no] = e
            try:
                d = datetime.datetime.strptime(r['Update Date'].strip(), '%d/%m/%Y').date()
                latest = d if latest is None or d > latest else latest
            except ValueError:
                pass
        self.latest_update = latest.isoformat() if latest else ''
        for no in sorted(self.entries, key=lambda n: (int(n) if n.isdigit() else 0, n)):
            k = key(self.entries[no]['inci'])
            if not k:
                continue
            if k in self.key_to_id:
                self.collisions += 1       # spelling variants of the same name inside CosIng
                continue
            self.key_to_id[k] = no
        # (a) cross-references inside CosIng: a trivial/US-name entry whose description is a
        #     synonym list naming exactly one "<INCI> (EU)" entry, e.g. WATER -> "Aqua (EU), ..."
        for no, e in self.entries.items():
            d = e['desc']
            if '(EU)' not in d or ' is ' in d or len(d) > 400:
                continue
            items = [squash(x) for x in d.split(',')]
            targets = set()
            for it in items:
                m = re.match(r'^(.*?)\s*\(EU\)$', it)
                if m and key(m.group(1)) in self.key_to_id:
                    targets.add(self.key_to_id[key(m.group(1))])
            targets.discard(no)
            if len(targets) != 1:
                continue
            t = targets.pop()
            self.redirect[no] = t
            for it in items:
                if '(' in it:
                    continue
                if len(it.split()) >= 2 and key(it) not in self.key_to_id:
                    self.syn.setdefault(key(it), (t, 'CosIng description of %s' % e['inci']))
        # (b) INN and Ph. Eur. names printed in the CosIng row itself
        pending = collections.defaultdict(set)
        for no, e in self.entries.items():
            for col, label in (('inn', 'INN name'), ('pheur', 'Ph. Eur. name')):
                for part in e[col].split(' / '):
                    part = squash(re.sub(r'\[[^\]]*\]', '', part))
                    k = key(part)
                    if len(k) >= 4 and k not in self.key_to_id:
                        pending[k].add((no, 'CosIng %s of %s' % (label, e['inci'])))
        for k, v in pending.items():
            if len({self.canon(n) for n, _ in v}) == 1 and k not in self.syn:
                n, src = sorted(v)[0]
                self.syn[k] = (self.canon(n), src)
        # (c) hand-written aliases
        if os.path.exists(ALIASES):
            with open(ALIASES, encoding='utf-8', newline='') as f:
                for r in csv.DictReader(f, delimiter='\t'):
                    tk = key(r['target_inci'])
                    if tk not in self.key_to_id:
                        sys.exit('manual alias target not in reference: %r' % r['target_inci'])
                    self.manual[key(r['alias'])] = (self.canon(self.key_to_id[tk]), r['alias'])
        self.loaded = True

    def canon(self, no):
        seen = set()
        while no in self.redirect and no not in seen:
            seen.add(no)
            no = self.redirect[no]
        return no


REF = Reference()
# Abbreviations that suppliers use as marketing shorthand ("AHA, BHA, PHA") although one of them
# (BHA = butylated hydroxyanisole) is also a real INCI name. Never matched automatically.
AMBIGUOUS = {'BHA', 'AHA', 'PHA', 'LHA'}
# first words of colour names such as "Chromium Oxide Greens (CI 77288)" that are also INCI names
ELEMENT_WORDS = {'CARBON', 'CHROMIUM', 'TIN', 'ZINC', 'GOLD', 'SILVER', 'COPPER'}
USED_SYN = collections.Counter()      # (kind, supplier key, target inci, source) -> uses

_r0_cache = {}


def r0(name):
    """Exact reference name, hand alias or reference-documented synonym. -> (ref_no, method)"""
    k = key(name)
    if k in _r0_cache:
        return _r0_cache[k]
    res = None
    if k and k not in AMBIGUOUS:
        if k in REF.key_to_id:
            no = REF.key_to_id[k]
            c = REF.canon(no)
            res = (c, 'exact' if c == no else 'cosing-cross-reference')
        elif k in REF.manual:
            res = (REF.manual[k][0], 'manual-alias')
        elif k in REF.syn:
            res = (REF.syn[k][0], 'cosing-synonym')
    _r0_cache[k] = res
    return res


PAREN = re.compile(r'[\(\[][^()\[\]]*[\)\]]')


def strip_parens(s):
    prev = None
    while prev != s:
        prev = s
        s = PAREN.sub(' ', s)
    return squash(s)


def r1(name):
    """r0, then the name without its parenthetical parts, then a parenthetical part alone."""
    res = r0(name)
    if res:
        return res
    if '(' not in name and '[' not in name:
        return None
    base = strip_parens(name)
    if base and base != name and '(' not in base and ')' not in base:
        res = r0(base)
        if res and re.fullmatch(r'[A-Z]{2,4}', base):
            # "BHA (Salicylic Acid)": a marketing abbreviation explained in brackets; trust the brackets
            inner = [r0(m.group(0)[1:-1]) for m in PAREN.finditer(name)]
            inner = {r[0] for r in inner if r}
            if len(inner) == 1 and res[0] not in inner:
                return (inner.pop(), 'parenthesis-content')
        if res:
            return (res[0], 'parenthesis-dropped')
    if not re.search(r'[\)\]]\s*$', name) and base:
        pass
    ids = set()
    for m in PAREN.finditer(name):
        inner = m.group(0)[1:-1]
        res = r0(inner)
        if not res:                      # "CI 15850:1" (a lake/salt of the same colour index number)
            mm = re.fullmatch(r'(?i)\s*(CI\s*\d{5})\s*:\s*\d\s*', inner)
            res = r0(mm.group(1)) if mm else None
        if res:
            ids.add(res[0])
    # "Red 7 Lake (CI 15850)": a short label followed by one bracketed reference name, nothing after it
    bw = base.split()
    if (len(ids) == 1 and re.search(r'[\)\]]\s*$', name) and len(PAREN.findall(name)) == 1
            and 1 <= len(bw) <= 4 and not re.search(r'[#:]', base)):
        # not when the label itself starts or ends with another reference name: that is two
        # ingredients run together ("Tocopherol Carmine (CI 75470)"), left to the word splitter
        for i in range(1, len(bw)):
            if r0(' '.join(bw[i:])):
                return None
            if r0(' '.join(bw[:i])) and not (i == 1 and bw[0].upper() in ELEMENT_WORDS):
                return None
        return (ids.pop(), 'parenthesis-content')
    return None


def r2(name):
    """r1, then "A / B / C" where every part is a name of one and the same reference entry."""
    res = r1(name)
    if res:
        return res
    if '/' in name or '\\' in name:
        parts = [squash(p) for p in re.split(r'[/\\]', name)]
        if len(parts) >= 2 and all(parts):
            rs = [r1(p) for p in parts]
            hit = [r for r in rs if r]
            # every part names the same entry, or (label in several languages) at least two
            # parts name the same entry and the remaining parts are not reference names at all
            rest_ok = all(len(p.split()) <= 4 and not re.search(r'[#:]', p) for p, r in zip(parts, rs) if not r)
            if hit and len({r[0] for r in hit}) == 1 and (len(hit) == len(rs) or len(hit) >= 2 and rest_ok):
                return (hit[0][0], 'same-ingredient-slash')
    return None


def slash_split(name):
    """"A/B" where A and B are two different reference names (never for ferments/polymers)."""
    if '/' not in name or re.search(r'(?i)ferment|polymer|extract$', name) and False:
        return None
    if re.search(r'(?i)ferment|polymer', name):
        return None
    parts = [squash(p) for p in name.split('/')]
    if len(parts) < 2 or not all(parts):
        return None
    rs = [r1(p) for p in parts]
    if all(rs) and len({r[0] for r in rs}) == len(rs):
        return [(p, r[0]) for p, r in zip(parts, rs)]
    return None


def space_split(text, partial=False):
    """Cut a run of words into known reference names.

    Full cover only (every word belongs to a known name) unless partial=True, which is used
    for long comma-less lines and requires >= 80 % of the words covered and >= 5 names.
    Returns a list of ('ing', spelling, ref_no) / ('unm', text) or None.
    """
    toks = text.split()
    n = len(toks)
    if n < 2 or n > 900:
        return None
    INF = 10 ** 9
    best = [INF] * (n + 1)
    back = [None] * (n + 1)
    best[n] = 0
    for i in range(n - 1, -1, -1):
        if partial and best[i + 1] + 1000 < best[i]:
            best[i] = best[i + 1] + 1000
            back[i] = (i + 1, None)
        if toks[i].startswith(('(', '[')):
            continue
        depth = 0
        for j in range(i + 1, min(n, i + 14) + 1):
            t = toks[j - 1]
            depth += t.count('(') + t.count('[') - t.count(')') - t.count(']')
            if depth != 0 or best[j] >= INF:
                continue
            res = r1(' '.join(toks[i:j]))
            # a name matched only through its bracketed part is a weaker piece than a direct match
            cost = 1.25 if res and res[1] == 'parenthesis-content' else 1
            if res and best[j] + cost < best[i]:
                best[i] = best[j] + cost
                back[i] = (j, res[0])
    if best[0] >= INF:
        return None
    out, i, run, covered, names = [], 0, [], 0, 0
    while i < n:
        j, rid = back[i]
        if rid is None:
            run.append(toks[i])
        else:
            if run:
                out.append(('unm', ' '.join(run)))
                run = []
            out.append(('ing', ' '.join(toks[i:j]), rid))
            covered += j - i
            names += 1
        i = j
    if run:
        out.append(('unm', ' '.join(run)))
    if partial:
        if names < 5 or covered < 0.8 * n:
            return None
    elif names < 2 or covered != n:
        return None
    return out


# --------------------------------------------------------------------------- text parsing

HEADING = re.compile(
    r'^[\W_]*(?:(full|all|whole|complete|key|main|featured|star|hero|core|active)[\s\-]*)?'
    r'ingredients?\b\s*[:：\-–—]?\s*', re.I)
KEY_WORDS = {'key', 'main', 'featured', 'star', 'hero', 'core', 'active'}
STOP = set('''the and for to of with is are helps help skin your that it its from by in on a an this
which as while provides provide contains contain our you can care without into at be or not has
have all also more than when after use used using'''.split())
MARKETING = re.compile(r'(?i)\b(complex|formula|technology|capsules?|patented|free|ingredients?|'
                       r'care|effect|types?|kinds?|layers?|material|content)\b|[™®]')
BENEFIT = re.compile(r'(?i)\b(absorbs?|softens?|soothes?|moisturi[sz]\w*|improves?|improving|protects?|protection|'
                     r'controls?|strengthen\w*|brighten\w*|hydrat\w+|reduces?|enhances?|retention|retension|'
                     r'exfoliat\w+|anti-\w+|nourish\w*|calms?|calming|soothing|firming|elasticity|wrinkles?|'
                     r'cruelty|hypoallergenic|vegan|paraben|tested|certified|skin)\b')
GENERIC = set('''extract leaf root flower fruit seed oil water powder juice bark stem peel ferment filtrate
acid alcohol gum wax butter complex essence bud sprout callus culture cell lysate sap resin kernel nut
berry herb whole plant natural pure'''.split())
EMOJI = re.compile('[\U0001F000-\U0001FAFF☀-➿⬀-⯿]')
DECOR_NUM = re.compile(r'(?i)[~≈]?\s*\d[\d.,]*\s*(?:%|ppm|ppb|mg/?g?|mcg|iu\b|㎎|g\b)')


def preclean(raw, flags):
    t = unicodedata.normalize('NFKC', raw)
    t = re.sub('[​‌‍﻿­]', '', t).replace('\r', '\n')
    t = t.replace('、', ',').replace('“', '"').replace('”', '"').replace('’', "'").replace('‘', "'")
    t2 = re.sub(r'(?im)sales restriction\s*:.*$', '', t)
    if t2 != t:
        flags.add('sales_restriction_removed')
    t = t2
    t2 = re.sub(r'(?i)\[[^\]]*free gift[^\]]*\]', ' ', t)
    if t2 != t:
        flags.add('gift_note_removed')
    t = t2
    t2 = re.sub(r'(?i)[\[\(]?\s*(?:\+\s*/\s*-|±)?\s*\(?(?:may contain|peut contenir)\)?\s*[:/]?\s*', ', ', t)
    t2 = re.sub(r'\[\s*\+\s*/\s*-\s*:?', ', ', t2)
    if t2 != t:
        flags.add('may_contain_list')
    t = t2
    t = re.sub(r'(?<![\d.])(\d)\s*,\s+(?=\d\s*-)', r'\1,', t)        # "1, 2-Hexanediol"
    # a heading printed in the middle of a line gets a line of its own
    t = re.sub(r'(?i)[ \t]*\b((?:full|key)[ \t]+ingredients?)\b[ \t]*:?[ \t]*', r'\n\1\n', t)
    t = re.sub(r'(?i)(?<=\S)[ \t]+(ingredients?)[ \t]*:[ \t]*', r'\n\1:\n', t)

    def bracket(m):
        inner = m.group(1)
        if ',' in inner:
            return ', ' + inner + ', '
        if re.fullmatch(r'(?i)\s*nano\s*', inner):
            return ' '
        flags.add('labels_removed')
        return ', \x01 '                                              # label marker, starts a new entry
    t = re.sub(r'\[([^\[\]]*)\]', bracket, t)
    return t


def split_entries(line):
    def protect(m):
        g = m.group(0)
        commas = len(re.findall(r'(?<!\d),|,(?!\d)', g))
        return g.replace(',', '\x00') if len(g) <= 70 and commas <= 1 else g
    s = re.sub(r'\([^()]*\)', protect, line)
    s = re.sub(r'[;•·ㆍᆞ・|▶◆■●★✔✅✓☑]', ',', s)
    if ',' not in s and (re.match(r'\s*-\s', s) or len(re.findall(r'\s-\s', s)) >= 2):
        s = re.sub(r'(?:^|\s)-\s', ',', s)
    parts = re.split(r'(?<!\d),|,(?!\d)', s)
    return [p.replace('\x00', ',') for p in parts]


def clean_entry(s):
    s = s.replace('\x01', ' ')
    s = EMOJI.sub(' ', s)
    s = re.sub(r'[*†‡©"]', ' ', s)
    s = DECOR_NUM.sub(' ', s)
    s = re.sub(r'\(\s*[\d\s.,~\-]*\)', ' ', s)            # emptied or number-only brackets
    s = re.sub(r'(?i)\(\s*nano\s*\)', ' ', s)
    s = squash(s)
    s = re.sub(r'(?i)^(?:etc\.?|and more|others?)$', '', s)
    for _ in range(3):
        s = re.sub(r"^(?:[-–—:.'`+=>\s]+|(?:and|&)\s+)", '', s, flags=re.I)
        s = re.sub(r"[\s.:;'`\-–—+=]+$", '', s)
        if s.count('(') < s.count(')') and s.endswith(')'):
            s = s[:-1]
        if s.count('(') > s.count(')') and s.startswith('('):
            s = s[1:]
    if s.count('(') == s.count(')') + 1 and not s.startswith('('):
        s += ')'
    return squash(s)


def words(s):
    return re.findall(r"[A-Za-z][A-Za-z']*", s)


def is_prose(s):
    w = [x.lower() for x in words(s)]
    stops = sum(1 for x in w if x in STOP)
    return (len(s) > 100 or len(w) >= 9 or stops >= 3 or (stops >= 2 and len(w) >= 6)
            or bool(re.search(r'[!?]', s)) or (len(w) >= 5 and stops >= 1 and s.rstrip().endswith('.')))


def is_label(s):
    return bool(re.match(r'^(#|no\.?\s*\d|\d+\s*[-.)]?\s*\d*\s*$|step\s*\d)', s, re.I)
                or re.fullmatch(r'[\d\W]+', s) or len(key(s)) < 3)


def name_like(s):
    w = words(s)
    if not (3 <= len(s) <= 80) or not w or len(s.split()) > 7:
        return False
    if any(x.lower() in STOP for x in w) or MARKETING.search(s) or is_label(s):
        return False
    if re.search(r"[^A-Za-z0-9 \-/(),.'+&]", s) or max(len(x) for x in w) < 4:
        return False
    if all(x.lower() in GENERIC for x in w) or re.search(r'-\s|\s-', s):
        return False                     # "Leaf Extract", "Extract": a fragment, not a name
    return s.count('(') == s.count(')')


def process_entry(raw_entry, first, flags, splits):
    """-> list of ('ing', spelling, ref_no, method) | ('unm', name) | ('prose', t) | ('label', t)"""
    has_marker = '\x01' in raw_entry
    s = clean_entry(raw_entry)
    if not s:
        return [('label', '')] if has_marker else []
    res = r2(s)
    if res:
        return [('ing', s, res[0], res[1])]
    # "Label: Name" / "#01 Shade - Name" / "Name: what it does" / "...Tocopherol #Shade: Talc..."
    for pat in (r'^(.{1,80}?)\s*:\s*(.+)$', r'^(.{1,50}?)\s+[-–—]\s+(.+)$', r'^(#.{1,40}?)\s+[-–—]\s*(.+)$'):
        m = re.match(pat, s)
        if not m:
            continue
        before, after = clean_entry(m.group(1)), clean_entry(m.group(2))
        if not before or not after:
            continue
        ra = r2(after)
        sp = None if ra else space_split(after)
        if ra or sp:
            tail = [('ing', after, ra[0], ra[1])] if ra else [('ing', x[1], x[2], 'space-split') for x in sp]
            if sp:
                splits.append((after, ' | '.join(x[1] for x in sp)))
            bw = before.split()
            for cut in range(len(bw) - 1, 0, -1):          # "Tocopherol #Bare" -> Tocopherol + label
                rp = r2(' '.join(bw[:cut]))
                if rp:
                    flags.add('labels_removed')
                    return [('ing', ' '.join(bw[:cut]), rp[0], rp[1]), ('label', ' '.join(bw[cut:]))] + tail
            if first or before.startswith('#') or is_label(before) or len(bw) <= 3 and not name_like(before):
                flags.add('labels_removed')
                return [('label', before)] + tail
            if first is False and not is_prose(before) and len(bw) <= 3:
                flags.add('labels_removed')
                return [('label', before)] + tail
            return [('prose', before) if is_prose(before) else ('unm', before)] + tail
        rb = r2(before)
        if rb:
            flags.add('descriptions_removed')
            return [('ing', before, rb[0], rb[1]), ('prose', after)]
        if name_like(before) and (is_prose(after) or BENEFIT.search(after)):
            flags.add('descriptions_removed')
            return [('unm', before), ('prose', after)]
    if '#' in s[1:]:                                        # "Simethicone #2 Brown Water / Aqua / Eau"
        i = s.index('#', 1)
        rb = r2(clean_entry(s[:i]))
        aw = s[i:].split()
        if rb:
            for cut in range(1, min(5, len(aw))):
                ra = r2(' '.join(aw[cut:]))
                if ra:
                    flags.add('labels_removed')
                    return [('ing', clean_entry(s[:i]), rb[0], rb[1]), ('label', ' '.join(aw[:cut])),
                            ('ing', ' '.join(aw[cut:]), ra[0], ra[1])]
    ss = slash_split(s)
    if ss:
        return [('ing', p, rid, 'slash-split') for p, rid in ss]
    if ',' in s:                                            # "PEG-8,1,2-Hexanediol"
        for m in re.finditer(',', s):
            a, b = s[:m.start()], s[m.end():]
            ra, rb = (r2(clean_entry(a)), r2(clean_entry(b))) if a.strip() and b.strip() else (None, None)
            if ra and rb:
                return [('ing', clean_entry(a), ra[0], ra[1]), ('ing', clean_entry(b), rb[0], rb[1])]
    sp = space_split(s)
    if sp:
        splits.append((s, ' | '.join(x[1] for x in sp)))
        return [('ing', x[1], x[2], 'space-split') for x in sp]
    if len(s.split()) >= 8:                                  # long run with a few unknown words
        sp = space_split(s, partial=True)
        if sp:
            splits.append((s, ' | '.join(('' if x[0] == 'ing' else '?? ') + x[1] for x in sp)))
            return [('ing', x[1], x[2], 'space-split') if x[0] == 'ing' else
                    (('prose', x[1]) if is_prose(x[1]) else ('unm', x[1])) for x in sp]
    if is_prose(s) or BENEFIT.search(s):
        return [('prose', s)]
    if is_label(s) or has_marker and len(s.split()) <= 4 and not name_like(s):
        return [('label', s)]
    return [('unm', s)]


def parse_product(raw, splits):
    """-> (items, flags). items: ordered ('ing', spelling, ref_no, method) / ('unm', name)."""
    flags = set()
    text = preclean(raw, flags)
    sections = []                       # [kind, [paragraph -> [items]]]
    kind, para = 'full', None
    saw_full_heading = False

    def new_para():
        nonlocal para
        para = []
        sections.append([kind, para])

    new_para()
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            if para:
                new_para()
            continue
        m = HEADING.match(line)
        if m and (len(line) - m.end() == 0 or line.count(',') >= 3 and re.match(r'(?i)^ingredients?\s+[A-Z]', line) or len(m.group(0).split()) >= 2 or line[m.end() - 1:m.end()] in ':：'
                  or re.search(r'[:：\-–—]\s*$', m.group(0))):
            kind = 'key' if (m.group(1) or '').lower() in KEY_WORDS else 'full'
            saw_full_heading = saw_full_heading or kind == 'full'
            new_para()
            line = line[m.end():].strip()
            if not line:
                continue
        got = None
        if ',' not in line and len(line.split()) >= 12:
            sp = space_split(clean_entry(line), partial=True)
            if sp:
                flags.add('space_separated_list_recovered')
                got = [('ing', x[1], x[2], 'space-split') if x[0] == 'ing' else ('unm', x[1]) for x in sp]
                fixed = []
                for it in got:
                    if it[0] == 'unm' and is_prose(it[1]):
                        fixed.append(('prose', it[1]))
                    else:
                        fixed.append(it)
                got = fixed
        if got is None:
            got = []
            first = True
            for e in split_entries(line):
                if not e.strip():
                    continue
                got.extend(process_entry(e, first, flags, splits))
                first = False
        # "Zanthoxylum, Piperitum Fruit Extract": one reference name cut in two by a stray comma
        n = 0
        while n < len(got) - 1:
            if got[n][0] == 'unm' and got[n + 1][0] == 'unm':
                res = r1(got[n][1] + ' ' + got[n + 1][1])
                if res:
                    got[n:n + 2] = [('ing', got[n][1] + ' ' + got[n + 1][1], res[0], res[1])]
            n += 1
        # "..., Cysteine, Fragrance This ingredient list applies to all variants ..." : in a real
        # list, keep the name that a trailing note was glued to
        if sum(1 for x in got if x[0] == 'ing') >= 5:
            for n, it in enumerate(got):
                if it[0] != 'prose':
                    continue
                w = it[1].split()
                for cut in range(min(8, len(w) - 3), 0, -1):
                    res = r2(' '.join(w[:cut]))
                    if res and is_prose(' '.join(w[cut:])):
                        got[n] = ('ing', ' '.join(w[:cut]), res[0], res[1])
                        flags.add('prose_removed')
                        break
        para.append(got)

    def stats(p):
        c = collections.Counter(x[0] for x in p)
        return c['ing'], c['unm'], c['prose'], c['label']

    # a single unknown entry on its own line directly above a list is a label (shade, set item)
    for _, par in sections:
        for n in range(len(par) - 1):
            ln = par[n]
            if len(ln) == 1 and ln[0][0] == 'unm' and sum(1 for x in par[n + 1] if x[0] in ('ing', 'unm')) >= 5:
                par[n] = [('label', ln[0][1])]
                flags.add('labels_removed')
    # units = lines when a paragraph has several lines, so a highlights line above the list can go
    units = []                                   # (kind, items)
    for k, par in sections:
        par = [ln for ln in par if ln]
        big = [ln for ln in par if stats(ln)[0] >= 8]
        if len(par) >= 2 and big:
            merged, cur = [], []
            for ln in par:
                i, u, _, _ = stats(ln)
                if ln in big or i + u > 6:
                    cur.extend(ln)
                else:
                    if cur:
                        merged.append(cur)
                    merged.append(ln)
                    cur = []
            if cur:
                merged.append(cur)
            # glue short trailing lines back onto the list they continue
            out = []
            for m in merged:
                if out and stats(m)[0] < 8 and stats(out[-1])[0] >= 8:
                    out[-1] = out[-1] + m
                else:
                    out.append(m)
            units.extend((k, m) for m in out)
        else:
            units.append((k, [x for ln in par for x in ln]))
    sections = [[k, u] for k, u in units]

    full = [p for k, p in sections if k == 'full' and p]
    keyp = [p for k, p in sections if k == 'key' and p]
    if any(stats(p)[0] for p in full):
        if keyp:
            flags.add('key_ingredients_section_dropped')
        use = full
    elif any(stats(p)[0] for p in keyp):
        if max(stats(p)[0] for p in keyp) < 15:      # a long list under a "key" heading is the full list
            flags.add('key_ingredients_only')
        use = keyp
    else:
        use = full + keyp

    def listlike(p):
        i, u, pr, _ = stats(p)
        return i >= 5 and (i + u) >= 5 and pr <= 0.3 * (i + u + pr) and i >= 0.4 * (i + u)
    if any(listlike(p) for p in use):
        kept = []
        for p in use:
            i, u, pr, _ = stats(p)
            mine = {x[2] for x in p if x[0] == 'ing'}
            # highlights: a short run whose known names all reappear in a much longer list
            echo = any(q is not p and listlike(q) and stats(q)[0] >= 2 * max(i + u, 3)
                       and mine <= {x[2] for x in q if x[0] == 'ing'} for q in use)
            if i + u <= 8 and echo:
                flags.add('highlight_or_prose_paragraph_dropped')
            elif listlike(p) or ((i + u) >= 5 and pr <= 0.3 * (i + u + pr)):
                kept.append(p)
            else:
                if i or u:
                    flags.add('highlight_or_prose_paragraph_dropped')
                elif pr:
                    flags.add('prose_removed')
        use = kept
        flags.add('has_full_list')
    else:
        # no real list anywhere: sentences that happen to name ingredients. Keep the names that
        # match, drop the leftover sentence fragments.
        tot = [sum(x) for x in zip(*[stats(p) for p in use])] if use else [0, 0, 0, 0]
        if tot[2] >= 2 and tot[2] >= tot[0]:
            use = [[x for x in p if x[0] != 'unm'] for p in use]
            flags.add('prose_only_named_ingredients_kept')
    items, seen_ing, seen_unm, repeats, order = [], set(), set(), 0, []
    for p in use:
        for it in p:
            if it[0] == 'ing':
                order.append(it[2])
                if it[2] in seen_ing:
                    repeats += 1
                    items.append(('dup', it[1], it[2], it[3]))
                else:
                    seen_ing.add(it[2])
                    items.append(it)
            elif it[0] == 'unm':
                k = key(it[1])
                if k not in seen_unm:
                    seen_unm.add(k)
                    items.append(it)
            elif it[0] == 'prose':
                flags.add('prose_removed')
            elif it[0] == 'label':
                pass
    if order and (repeats >= 3 or (order[0] in order[5:] and repeats >= 2)):
        flags.add('multi_list')
    return items, flags


# --------------------------------------------------------------------------- fuzzy suggestions

def within(a, b, limit):
    """Levenshtein distance if <= limit else None (banded)."""
    if abs(len(a) - len(b)) > limit:
        return None
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        lo, hi = max(1, i - limit), min(len(b), i + limit)
        if lo > 1:
            cur[lo - 1] = limit + 1
        for j in range(lo, hi + 1):
            cur[j] = min(prev[j] + 1 if j <= i + limit - 1 or True else limit + 1,
                         cur[j - 1] + 1, prev[j - 1] + (ca != b[j - 1]))
        for j in range(hi + 1, len(b) + 1):
            cur[j] = limit + 1
        if min(cur[lo - 1:hi + 1]) > limit:
            return None
        prev = cur
    return prev[-1] if prev[-1] <= limit else None


class Fuzzy:
    def __init__(self, keys):
        self.keys = sorted(keys)
        self.index = collections.defaultdict(list)
        for n, k in enumerate(self.keys):
            for g in {k[i:i + 3] for i in range(len(k) - 2)}:
                self.index[g].append(n)

    def suggest(self, k):
        if len(k) < 6:
            return None
        limit = 1 if len(k) < 12 else 2
        votes = collections.Counter()
        for g in {k[i:i + 3] for i in range(len(k) - 2)}:
            for n in self.index.get(g, ()):
                votes[n] += 1
        best = None
        near = [(v, n) for n, v in votes.items() if abs(len(self.keys[n]) - len(k)) <= limit]
        for _, n in sorted(near, key=lambda x: (-x[0], x[1]))[:80]:
            c = self.keys[n]
            d = within(k, c, limit)
            if d == 2 and c[0] != k[0]:
                continue                 # two edits and a different first letter: too loose
            if d is not None and d > 0 and (best is None or (d, c) < best):
                best = (d, c)
        return best


# --------------------------------------------------------------------------- main

def pick_display(spellings, fallback):
    """Most frequent supplier spelling written in mixed case; else title-cased fallback."""
    pool = {s: c for s, c in spellings.items() if not re.search(r'[#:\]\[]', s)} or dict(spellings)
    plain = {s: c for s, c in pool.items() if r0(s)}          # spelling without bracketed additions
    pool = plain or pool
    mixed = [(c, s) for s, c in pool.items() if s != s.upper() and s != s.lower() and s[:1].isupper()]
    if mixed:
        return sorted(mixed, key=lambda x: (-x[0], x[1]))[0][1]
    small = {'Peg': 'PEG', 'Ppg': 'PPG', 'Edta': 'EDTA', 'Ci': 'CI', 'Pca': 'PCA', 'Vp': 'VP', 'Pvp': 'PVP',
             'Hcl': 'HCl', 'Dna': 'DNA', 'Np': 'NP', 'Ap': 'AP', 'Eop': 'EOP', 'Ns': 'NS', 'Se': 'SE', 'Va': 'VA',
             'Mea': 'MEA', 'Dea': 'DEA', 'Tea': 'TEA', 'Bht': 'BHT', 'Bha': 'BHA', 'Pg': 'PG', 'Sh': 'sh', 'Hdi': 'HDI'}
    out = re.sub(r"[A-Za-z]+", lambda m: small.get(m.group(0).capitalize(), m.group(0).capitalize()), fallback)
    return out


def main():
    REF.load()
    products = [json.loads(l) for l in open(PRODUCTS, encoding='utf-8')]
    splits_log = []
    parsed = []
    for p in products:
        if not p.get('raw') or not p['raw'].strip():
            parsed.append(([], {'no_text'}))
            continue
        if set(p.get('tags') or []) & NON_COSMETIC_TAGS:
            parsed.append(([], {'contact_lens_not_a_cosmetic_list'}))
            continue
        sp = []
        items, flags = parse_product(p['raw'], sp)
        splits_log.extend((p['handle'], a, b) for a, b in sp)
        parsed.append((items, flags))

    # ---- pass 2: classify names that are not in the reference
    unm_products = collections.defaultdict(set)      # key -> product indexes
    unm_spell = collections.defaultdict(collections.Counter)
    for n, (items, _) in enumerate(parsed):
        for it in items:
            if it[0] == 'unm':
                k = key(it[1])
                unm_products[k].add(n)
                unm_spell[k][it[1]] += 1
    fuzzy = Fuzzy(REF.key_to_id.keys()) if REF.loaded else None
    suggestion = {}
    for k in unm_products:
        sug = None
        if fuzzy:
            best = unm_spell[k].most_common(1)[0][0]
            sug = fuzzy.suggest(k)
            if not sug and '(' in best:
                kb = key(strip_parens(best))
                sug = fuzzy.suggest(kb) if kb and kb not in REF.key_to_id else None
        if sug:
            e = REF.entries[REF.canon(REF.key_to_id[sug[1]])]
            suggestion[k] = (REF.entries[REF.key_to_id[sug[1]]]['inci'], sug[0], e['inci'])
    candidates = {}
    for k, prods in unm_products.items():
        best = sorted(unm_spell[k].items(), key=lambda x: (-x[1], x[0]))[0][0]
        brands = {re.sub(r'[^a-z0-9]', '', (products[n].get('brand') or '').lower()) for n in prods}
        if (len(prods) >= CANDIDATE_MIN_PRODUCTS and len(brands) >= CANDIDATE_MIN_BRANDS and k not in suggestion
                and all(name_like(s) for s in unm_spell[k])):
            candidates[k] = best

    # ---- assemble master and per-product output
    master = {}          # handle -> dict

    def master_row(handle, **kw):
        if handle not in master:
            master[handle] = dict(handle=handle, spellings=collections.Counter(), products=set(),
                                  methods=collections.Counter(), **kw)
        return master[handle]

    cand_handle = {}
    verified_handles = {slug(e['inci']) for e in REF.entries.values()}
    for k in sorted(candidates):
        disp = pick_display(unm_spell[k], candidates[k])
        h = slug(disp)
        if h in verified_handles or h in cand_handle.values():
            h = h + '-unverified'
        cand_handle[k] = h

    out_products = []
    status_count = collections.Counter()
    cross = collections.Counter()
    flag_count = collections.Counter()
    method_count = collections.Counter()
    prose_products = 0
    for n, (p, (items, flags)) in enumerate(zip(products, parsed)):
        handles, unmatched, has_cand = [], [], False
        for it in items:
            if it[0] in ('ing', 'dup'):
                e = REF.entries[it[2]]
                h = slug(e['inci'])
                row = master_row(h, inci=e['inci'], cas=e['cas'], functions=e['functions'],
                                 restriction=e['restriction'], classification='verified',
                                 source='CosIng ref no %s' % e['no'])
                row['spellings'][it[1]] += 1
                row['products'].add(n)
                row['methods'][it[3]] += 1
                method_count[it[3]] += 1
                if it[3] == 'cosing-synonym':
                    USED_SYN[('reference synonym', it[1].lower(), e['inci'], REF.syn[key(it[1])][1]
                              if key(it[1]) in REF.syn else 'via parenthesis/slash part')] += 1
                if it[0] == 'ing':
                    handles.append(h)
            elif it[0] == 'unm':
                k = key(it[1])
                if k in candidates:
                    h = cand_handle[k]
                    row = master_row(h, inci='', cas='', functions='', restriction='',
                                     classification='candidate', source='supplier text only (not found in CosIng)')
                    row['spellings'][it[1]] += 1
                    row['products'].add(n)
                    if h not in handles:
                        handles.append(h)
                    has_cand = True
                else:
                    unmatched.append(it[1])
        flags = set(flags)
        full_list = 'has_full_list' in flags
        flags.discard('has_full_list')
        if has_cand:
            flags.add('has_candidate_ingredients')
        if unmatched:
            flags.add('has_unmatched_names')
        if 'no_text' in flags:
            status = 'missing'
        elif not handles:
            status = 'missing'
            flags.add('no_ingredient_list_found')
        else:
            if len(handles) < SHORT_LIST or (not full_list and len(handles) < 10):
                flags.add('short_or_highlights_only')
            elif not full_list:
                flags.add('low_match_rate')
            if (not unmatched and full_list and len(handles) >= SHORT_LIST
                    and 'key_ingredients_only' not in flags):
                status = 'complete'
            else:
                status = 'partial'
        status_count[status] += 1
        cross[(p['status'], status)] += 1
        for f in flags:
            flag_count[f] += 1
        out_products.append(dict(
            id=p['id'], handle=p['handle'], status=status, ingredient_handles=handles,
            unmatched=unmatched, flags=sorted(flags),
            source_hash=hashlib.sha256((p.get('raw') or '').encode('utf-8')).hexdigest()[:16]))

    with open(os.path.join(HERE, 'product_ingredients.jsonl'), 'w', encoding='utf-8') as f:
        for o in out_products:
            f.write(json.dumps(o, ensure_ascii=False) + '\n')

    rows = []
    for h, r in master.items():
        fallback = r['inci'] or sorted(r['spellings'].items(), key=lambda x: (-x[1], x[0]))[0][0]
        folded = collections.defaultdict(collections.Counter)
        for s, c in r['spellings'].items():
            folded[squash(s).lower()][s] += c
        sp = sorted(((sum(v.values()), sorted(v.items(), key=lambda x: (-x[1], x[0]))[0][0]) for v in folded.values()),
                    key=lambda x: (-x[0], x[1]))
        r['display'] = pick_display(r['spellings'], fallback)
        r['spell_list'] = sp
        rows.append(r)
    rows.sort(key=lambda r: (-len(r['products']), r['handle']))
    with open(os.path.join(HERE, 'ingredients_master.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['handle', 'display_name', 'inci_name', 'cas_number', 'functions', 'classification',
                    'product_count', 'supplier_spellings', 'source', 'cosing_restriction'])
        for r in rows:
            w.writerow([r['handle'], r['display'], r['inci'], r['cas'], r['functions'], r['classification'],
                        len(r['products']), ' | '.join('%s (%d)' % (s, c) for c, s in r['spell_list']),
                        r['source'], r['restriction']])

    unm_rows = []
    for k, prods in unm_products.items():
        if k in candidates:
            continue
        best = sorted(unm_spell[k].items(), key=lambda x: (-x[1], x[0]))[0][0]
        sug = suggestion.get(k)
        unm_rows.append((len(prods), best, 'name-like' if name_like(best) else 'other',
                         sug[0] if sug else '', sug[1] if sug else '', products[min(prods)]['handle']))
    unm_rows.sort(key=lambda x: (-x[0], x[1]))
    with open(os.path.join(HERE, 'review_unmatched.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['name', 'product_count', 'kind', 'fuzzy_suggestion_NOT_applied', 'edit_distance', 'example_product'])
        for c, name, kind, s, d, ex in unm_rows:
            w.writerow([name, c, kind, s, d, ex])

    with open(os.path.join(HERE, 'review_space_splits.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['times', 'supplier_text', 'split_into', 'example_product'])
        agg = collections.OrderedDict()
        for h, a, b in splits_log:
            agg.setdefault((a, b), [0, h])[0] += 1
        for (a, b), (c, h) in sorted(agg.items(), key=lambda x: (-x[1][0], x[0])):
            w.writerow([c, a, b, h])

    with open(os.path.join(HERE, 'reference_synonyms_used.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['kind', 'supplier_name', 'mapped_to_inci', 'evidence', 'uses'])
        for (kind, a, b, src), c in sorted(USED_SYN.items(), key=lambda x: (-x[1], x[0])):
            w.writerow([kind, a, b, src, c])
        for no, t in sorted(REF.redirect.items()):
            h = slug(REF.entries[t]['inci'])
            if h in master and master[h]['methods'].get('cosing-cross-reference'):
                w.writerow(['CosIng cross-reference', REF.entries[no]['inci'].lower(), REF.entries[t]['inci'],
                            'CosIng description of %s: %s' % (REF.entries[no]['inci'], REF.entries[no]['desc'][:120]), ''])

    # ---- statistics
    cls = collections.Counter(r['classification'] for r in rows)
    water = master.get('aqua')
    stats = dict(
        products=len(products), status=dict(status_count),
        cross={'%s -> %s' % k: v for k, v in sorted(cross.items())},
        flags=dict(sorted(flag_count.items())),
        verified=cls['verified'], candidate=cls['candidate'],
        unmatched=len(unm_rows), unmatched_once=sum(1 for r in unm_rows if r[0] == 1),
        unmatched_with_suggestion=sum(1 for r in unm_rows if r[3]),
        unmatched_namelike=sum(1 for r in unm_rows if r[2] == 'name-like'),
        methods=dict(method_count), space_split_distinct=len({(a, b) for _, a, b in splits_log}),
        ref_entries=len(REF.entries), ref_collisions=REF.collisions, ref_redirects=len(REF.redirect),
        ref_latest_update=REF.latest_update,
        ref_sha256=hashlib.sha256(open(REF_CSV, 'rb').read()).hexdigest() if REF.loaded else '',
        water_products=len(water['products']) if water else 0,
        water_spellings=[(s, c) for c, s in water['spell_list']] if water else [],
        complete_all_verified=sum(1 for o in out_products if o['status'] == 'complete'
                                  and 'has_candidate_ingredients' not in o['flags']),
        links=sum(len(o['ingredient_handles']) for o in out_products),
        unmatched_mentions=sum(len(o['unmatched']) for o in out_products),
        products_with_unmatched=sum(1 for o in out_products if o['unmatched']),
        top30=[(r['display'], r['inci'], r['classification'], len(r['products'])) for r in rows[:30]],
        top_unmatched=[(r[1], r[0], r[3]) for r in unm_rows[:25]],
        top_candidates=[(r['display'], len(r['products'])) for r in rows if r['classification'] == 'candidate'][:25],
        restricted_in_use=sum(1 for r in rows if r['restriction']),
    )
    sug_keys = set(suggestion)
    colour_pat = re.compile(r'(?i)^(red|yellow|blue|orange|green|violet|black|white)\s*(no\.?)?\s*\d+')
    colour_prods, colour_names = set(), set()
    for k, prods in unm_products.items():
        best = sorted(unm_spell[k].items(), key=lambda x: (-x[1], x[0]))[0][0]
        if colour_pat.match(best):
            colour_names.add(k)
            colour_prods |= prods
    fixable = 0
    for o in out_products:
        if o['status'] == 'partial' and o['unmatched'] and all(key(u) in sug_keys for u in o['unmatched']) \
                and not ({'short_or_highlights_only', 'key_ingredients_only', 'low_match_rate'} & set(o['flags'])):
            fixable += 1
    stats.update(
        fixable_by_suggestions=fixable,
        colour_names=len(colour_names), colour_products=len(colour_prods),
        partial_with_unmatched=sum(1 for o in out_products if o['status'] == 'partial' and o['unmatched']),
        partial_short=sum(1 for o in out_products if o['status'] == 'partial'
                          and 'short_or_highlights_only' in o['flags']),
        partial_key_only=sum(1 for o in out_products if o['status'] == 'partial'
                             and 'key_ingredients_only' in o['flags']),
        missing_no_text=sum(1 for o in out_products if 'no_text' in o['flags']),
        missing_lens=sum(1 for o in out_products if 'contact_lens_not_a_cosmetic_list' in o['flags']),
        missing_no_list=sum(1 for o in out_products if 'no_ingredient_list_found' in o['flags']
                            and 'contact_lens_not_a_cosmetic_list' not in o['flags']),
        unparseable_now_linked_space=sum(1 for p, o in zip(products, out_products) if p['status'] == 'unparseable'
                                         and o['status'] != 'missing' and 'space_separated_list_recovered' in o['flags']),
        unparseable_now_linked_short=sum(1 for p, o in zip(products, out_products) if p['status'] == 'unparseable'
                                         and o['status'] != 'missing' and 'short_or_highlights_only' in o['flags']),
        audit_water=AUDIT_WATER,
        titanium_dioxide_products=len(master['titanium-dioxide']['products']) if 'titanium-dioxide' in master else 0,
        ci_77891_products=len(master['ci-77891']['products']) if 'ci-77891' in master else 0,
        both_tio2=len(master['titanium-dioxide']['products'] & master['ci-77891']['products'])
        if 'titanium-dioxide' in master and 'ci-77891' in master else 0,
        annex_ii_mentions=sum(1 for r in rows if re.search(r'(^|[;\s])II/', r['restriction'])),
        verified_once=sum(1 for r in rows if r['classification'] == 'verified' and len(r['products']) == 1),
        manual_aliases=sorted(a for _, a in REF.manual.values()),
        top30_functions={r['handle']: r['functions'] for r in rows[:30]},
        top30_handles=[r['handle'] for r in rows[:30]],
        audit_distinct=AUDIT_DISTINCT_NAMES,
        distinct_now=cls['verified'] + cls['candidate'] + len(unm_rows),
        candidate_min_products=CANDIDATE_MIN_PRODUCTS, candidate_min_brands=CANDIDATE_MIN_BRANDS,
        lists_recovered=flag_count['space_separated_list_recovered'],
    )
    if os.path.exists(SPOTCHECK):
        by_handle = {o['handle']: (p.get('brand') or '', p['status'], o['status'])
                     for p, o in zip(products, out_products)}
        with open(SPOTCHECK, encoding='utf-8', newline='') as f:
            stats['spotcheck'] = [[r['handle'], r['result'], r['note']] + list(by_handle.get(r['handle'], ('', '', '')))
                                  for r in csv.DictReader(f, delimiter='\t')]
    with open(os.path.join(HERE, 'stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=1, ensure_ascii=False, sort_keys=True)
    write_report(stats)
    print(json.dumps({k: stats[k] for k in ('status', 'verified', 'candidate', 'unmatched', 'water_products',
                                            'cross', 'flags', 'methods')}, indent=1))


def write_report(s):
    import report_text
    with open(os.path.join(HERE, 'NORMALIZATION_REPORT.md'), 'w', encoding='utf-8') as f:
        f.write(report_text.render(s))


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    main()
