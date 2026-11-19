# Fixing malformed ingredient names (step 8A): done

Date: 2026-11-19. Only the `name` field of `ingredient` records was written. Handles did not change, so every
page address (/pages/ingredients/<handle>) is the same as before. No product was touched.

## In short

| | Count |
|---|---:|
| Ingredient records checked | 3,081 |
| Names changed | 85 |
| Records merged | 0 |
| Records set to draft | 0 |
| Names looked at and deliberately left alone | 9 |
| Changed names worth a second look | 5 |

Every record has an INCI name from the EU CosIng inventory. Each display name was compared with it. A name was
changed only when it was the same ingredient written badly; the corrected name is the INCI name written the way
the other records are written (each word capitalised, abbreviations such as PEG, CI, PCA, BHT in capitals, "HCl",
and "sh-" / "rh-" peptides in lower case).

## What was changed

| Kind of fix | Names |
|---|---:|
| Capitalisation only ("Peg-8" to "PEG-8", "Oleyl alcohol" to "Oleyl Alcohol", "SH-Polypeptide-1" to "sh-Polypeptide-1") | 50 |
| Split words, missing or extra spaces, hyphens and slashes ("Octad ecane", "Oleth 10", "Polyglyceryl- 6 Caprate") | 20 |
| Bracket spacing or the colour code written "Ci" | 6 |
| Wrong or misleading common name in brackets removed | 6 |
| Function, marketing or trade-name note in brackets removed | 3 |

Common names in brackets that are correct ("Vitis Vinifera (Grape) Seed Extract") were kept; about 300 records
have one. Plain-language names such as "Water" (INCI: AQUA), "Fragrance" (PARFUM) and "Beeswax" (CERA ALBA)
were kept too.

Full before/after list (also in `names_applied.tsv`, with the reason for each):

