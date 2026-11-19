# Cleaning the "Also listed as" lists (step 7A): done

Date: 2026-11-19. Only the `synonyms` field of the `ingredient` records was written. No other field, no
product, and none of the alias files used to match products to ingredients were touched.

## In short

| | Count |
|---|---:|
| Ingredient records | 3,081 |
| Records whose list changed | 3,081 (every list at least contained the ingredient's own name) |
| Synonym entries before | 4,567 |
| Synonym entries after | 301 |
| Records that now show an "Also listed as" line | 252 |
| Records with no synonym left (the line is hidden on the page) | 2,829 |
| Longest list after cleaning | 7 entries (limit is 12; nothing had to be cut for length) |

Most of the old entries were the ingredient's own name, with different spacing or a note in brackets.
2,356 records had exactly one entry, which was their own name.

**Nothing is lost.** Every record's original list is in `synonyms_backup.jsonl` (written before the first
change, and the script refuses to overwrite it). `synonyms_clean.jsonl` has, for each record, the list before,
the list after, and every dropped entry with its reason.

## Why entries were dropped

| Reason | Entries |
|---|---:|
| Same as the name once case, spaces, hyphens and punctuation are ignored (includes split words such as "Niaci namide") | 4,237 |
| A bracket with a function or marketing note was removed ("(humectants)", "(strengthens skin barrier)"); what was left was usually the name | 159 |
| Same as an entry already kept | 140 |
| Reviewed by hand: not an alternative name (list below) | 41 |
| Same as the INCI name (already shown on its own line) | 38 |
| A bracket with an amount or a stray code was removed ("(4,000D)", "(10)", "(EU)") | 16 |
| Same plant name with a different word in brackets than an entry already kept (typos such as "Borgamot", or a wrong plant such as "Helianthus Annuus (Blue Lotus)") | 16 |
| The bracket names a different ingredient that has its own record ("Ceramide NP (Ceramide 3)", "Limonene (Citral)") | 6 |
| Already part of the record's name ("Carmine" on "Carmine (CI 75470)") | 6 |
| Marketing or product-step wording ("Triple Ceramides", "10-Hyaluronic Complex", "Brown WATER") | 3 |
| Fewer than 3 letters ("HA-6", "No. 4") | 2 |
| Contains Korean text | 2 |
| Unbalanced brackets | 1 |
| A colour code mixed with other text | 1 |

One entry can appear under two reasons (for example a note removed from a bracket, then the rest dropped as
"same as the name").

## What was kept, and how it is written

- A real second name in a trailing bracket becomes its own entry: "Niacinamide (Vitamin B3)" gives "Vitamin B3",
  "Titanium Dioxide (CI 77891)" gives "CI 77891", "Salicylic Acid (BHA)" gives "BHA".
- "Water/Aqua/Eau" style entries (the same thing in several languages) are split; parts equal to the name or the
  INCI name are dropped, the others kept ("Eau").
- Plant names with the common name in brackets are kept whole: "Cocos Nucifera (Coconut) Oil".
- Entries written all in capitals or all in lower case get normal capitals ("DEXPANTHENOL" becomes "Dexpanthenol",
  "glycerol" becomes "Glycerol"). Mixed-case entries stay as the supplier wrote them.
- Small repairs: invisible characters removed, odd hyphens and slashes replaced by normal ones, "CI77891" and
  "Cl 77891" written "CI 77891", a word split in two rejoined when it is a word of the ingredient's own name.
  Two spellings were corrected by hand: "EthylAscorbyl Ether" to "Ethyl Ascorbyl Ether" and "Black ChokeBerry"
  to "Black Chokeberry".
- Colour codes such as "CI 77891" are kept although they have only two letters; the "fewer than 3 letters" rule
  is not applied to them.

## 15 examples

