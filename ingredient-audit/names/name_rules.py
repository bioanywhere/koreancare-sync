#!/usr/bin/env python3
"""Rules for step 8A (display names). Imported by build_plan.py. No network.

style(inci)  writes an INCI name (CosIng prints them in capitals) the way the other records are written:
             each word capitalised, known abbreviations in capitals, "HCl", and "sh-"/"rh-" peptides in lower case.
KEEP         records whose name differs from the INCI name on purpose (accepted label spellings); never changed.
OVERRIDES    hand-checked corrections for names with brackets (handle -> new name, reason).
DOUBTFUL     looked at and left alone; listed in the report.
"""
import re

ACRONYMS = set('PEG PPG CI PCA VP MEA EDTA DNA RNA IPDI MA HDI VA PG SE NP AP EOP NS AS PVM NG DEA MIPA SD DMPA '
               'TEA AMP PVP SMDI MDI BHT BHA HEMA PABA PEI PTFE DMDM TIPA AMPD HC'.split())
# words that look like an abbreviation above but are ordinary words in some names
NOT_ACRONYM_CONTEXT = re.compile(r'\b(BLACK|GREEN|WHITE|OOLONG|FERMENTED)?\s*TEA (FERMENT|EXTRACT|LEAF|SEED|TREE|POWDER|WATER)|\(TEA TREE\)|/TEA |TEA TREE', re.I)


def style(inci):
    s = ' '.join(inci.split())
    protect_tea = bool(NOT_ACRONYM_CONTEXT.search(s))
    def word(m):
        w = m.group(0); u = w.upper()
        if u == 'TEA' and protect_tea: return 'Tea'
        if u == 'MA' and s[m.end():m.end() + 5].upper() == '-YUEN': return 'Ma'   # Coix lacryma-jobi ma-yuen (a plant variety)
        if u in ACRONYMS: return u
        if u == 'HCL': return 'HCl'
        return w.capitalize()
    out = re.sub(r'[A-Za-z]+', word, s)
    out = re.sub(r'\b(Sh|Rh)-(?=[A-Z][a-z]*peptide)', lambda m: m.group(1).lower() + '-', out)
    return out


# Accepted label spellings that differ from CosIng only by a space or hyphen: left as they are.
KEEP = {
    'vinyldimethicone': 'US label spelling "Vinyl Dimethicone" (134 of 137 supplier labels)',
    'sodium-methyltaurate': 'label spelling "Sodium Methyl Taurate" is the US INCI form',
    'sodium-carboxymethyl-betaglucan': 'label spelling "Beta-Glucan" is the US INCI form',
    'vitex-agnus-castus-extract': 'the hyphen in "Agnus-Castus" is the botanical spelling',
    'arctostaphylos-uva-ursi-leaf-extract': 'the hyphen in "Uva-Ursi" is the botanical spelling',
    'isoamyl-p-methoxycinnamate': 'lower-case "p-" is the usual chemical notation',
    'benzotriazolyl-dodecyl-p-cresol': 'lower-case "p-" is the usual chemical notation',
    'cetyl-diglyceryl-tris-trimethylsiloxy-silylethyl-dimethicone': 'usual INCI capitalisation',
    'lauryl-peg-10-tris-trimethylsiloxy-silylethyl-dimethicone': 'usual INCI capitalisation',
}

# handle -> (new name, reason). Hand-checked against the record's INCI name and the supplier spellings.
OVERRIDES = {
    'taraxacum-platycarpum-extract': ('Taraxacum Platycarpum Extract', 'function note in brackets removed'),
    'tamarindus-indica-seed-polysaccharide': ('Tamarindus Indica Seed Polysaccharide', 'marketing note in brackets removed'),
    'isomaltulose': ('Isomaltulose', 'trade name in brackets removed (Palatinose is a brand of isomaltulose)'),
    'helianthus-annuus-extract': ('Helianthus Annuus Extract', 'wrong common name in brackets removed (Helianthus annuus is sunflower, the label said "Bitter Grass" / "Kirayata")'),
    'helianthus-annuus-seed': ('Helianthus Annuus (Sunflower) Seed', 'bracket spacing and wording fixed'),
    'chamomilla-recutita-oil': ('Chamomilla Recutita Oil', 'wrong common name in brackets removed (Chamomilla recutita is chamomile, the label said "Bergamot")'),
    'salvia-officinalis-leaf-oil': ('Salvia Officinalis Leaf Oil', 'wrong common name in brackets removed (Salvia officinalis is sage, the label said "Citrus")'),
    'prunus-amygdalus-dulcis-bark-extract': ('Prunus Amygdalus Dulcis Bark Extract', 'wrong common name in brackets removed (Prunus amygdalus dulcis is sweet almond, the label said "White Willow")'),
    'citrus-medica-peel-oil': ('Citrus Medica Peel Oil', 'wrong common name in brackets removed (Citrus medica is citron, the label said "Orange")'),
    'nasturtium-officinale-leaf-extract': ('Nasturtium Officinale Leaf Extract', 'misleading common name in brackets removed (Nasturtium officinale is watercress)'),
    'carica-papaya-fruit-water': ('Carica Papaya (Papaya) Fruit Water', 'missing space before the bracket'),
    'citrus-aurantium-amara-flower-extract': ('Citrus Aurantium Amara (Bitter Orange) Flower Extract', 'split word rejoined'),
    'petroselinum-crispum-extract': ('Petroselinum Crispum (Parsley) Extract', 'split word rejoined'),
    'ci-77266': ('Carbon Black (CI 77266)', 'missing space before the bracket'),
    'ci-15880': ('Red 34 (CI 15880:1)', 'missing space before the bracket'),
    'pigment-blue-15': ('Pigment Blue 15 (CI 74160)', 'missing space before the bracket'),
    'ci-47005': ('Yellow 10 Lake (CI 47005)', 'colour code written "Ci"'),
}

DOUBTFUL = {
    'ci-16255': 'Name is only "Red (CI 16255)"; the usual label names are "Red 7" / "Ponceau 4R", but the supplier wrote just "Red". Left as it is.',
    'prunus-amygdalus-dulcis-bark-extract': 'Renamed to match its INCI name, but the supplier label said "Prunus Amygdalus Dulcis (White Willow) Bark Extract". The one product may really contain willow bark extract (Salix Alba), which has its own record. Not merged, because the label is ambiguous.',
    'chamomilla-recutita-oil': 'Renamed to match its INCI name; the supplier label said "(Bergamot)". The one product may really contain bergamot oil. Not merged.',
    'salvia-officinalis-leaf-oil': 'Renamed to match its INCI name; the supplier label said "(Citrus)". One product.',
    'helianthus-annuus-extract': 'Renamed to match its INCI name; the supplier labels said "(Bitter Grass)" and "(Kirayata)", which is a different plant (Swertia chirata). Two products may really contain that plant.',
    'citrus-medica-peel-oil': 'Renamed to match its INCI name; the supplier label said "(Orange)". One product.',
}