| Before | After |
|---|---|
| Acetylheptapeptide-9 | Acetyl Heptapeptide-9 |
| Acrylates/Steareth-20Itaconate Copolymer | Acrylates/Steareth-20 Itaconate Copolymer |
| Alcohol Denat | Alcohol Denat. |
| Bht | BHT |
| Bis-Hydroxyethoxypropyl Dimethicone/Ipdi Copolymer Ethylcarbamate | Bis-Hydroxyethoxypropyl Dimethicone/IPDI Copolymer Ethylcarbamate |
| Bis-PEG-15 Dimethicone/Ipdi Copolymer | Bis-PEG-15 Dimethicone/IPDI Copolymer |
| Brassica oleracea italica extract | Brassica Oleracea Italica Extract |
| Carica Papaya(Papaya) Fruit Water | Carica Papaya (Papaya) Fruit Water |
| Cedrus Atlantica Oil/ Extract | Cedrus Atlantica Oil/Extract |
| Cetyl PG Hydroxyethyl Palmitamide | Cetyl-PG Hydroxyethyl Palmitamide |
| Chamomilla Recutita (Bergamot) Oil | Chamomilla Recutita Oil |
| Red 34(CI 15880:1) | Red 34 (CI 15880:1) |
| Ci 15985 | CI 15985 |
| Ci 19140 | CI 19140 |
| Yellow 10 Lake (Ci 47005) | Yellow 10 Lake (CI 47005) |
| Carbon Black(CI 77266) | Carbon Black (CI 77266) |
| Citrus Auran- tium Amara (Bitter Orange) Flower Extract | Citrus Aurantium Amara (Bitter Orange) Flower Extract |
| Citrus Medica (Orange) Peel Oil | Citrus Medica Peel Oil |
| Cocamide Methyl Mea | Cocamide Methyl MEA |
| Coix Lacryma-Jobi Ma-yuen Seed Extract | Coix Lacryma-Jobi Ma-Yuen Seed Extract |
| Crithmum maritimum callus culture filtrate | Crithmum Maritimum Callus Culture Filtrate |
| Galacto-oligosaccharides | Galactooligosaccharides |
| Glucuronic acid | Glucuronic Acid |
| Helianthus Annuus (Bitter Grass) Extract | Helianthus Annuus Extract |
| Helianthus Annuus(sunflowers) Seed | Helianthus Annuus (Sunflower) Seed |
| Houttuynia Cordata Flower Leaf Stem Water | Houttuynia Cordata Flower/Leaf/Stem Water |
| Illicium Verum Fruit/seed Oil | Illicium Verum Fruit/Seed Oil |
| Isomaltulose(Palatinose) | Isomaltulose |
| Lactic Acid/Glycolic Acid Cop olymer | Lactic Acid/Glycolic Acid Copolymer |
| Lactococ cus/Bean Seed Extract Ferment Filtrate | Lactococcus/Bean Seed Extract Ferment Filtrate |
| Lavandula Oil/ Extract | Lavandula Oil/Extract |
| Lysimachia Foenum-graecum Extract | Lysimachia Foenum-Graecum Extract |
| Lysine HCL | Lysine HCl |
| Nasturtium Officinale (Nasturtium) Leaf Extract | Nasturtium Officinale Leaf Extract |
| Octad ecane | Octadecane |
| Oleth 10 | Oleth-10 |
| Oleyl alcohol | Oleyl Alcohol |
| Pca | PCA |
| Peg-10 Phytosterol | PEG-10 Phytosterol |
| Peg-10 Rapeseed Sterol | PEG-10 Rapeseed Sterol |
| Peg-14m | PEG-14M |
| Peg-150 | PEG-150 |
| Peg-150 Distearate | PEG-150 Distearate |
| PEG-20 methylglucose sesquistearate | PEG-20 Methyl Glucose Sesquistearate |
| Peg-32 | PEG-32 |
| Peg-60 Almond Glycerides | PEG-60 Almond Glycerides |
| Peg-75 | PEG-75 |
| Peg-8 | PEG-8 |
| Pentaerythrityl Tetra-di-t-butyl Hydroxyhydrocinnamate | Pentaerythrityl Tetra-Di-T-Butyl Hydroxyhydrocinnamate |
| Petroselinum Cris- pum (Parsley) Extract | Petroselinum Crispum (Parsley) Extract |
| Phytosphingosine HCL | Phytosphingosine HCl |
| Pigment Blue 15(CI 74160) | Pigment Blue 15 (CI 74160) |
| Pisces extract | Pisces Extract |
| Polyglyceryl- 6 Caprate | Polyglyceryl-6 Caprate |
| Polygonatum Officinale Rhizome/root Extract | Polygonatum Officinale Rhizome/Root Extract |
| Prunus Amygdalus Dulcis (White Willow) Bark Extract | Prunus Amygdalus Dulcis Bark Extract |
| Prunus Domestica Seed oil | Prunus Domestica Seed Oil |
| Ptfe | PTFE |
| Pvp | PVP |
| RH-oligopeptide-1 | rh-Oligopeptide-1 |
| Rh-Polypeptide-1 | rh-Polypeptide-1 |
| Saccharomyces/Coix Lacryma-Jobi Ma-yuen Seed Ferment Filtrate | Saccharomyces/Coix Lacryma-Jobi Ma-Yuen Seed Ferment Filtrate |
| Salvia Officinalis (Citrus) Leaf Oil | Salvia Officinalis Leaf Oil |
| Schisandra chinensis extract | Schisandra Chinensis Extract |
| SD Alcohol 40-b | SD Alcohol 40-B |
| S-H Decapeptide-7 | sh-Decapeptide-7 |
| S-H Octapeptide-4 | sh-Octapeptide-4 |
| Sh-Oligopeptide-1 | sh-Oligopeptide-1 |
| Sh-Oligopeptide-2 | sh-Oligopeptide-2 |
| S-H-pentapeptide 19 | sh-Pentapeptide-19 |
| SH-Polypeptide-1 | sh-Polypeptide-1 |
| SH-Polypeptide-11 | sh-Polypeptide-11 |
| SH-Polypeptide-121 | sh-Polypeptide-121 |
| SH-polypeptide-16 | sh-Polypeptide-16 |
| SH-polypeptide-3 | sh-Polypeptide-3 |
| SH-polypeptide-62 | sh-Polypeptide-62 |
| SH-Polypeptide-9 | sh-Polypeptide-9 |
| Sodium lauryl sulfate | Sodium Lauryl Sulfate |
| Sodium Ma/Diisobutylene Copolymer | Sodium MA/Diisobutylene Copolymer |
| Tamarindus Indica Seed Polysaccharide(Tamarind seed-derived moisturizer) | Tamarindus Indica Seed Polysaccharide |
| Taraxacum Platycarpum Extract(Skin-Conditioning Agent) | Taraxacum Platycarpum Extract |
| Thymus vulgaris extract | Thymus Vulgaris Extract |
| Toluene-2,5-diamine Sulfate | Toluene-2,5-Diamine Sulfate |
| Tri-C 14.15 Alkyl citrate | Tri-C14-15 Alkyl Citrate |
| Trioctyldodecyl citrate | Trioctyldodecyl Citrate |

## Merges: none