| Ingredient | Before | After |
|---|---|---|
| Niacinamide | Niacinamide · Niacinamide (Vitamin B3) · Niacin amide · Niacinamide (strengthens skin barrier) · Niacinamide(Skin-Conditioning Agent) · Niacinamide(Vitamin B3) · + Niacinamide · NIACINAMI[invisible character]DE · Niaci namide · Niacina mide · Niacinam ide | Vitamin B3 |
| Water | Water · Purified water · WATER / AQUA / EAU · Water(Aqua) · Water (Aqua) · Aqua · Aqua (Water) · Water/Aqua · Water/ EAU · Aqua(Water) · Aqua/Water · Water/Aqua/Eau · Water/Eau · Purified Water (Aqua) · Water\Aqua\Eau · Deionized Water · Distilled Water · Water (Glacier Water) · Water(Aqua/Eau) · Brown WATER / AQUA / EAU · Water(Carbonated Water) · Water(Glacier Water) · Water(Solvent) · (1step) Aqua/Water · (2step) Aqua/Water · (Water/Aqua) · Aqua(Water/Eau) · Water (Carbonated Water) | Purified water · Eau · Deionized Water · Distilled Water · Glacier Water · Carbonated Water |
| Glycerin | Glycerin · glycerol · Glycerin (humectants) · Glycerin(Humectant) · Glycerin(Plant-Derived Moisturizer) · . Glycerin · GLYCE RIN · Gl- ycerin · Glycerin. · 다이Glycerin | Glycerol |
| Panthenol | Panthenol · DEXPANTHENOL · Panthenol (strengthens skin barrier) · Panthenol(Skin-Conditioning Agents) · PANTHEN OL · Pan-Thenol · Panthenol (Vitamin B5 ) | Dexpanthenol · Vitamin B5 |
| Tocopherol | Tocopherol · Tocopherol (Vitamin E) · Tocopherol (Antioxidant) · Tocopherol(Vitamine E) · Vitamin E | Vitamin E |
| Titanium Dioxide | Titanium Dioxide (CI 77891) · Titanium Dioxide · Titanium Dioxide(CI 77891) · CI 77891 · CI 77891 (TITANIUM DIOXIDE)] · titanium dioxide (CI77891) · CI 77891 (TITANIUM DIOXIDE) · Tita nium Dioxide · Titani Um Dioxide · Titanium Dioxide (CI 778 91) · citronilide (CI 77891) · itanium Dioxide (CI 77891) · titanium dioxide (Cl 77891) | CI 77891 |
| Fragrance | Fragrance · FRAGRANCE / PARFUM · Fragrance(Parfum) · PARFUM · Fragrance (Parfum) · Fragrance/Parfum · Parfum(Fragrance) · Parfum/Fragrance · Frag Rance/Parfum · PAR FUM | (none; "Parfum" is the INCI name) |
| Salicylic Acid | Salicylic Acid · BHA (Salicylic Acid) · SALI CYLIC ACID · Salicylic Acid (BHA) | BHA |
| Ascorbic Acid | Ascorbic Acid · As corbic Acid · Pure Vitamin C (Ascorbic Acid) · Vitamin C(Ascorbic Acid) | Vitamin C |
| Centella Asiatica Extract | Centella Asiatica Extract · Centella Asiatica (Gotu Kola) Extract · Centella Asiatica (Centella Asiatica) Extract · Centella Asiatica Extract (strengthens skin barrier) · Centella AsiaticaExtract · Cente lla Asiatica Extract · Centella As iatica Extract · Centella Asiati ca Extract · Centella Asiatica Extract (skin-conditioning agents) · Centella Asiatica Extract(10) | Centella Asiatica (Gotu Kola) Extract |
| Helianthus Annuus Seed Oil | Helianthus Annuus (Sunflower) Seed Oil · Helianthus Annuus Seed Oil · Helianthus Annuus (Meadowfoam) Seed Oil · Helianthus Annuus (Sunflower) Seed Oil (Skin-Conditioning Agent) · helianthus annuus (acacia) seed oil | Helianthus Annuus (Sunflower) Seed Oil |
| CI 77491 | Iron Oxides (CI 77491) · Iron Oxide Red (CI 77491) · Iron Oxides(CI 77491) · Red Iron Oxide (CI 77491) · CI 77491 · CI 77491 (Iron Oxides) · CI 77491/Iron Oxide Red · CI 77491 (IRON OXIDE RED) · Iron Oxide (CI 77491) · Iron Oxide Red(CI 77491) · Iron Oxide(Ci 77491) · Iron Oxides(CI77491) · ultramarine (CI 77491) | Iron Oxides · Iron Oxide Red · Red Iron Oxide · Iron Oxide |
| Ethylhexyl Salicylate | Ethylhexyl Salicylate · Octisalate · Octisalate (Octyl salicylate) · ethylhexylsalicylate | Octisalate · Octyl salicylate |
| Sodium Hyaluronate | Sodium Hyaluronate · Sodium Hyaluronate (natural moisturizing factor/ humectants) · Sodium Hyalur onate · SODIUM HYALURO-NATE · SODIUM HYALURON ATE · Sod ium Hyaluronate · Sodium Hyaluronate (humectants) · Sodium Hyaluronate(2,200,000D) · Sodium Hyaluronate(4,000D) · Sodium Hyaluronate(Macromolecule & Micromolecule) · Sodium Hyaluronate(Skin-Conditioning Agent) · SodiumHyaluronate | (none) |
| Butylene Glycol | Butylene Glycol · Butylene Glycol (humectants) · ButyleneGlycol · Buty lene Glycol · Butylene Glyc ol · Butylene Glycol(Humectant) · . Butylene Glycol · BUTYLENE GL YCOL · BUTYLENE GLY-COL · Buty- lene Glycol · Butylene Gly col · Butylene Glycol(Moisturizer) · Butylene Glycol(Skin-Conditioning Agent) | (none) |

## How it was checked

- I read the before/after of the 30 most-used ingredients and 30 others, and then, because only 301 entries
  remain, **every entry that is kept** and **every entry dropped for a reason other than "same as the name /
  INCI / earlier entry"**. The rules were changed four times on the way (splitting "Water/Aqua/Eau", normal
  capitals, typo variants of plant names, the hand-reviewed list).
- After loading, all 3,081 records were read back and compared with `synonyms_clean.jsonl`: 0 differences.
  A second run of the loader changed 0 records.

## Entries removed by hand (a person may disagree)

These survived the rules but are not names of the ingredient. They are listed in `MANUAL_DROP` at the top of
`clean_synonyms.py`; delete a line there and re-run to bring one back.

- Supplier typos or wrong words: "citronilide" and "itanium Dioxide" (Titanium Dioxide), "Vitamine E"
  (Tocopherol), "ultramarine" (CI 77491), "red iron oxide" and "yellow oxide" (CI 77492, the yellow one).
- Marketing or product wording: "Pure Vitamin C", "Plant-derived oils", "Sevenberry Concentrated Powder",
  "Mango Flavor", "Oligosaccharide Mixture Powder", "Infusion", "fermentation extract", "lactinfermentates",
  "Fermented Centella", "Dietary Fiber", "Carrot Collagen", "EGF Liposome", "Wild Simulated Ginseng",
  "Pink Salt", "Black Rice".
- A related but different substance: "Vitamin C" on Sodium Ascorbyl Phosphate and "Vitamin E" on Tocopheryl
  Acetate (both are derivatives), "Stevioside" on Glucosyl Stevioside, "C6-20 Olefin" on Hydrogenated
  Polydecene, "Alkylpolyglucoside" (a family name) on Coco-Glucoside and Caprylyl/Capryl Glucoside.
- Wrong plant in the bracket: Polygonum Cuspidatum "(Wormwood)", "(Bitter Grass)", "(Blue Lotus)",
  "(Safflower)"; Nasturtium Officinale "(blue lotus)", "(plate flower)"; Helianthus Annuus "(Kirayata)";
  Carthamus Tinctorius "(Sunflower)"; and the typos "(Golgi Berry)", "(Graprfruit)", "(Suniower)".

## What a person should double-check

1. **Kept entries that are loose rather than exact.** "BHA" on Betaine Salicylate; "Glacier Water" and
   "Carbonated Water" on Water; "Black Tea" on Camellia Sinensis Leaf Extract; "Iron Oxides" / "Iron Oxide" on
   all three of CI 77491, 77492 and 77499; "CI 77004" on both Bentonite and Kaolin; "Aluminum" on CI 77000;
   "Sake" on Rice Ferment Filtrate; "Ceramide PC-104" on Hydroxypropyl Bispalmitamide MEA.
2. **Common names in brackets come from suppliers and were not checked against a reference.** Where a record
   had several, the most used one was kept. Some look doubtful: "Phaseolus Lunatus (Green Bean)",
   "Houttuynia Cordata (Tsi)", "Astrocaryum Murumuru (Palm)", "Cinchona Succirubra (Quinine)".
3. **Some record names themselves carry a wrong or odd bracket.** This step did not change names:
   "Helianthus Annuus (Bitter Grass) Extract", "Prunus Amygdalus Dulcis (White Willow) Bark Extract",
   "Chamomilla Recutita (Bergamot) Oil", "Salvia Officinalis (Citrus) Leaf Oil",
   "Tamarindus Indica Seed Polysaccharide(Tamarind seed-derived moisturizer)",
   "Taraxacum Platycarpum Extract(Skin-Conditioning Agent)", and names with a split word such as
   "Octad ecane", "Lactococ cus/Bean Seed Extract Ferment Filtrate", "Citrus Auran- tium Amara (Bitter Orange)
   Flower Extract". They show up as they are in the new A–Z list.
4. **Other-language names were kept** ("Eau", "Miel", "Eau de Mer", "Extrait de Levure", "Huile Végétale",
   "Cire Microcristalline"). Say if only English names should show.
5. **Second names that were not listed because they have their own record**: "Ceramide 3" (on Ceramide NP),
   "Carrageenan" (on Chondrus Crispus), "CI 77007" (on Ultramarines). These pairs may be the same ingredient
   under two records; merging records is a separate decision.

## Files

- `clean_synonyms.py`: `backup`, `plan`, `sample`, `load`, `verify`. Safe to re-run; the plan is always computed
  from the backup, and `load` only sends records whose list differs from the plan.
- `synonyms_backup.jsonl`: id, handle, name, INCI name and the original list of all 3,081 records.
- `synonyms_clean.jsonl`: handle, name, before, after, dropped (entry and reason).

On the ingredient page the theme section used to hide synonyms shorter than 4 characters; that is now 3, so
"BHA", "PHA", "LHA", "FOS" and "Eau" show (saved in the theme, visible after the theme is published).