No two active records share an INCI name, before or after the fixes, so no corrected name turned out to be a
second copy of another record. Nothing was merged, no product's ingredient list was rewritten and no record was
set to draft. `build_plan.py` prints a warning if two active records ever share an INCI name (for example after
new supplier imports); a merge would then be done by hand following the rule in the brief (keep the record with
more products, swap the handle in the products' lists, set the other record to draft).

## Changed, but worth a second look

These names carried a common name in brackets that contradicts the Latin name. The record's INCI name, CAS number
and functions all belong to the Latin name, so the display name now matches them and the bracket is gone. But
the supplier may have meant the plant in the bracket, in which case the product is linked to the wrong
ingredient. Each affects one or two products; check the product's packaging if it matters.

- `prunus-amygdalus-dulcis-bark-extract`: Renamed to match its INCI name, but the supplier label said "Prunus Amygdalus Dulcis (White Willow) Bark Extract". The one product may really contain willow bark extract (Salix Alba), which has its own record. Not merged, because the label is ambiguous.
- `chamomilla-recutita-oil`: Renamed to match its INCI name; the supplier label said "(Bergamot)". The one product may really contain bergamot oil. Not merged.
- `salvia-officinalis-leaf-oil`: Renamed to match its INCI name; the supplier label said "(Citrus)". One product.
- `helianthus-annuus-extract`: Renamed to match its INCI name; the supplier labels said "(Bitter Grass)" and "(Kirayata)", which is a different plant (Swertia chirata). Two products may really contain that plant.
- `citrus-medica-peel-oil`: Renamed to match its INCI name; the supplier label said "(Orange)". One product.

## Looked at and left alone

- `ci-16255`: Name is only "Red (CI 16255)"; the usual label names are "Red 7" / "Ponceau 4R", but the supplier wrote just "Red". Left as it is.
- `vinyldimethicone`: differs from the CosIng spelling on purpose; US label spelling "Vinyl Dimethicone" (134 of 137 supplier labels).
- `sodium-methyltaurate`: differs from the CosIng spelling on purpose; label spelling "Sodium Methyl Taurate" is the US INCI form.
- `sodium-carboxymethyl-betaglucan`: differs from the CosIng spelling on purpose; label spelling "Beta-Glucan" is the US INCI form.
- `vitex-agnus-castus-extract`: differs from the CosIng spelling on purpose; the hyphen in "Agnus-Castus" is the botanical spelling.
- `arctostaphylos-uva-ursi-leaf-extract`: differs from the CosIng spelling on purpose; the hyphen in "Uva-Ursi" is the botanical spelling.
- `isoamyl-p-methoxycinnamate`: differs from the CosIng spelling on purpose; lower-case "p-" is the usual chemical notation.
- `benzotriazolyl-dodecyl-p-cresol`: differs from the CosIng spelling on purpose; lower-case "p-" is the usual chemical notation.
- `cetyl-diglyceryl-tris-trimethylsiloxy-silylethyl-dimethicone`: differs from the CosIng spelling on purpose; usual INCI capitalisation.
- `lauryl-peg-10-tris-trimethylsiloxy-silylethyl-dimethicone`: differs from the CosIng spelling on purpose; usual INCI capitalisation.

Not changed, but note: "Isomaltulose(Palatinose)" became "Isomaltulose"; the trade name "Palatinose" was not added
to the record's "Also listed as" list (step 8 only writes names).

## Files

| File | What it is |
|---|---|
| `names_backup.jsonl` | Every ingredient record with all fields, read just before the first change. Never overwritten. |
| `names_applied.tsv` | Lasting before/after record: one line per change made, with the reason. |
| `names_plan.tsv` | What the next `load` would change. Empty now, because everything is applied. |
| `review_needed.tsv` | Names that look odd but have no rule. Empty now. |
| `name_rules.py` | The writing style, the hand-checked corrections, the names left alone on purpose. |
| `build_plan.py`, `load_names.py`, `dump.py` | Find, apply (`backup`, `load`, `verify`), read. |

## Running it again (after new ingredients are added)

    python3 build_plan.py          # read-only: writes names_plan.tsv and review_needed.tsv
    python3 load_names.py load     # applies the plan; records already correct are skipped
    python3 load_names.py verify

Then refresh the A–Z list (see ../index/README.md). Running everything twice changes nothing the second time
(checked: second `load` reported 0 changed, 85 already correct; `verify` found 0 mismatches and no other field
different from the backup).

## Mistakes

None on live data. One note: an early run of the plan would have written "MA-Yuen" for the plant variety
"Ma-Yuen" (Coix lacryma-jobi ma-yuen); this was caught when reading the plan, before anything was loaded.
