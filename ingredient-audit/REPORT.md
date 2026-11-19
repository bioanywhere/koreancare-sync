# Ingredient audit: what the store's ingredient data looks like

This is a read-only audit. Nothing in the Shopify store was changed. Every number below was computed by `build_report.py` from `parsed/products.jsonl`.

## How to read this report

- The ingredient text of every product was fetched from Shopify and split into names by a script (`process_page.py`) written and run by an AI assistant. The text was copied by the script, not retyped, so spelling is the supplier's. The splitting can still be wrong: the script cuts at commas and line breaks and does not understand the text.
- **No names were normalised.** Nothing was corrected, translated or merged. Two names count as the same only if they differ in upper/lower case or spacing.
- **"Usable list" means the script could split the text, not that the list is clean.** See "Limits of the usable lists" below before relying on the counts.
- During the first 400 products the rows the script flagged were reviewed and four were set to usable by hand. The other 2992 products were classified by the script's rules alone, with no individual review.

## Summary

- Products read: **3392**
- Usable ingredient list: **3010** (88.7%)
- No ingredient text at all (missing): **140** (4.1%)
- Text present but not a splittable list (unparseable): **242** (7.1%)
- Distinct ingredient names across usable lists: **12045**
- Names that appear in only one product: **7516** (62.4% of all names)
- Entries per usable list: min **1**, median **39**, max **698** (the shortest are hand-set exceptions; the longest hold many lists in one text)

The full name list with counts is in `ingredient_counts.tsv`.

## Limits of the usable lists

- **Marketing or usage prose is mixed into many usable lists.** 676 usable products (22.5%) have at least one entry that looks like prose or a run-on rather than a single name: over 100 characters, more than 8 words, or several everyday words (1406 such entries). 490 usable products have at least one entry over 80 characters (842 entries). 401 usable products carry a "Key Ingredients" paragraph inside the same text. These fragments are in the ingredient arrays and are counted as names. The detection is a word-pattern check: it misses short fragments and also catches some long genuine names, so treat the figures as rough.
- **Non-ingredient lines are counted as names.** The heading "Key Ingredients" is itself an entry in 363 products, and 78 products have a "Sales restriction: ..." line stored as an entry.

  Examples of entries stored as "ingredients":
  - `somebymi-super-matcha-pore-clean-clay-mask-100g`: "Camellia Sinensis Leaf Water (102,000 ppm) Titanium Dioxide (CI 77891)"
  - `hanskin-pha-pore-cleansing-oil-300ml`: "A lightweight facial oil that is gentle on sensitive skin"
  - `haruharuwonder-black-rice-hyaluronic-toner-for-sensitive-skin-3size`: "Black rice : fermented 100% korean-produced black rice extracts retore to the skin"
  - `tiptoe-blurry-puree-blush-z01-lavender-meringue-5g`: "It suggests moisture due to the ingredient ability of peach flower extract You can show a moist production that combines the fluffyness of the supplemental tan…"
  - `tiptoe-glowit-sorbet-tint-110-raspberry-xo-5g`: "and enriched with 10 layers of hyaluronic acid for intense"
  - `vt-cosmetics-vita-light-reedle-shot-100-2step-hydrogel-mask-2type`: "CICA REEDLE™ – Enhances absorption and soothes the skin. Pure Vitamin C (Ascorbic Acid) – Provides intense brightening and helps even out skin tone. Melazero V…"
- **The script also splits on line breaks, so labels become entries.** 778 usable products have text on more than one line. In 510 of them at least one whole line has no comma and so became a single entry (959 such entries): shade names, section headings, sentences, or a real single ingredient. The script cannot tell these apart.

  Most frequent short lines that became entries:
  - "Key Ingredients" (360 products)
  - "1-6" (6 products)
  - "Noni Extract" (5 products)
  - "Resurrection Plant Extract" (4 products)
  - "Ampoule:" (4 products)
  - "ONSEN SUI EPILOBIUM FLEISCHERI EXTRACT" (3 products)
  - "Noni" (3 products)
  - "Helps to soothe and protect the skin" (3 products)
  - "Sun Flower Seed Oil Olive Oil" (3 products)
  - "1-1" (3 products)
  - "1-2" (3 products)
  - "1-3" (3 products)
- **Several lists in one text.** 452 usable products repeat at least one name, usually because the text holds one list per shade or per item in a set. Counts in this report are per product, so repeats inside one product count once.
- 720 usable products do not start with the "Full Ingredients" header.

## How "unparseable" was decided

A text was marked unparseable when it starts with a "Key Ingredients" header, when it splits into fewer than three entries, or when more than 30% of its entries look like prose. Texts without commas fall under the second rule.

| Reason | Products |
|---|---:|
| more than 30% of entries look like prose | 79 |
| no commas at all (fewer than three entries) | 77 |
| fewer than three entries | 73 |
| starts with a "Key Ingredients" header | 13 |

- 85 unparseable texts contain no comma at all. At least 7 of those are long runs of names separated only by spaces: they are probably real ingredient lists that this audit could not split, so the unparseable group contains recoverable data.
- Lists with fewer than three entries are also in this group, so some short but genuine lists (one or two ingredients) are counted as unparseable.
- Manual exceptions: 4 products that the rules would have marked unparseable were set to usable by hand during the first 400 products:
  - `dr-jart-cryo-rubber-with-brightening-vitamin-c` (1 entries)
  - `imfrom-mugwort-essence-150ml` (1 entries)
  - `mixsoon-galactomyces-ferment-essence-100ml_brand` (2 entries)
  - `pyunkangyul-mist-toner-2-size` (23 entries)

Examples per reason (start of the text):
- starts with a "Key Ingredients" header:
  - `neogen-volume-metal-mascara-black`: "Key Ingredients Oligogeline, BIOEXTENDER SPE, Whitekera Strengthen & Protect Eyelashes"
  - `foodology-coleology-drink-mix-pro-8g-15ea`: "Key Ingredients: *Coleus Forskohlii Extract (500 mg) – Effective in fat metabolism & burning *Banaba Leaf & Ginkgo Extracts – Support blood sugar con…"
- fewer than three entries:
  - `dr-g-royal-black-snail-first-essence-165ml`: "75% Royal Black Snail Mucin Extract as base formula instead of purified water, it provides the skin with long-lasting moisture and strengthens the sk…"
  - `ooha-cocomio-beige-1-month-colored-contact-lens-2-pcs-25-powers`: "Lens (PC+Silicone Hydrogel, 48% Water), Sterile Saline Solution"
- more than 30% of entries look like prose:
  - `pyunkangyul-black-tea-line-gift-set-130ml-45ml-60ml`: "Fermented Black Tea Firmness & Anti-Aging Energy Rich antioxidants refined through deep fermentation help smooth visible signs of aging and restore e…"
  - `mediheal-derma-plus-camellia-mask-10ea`: "Key features and benefits Moisturizing: It helps to hydrate and nourish the skin. Soothing: Camellia extract is known for its soothing properties, ma…"
- no commas at all (fewer than three entries):
  - `cocoview-crescent-gray-1month-0-00d-2ea-1pack`: "- Material: HEMA - Water Content: 55%"
  - `blithe-pressed-serum-tundra-chaga-50ml`: "Antioxidant"

Brand names are taken from the square brackets in the product title and are not normalised either: 42 brands appear under more than one capitalisation (for example SKIN1004 / Skin1004; EtudeHouse / Etudehouse; PyunkangYul / Pyunkangyul), and they are listed separately below.

## Missing ingredient text

140 products have no ingredient text. "Out of" is the number of products with that tag or brand. A product can have several tags.

### By tag (top 15)

| | Products | Out of |
|---|---:|---:|
| skincare | 53 | 1608 |
| kpopgoods | 25 | 25 |
| makeup | 25 | 648 |
| serum | 18 | 573 |
| cleansing | 13 | 309 |
| cream | 12 | 423 |
| maskpack | 12 | 419 |
| eye | 10 | 74 |
| sheetmask | 8 | 293 |
| cleansingfoam | 7 | 171 |
| lip | 7 | 160 |
| pad | 7 | 98 |
| beautytools | 6 | 17 |
| suncare | 5 | 208 |
| base | 4 | 259 |

### By brand (top 15)

| | Products | Out of |
|---|---:|---:|
| Unleashia | 22 | 48 |
| HolikaHolika | 13 | 21 |
| Cosrx | 10 | 63 |
| BTS | 9 | 9 |
| Dr.Jart+ | 8 | 37 |
| BLACKPINK | 7 | 7 |
| Banilaco | 6 | 46 |
| Aestura | 5 | 11 |
| Dear,Klairs | 5 | 10 |
| Stray Kids | 5 | 5 |
| Abib | 4 | 33 |
| BeautyOfJoseon | 3 | 26 |
| Clinfinite | 3 | 4 |
| PyunkangYul | 3 | 111 |
| ANUA | 2 | 2 |

## Unparseable ingredient text

### By tag (top 15)

| | Products | Out of |
|---|---:|---:|
| skincare | 87 | 1608 |
| makeup | 50 | 648 |
| regulated | 40 | 44 |
| colorlens | 35 | 35 |
| regulated-contact-lens | 35 | 35 |
| serum | 32 | 573 |
| maskpack | 30 | 419 |
| base | 25 | 259 |
| sheetmask | 23 | 293 |
| cream | 21 | 423 |
| cleansing | 18 | 309 |
| toner | 11 | 198 |
| cleansingfoam | 10 | 171 |
| lip | 9 | 160 |
| pad | 9 | 98 |

### By brand (top 15)

| | Products | Out of |
|---|---:|---:|
| Etudehouse | 18 | 96 |
| Mediheal | 15 | 46 |
| MIXSOON | 14 | 70 |
| cocoview | 13 | 13 |
| PyunkangYul | 12 | 111 |
| OOHA | 10 | 10 |
| Dr.G | 9 | 34 |
| Espoir | 9 | 41 |
| Madeca21 | 9 | 13 |
| Rom’u | 7 | 7 |
| EtudeHouse | 6 | 23 |
| TONYMOLY | 6 | 12 |
| Belif | 5 | 40 |
| Cosrx | 5 | 63 |
| Illiyoon | 5 | 12 |

## The 40 most common ingredients

| # | Name (most frequent spelling) | Products |
|---:|---|---:|
| 1 | 1,2-Hexanediol | 2507 |
| 2 | Butylene Glycol | 2303 |
| 3 | Glycerin | 2169 |
| 4 | Ethylhexylglycerin | 1944 |
| 5 | Water | 1681 |
| 6 | Disodium EDTA | 1231 |
| 7 | Sodium Hyaluronate | 1228 |
| 8 | Niacinamide | 1208 |
| 9 | Tocopherol | 1169 |
| 10 | Panthenol | 1145 |
| 11 | Adenosine | 1120 |
| 12 | Propanediol | 1074 |
| 13 | Xanthan Gum | 961 |
| 14 | Hydrogenated Lecithin | 924 |
| 15 | Caprylyl Glycol | 922 |
| 16 | Dipropylene Glycol | 899 |
| 17 | Caprylic/Capric Triglyceride | 853 |
| 18 | Tromethamine | 832 |
| 19 | Carbomer | 814 |
| 20 | Allantoin | 745 |
| 21 | Ceramide NP | 692 |
| 22 | Centella Asiatica Extract | 672 |
| 23 | Pentylene Glycol | 669 |
| 24 | Hydrolyzed Hyaluronic Acid | 647 |
| 25 | Betaine | 624 |
| 26 | Dimethicone | 619 |
| 27 | Hydroxyacetophenone | 577 |
| 28 | Stearic Acid | 551 |
| 29 | Hyaluronic Acid | 547 |
| 30 | Fragrance | 543 |
| 31 | Glyceryl Stearate | 531 |
| 32 | Arginine | 513 |
| 33 | Cetearyl Alcohol | 506 |
| 34 | Silica | 501 |
| 35 | Titanium Dioxide (CI 77891) | 458 |
| 36 | Acrylates/C10-30 Alkyl Acrylate Crosspolymer | 453 |
| 37 | Citric Acid | 424 |
| 38 | Sodium Hyaluronate Crosspolymer | 421 |
| 39 | Squalane | 411 |
| 40 | Methylpropanediol | 406 |

## Likely duplicates and messy names

All examples below were found mechanically. None were fixed.

### Same name, different capitalisation: 1947 names

These are already counted as one name. Examples:

- "1,2-Hexanediol" (2133) / "1,2-HEXANEDIOL" (366) / "1,2-hexanediol" (357) / "1,2-HexanedioL" (1)
- "Butylene Glycol" (1936) / "BUTYLENE GLYCOL" (332) / "butylene glycol" (296) / "Butylene glycol" (13)
- "Glycerin" (1840) / "glycerin" (280) / "GLYCERIN" (247)
- "Ethylhexylglycerin" (1676) / "ETHYLHEXYLGLYCERIN" (337) / "ethylhexylglycerin" (205)
- "Water" (1740) / "WATER" (129) / "water" (17)
- "Disodium EDTA" (960) / "DISODIUM EDTA" (203) / "Disodium Edta" (56) / "disodium EDTA" (49)
- "Sodium Hyaluronate" (1119) / "SODIUM HYALURONATE" (112) / "sodium hyaluronate" (87) / "Sodium hyaluronate" (2)
- "Niacinamide" (1038) / "NIACINAMIDE" (140) / "niacinamide" (128)
- "Tocopherol" (870) / "TOCOPHEROL" (326) / "tocopherol" (159)
- "Panthenol" (1046) / "panthenol" (112) / "PANTHENOL" (66)
- "Adenosine" (963) / "ADENOSINE" (128) / "adenosine" (112)
- "Propanediol" (876) / "PROPANEDIOL" (147) / "propanediol" (117)

### Same letters, different punctuation or spacing: 897 groups covering 2353 names

These are counted as separate names. Examples (products in brackets):

- "1,2-Hexanediol" (2507) / "1,2- Hexanediol" (16) / "1,2-hexane diol" (13) / "1.2-Hexanediol" (7) / "1,2 Hexanediol" (4)
- "Butylene Glycol" (2303) / "ButyleneGlycol" (4) / "Buty lene Glycol" (2) / "Butylene Glyc ol" (2) / "BUTYLENE GL YCOL" (1)
- "Glycerin" (2169) / "GLYCERIN*" (3) / "*GLYCERIN" (1) / "다이Glycerin" (1) / "Gl- ycerin" (1)
- "Ethylhexylglycerin" (1944) / "ethylhexyl glycerin" (27) / "Ethyl hexylglycerin" (5) / "ETHYLHEXYLGLYCERIN*" (3) / "Ethyl-hexylglycerin" (1)
- "Water" (1681) / ""Water" (5) / "Water*" (3) / "'Water" (2) / ": Water" (2)
- "Disodium EDTA" (1231) / "Disodium Edta." (4) / "Disodium. EDTA" (1) / "disodium edt A" (1) / "Disodium ED TA" (1)
- "Sodium Hyaluronate" (1228) / "SODIUM HYALURONATE*" (2) / "Sodium Hyalur onate" (2) / "*sodium hyaluronate" (1) / "SODIUM HYALURON ATE" (1)
- "Niacinamide" (1208) / "niacinamide*" (2) / "Niacin amide" (1) / "Niaci namide" (1) / "niacin amide*" (1)
- "Tocopherol" (1169) / "Tocopherol." (6) / "Tocopherol"" (1)
- "Panthenol" (1145) / "PANTHEN OL" (1) / "Pan-Thenol" (1)
- "Adenosine" (1120) / "Ade nosine" (2) / "Adeno sine" (1) / "Aden- Osine" (1) / "A denosine" (1)
- "Propanediol" (1074) / "propane diol" (3) / "PROPANEDIOL*" (2) / "Pro-panediol" (2)
- "Xanthan Gum" (961) / "Xanthangum" (2) / "Xanthan Gum." (1) / "Xanthan G um" (1) / "Xa nthan Gum" (1)
- "Hydrogenated Lecithin" (924) / "HYDROGENATED LECI THIN" (1) / "HYDROGENATEDLECITHIN" (1) / "HYDRO-GENATED LECITHIN" (1) / "Hydr ogenated Lecithin" (1)
- "Caprylyl Glycol" (922) / "*CAPRYLYL GLYCOL" (1) / "CAPRYLYL GLY-COL" (1) / "caprylylglycol" (1)
- "Dipropylene Glycol" (899) / "DIPRO PYLENE GLYCOL" (1) / "Dipropylene Glycol." (1) / "D ipropylene Glycol" (1)
- "Caprylic/Capric Triglyceride" (853) / "Caprylic/ Capric Triglyceride" (5) / "Caprylic / Capric Triglyceride" (4) / "Caprylic/​Capric Triglyceride" (3) / "CaprylicCapric Triglyceride" (2)
- "Tromethamine" (832) / "tro Methamine" (2) / "Trometh-amine" (1) / "T romethamine" (1)
- "Carbomer" (814) / "CARBO-MER" (1) / "Ca rbomer" (1)
- "Allantoin" (745) / "allantoin." (1)

### Names containing Water, Aqua or Eau: 464 names

37 of them are plain water under different labels:

- "Water" (1681)
- "Purified water" (388)
- "WATER / AQUA / EAU" (163)
- "Water(Aqua)" (72)
- "Water (Aqua)" (44)
- "Aqua" (34)
- "Aqua (Water)" (28)
- "Water/Aqua" (27)
- "Water/ EAU" (18)
- "Aqua(Water)" (17)
- "Water/Aqua/Eau" (16)
- "Aqua/Water" (13)
- "Water/Eau" (13)
- "Deionized Water" (6)
- "Water\Aqua\Eau" (6)
- ""Water" (5)
- "Distilled Water" (5)
- "Purified Water (Aqua)" (4)
- "Water(Aqua/Eau)" (3)
- "Water*" (3)
- "'Water" (2)
- "'Water(Aqua)" (2)
- ": Water" (2)
- "Water (Aqua) (86.4%)" (2)
- "" WATER*" (1)

Other frequent names containing these words (mostly real, separate ingredients such as flower waters):

- "Rosa Damascena Flower Water" (86)
- "Camellia Sinensis Leaf Water" (44)
- "Sea Water" (38)
- "Melaleuca Alternifolia (Tea Tree) Leaf Water" (31)
- "Chamaecyparis Obtusa Water" (28)
- "Hippophae Rhamnoides Water" (27)
- "Lactobacillus/Water Hyacinth Ferment" (20)
- "Oryza Sativa (Rice) Bran Water" (19)
- "Centella Asiatica Leaf Water" (18)
- "Hamamelis Virginiana (Witch Hazel) Water" (15)
- "ginseng water" (14)
- "Aloe Barbadensis Leaf Water" (10)
- "Panax Ginseng Root Water" (10)
- "Pyrus Malus (Apple) Fruit Water" (9)
- "Rosa Centifolia Flower Water" (9)

### Entries over 80 characters: 637 names

- "It suggests moisture due to the ingredient ability of peach flower extract You can show a moist production that combines the fluffyness of the supplemental tannin. It co…" (15)
- "Black rice : fermented 100% korean-produced black rice extracts retore to the skin" (10)
- "[+/- MAY CONTAIN: TITANIUM DIOXIDE (CI 77891), IRON OXIDES (CI 77492), IRON OXIDES (CI 77491), IRON OXIDES (CI 77499)]" (9)
- "Contains 'Borphyrin' ingredients from France's 'Sedema' International Patent Ingredients Contains a number of ingredients that can relieve irritation and lip care" (8)
- "promoting excellent wound healing and skin regeneration. It also has soothing properties that help in trouble care. Additionally" (8)
- "CICA REEDLE™ – Skin calming absorption booster. Collagen Extract– Supports skin firmness and elasticity. Astaxanthin – A powerful antioxidant that protects and revitaliz…" (6)
- "Tea-Trica (Centella Asiatica Extract/Tea Tree Leaf Water/Pinus Palustris Leaf Extract/Chamaecyparis Obtusa Water)" (6)
- "* Hyalu-Cica Formula : Our unique combination of Centella Asiatica Extract and Hyaluronic Acids simultaneously heals and hydrates the skin." (5)
- "Centella Asiatica Extract(5,150 ppm) Centella Asiatica contains active ingredients such as madecassic acid and asiaticoside" (5)
- "CICA REEDLE™ – Enhances absorption and soothes the skin. Amino Acids – Support skin’s natural moisture balance and strengthen the skin barrier. HA-Nano Capsule – Deliver…" (5)

### Entries with digits and "%": 332 names

- "Black rice : fermented 100% korean-produced black rice extracts retore to the skin" (10)
- "Niacinamide (5%)" (5)
- "95% Natural ingredients" (4)
- "Centella Asiatica Leaf Water (3.8%)" (3)
- "CICAHYALON™ – A proprietary blend that enhances skin brightening and radiance. CICA REEDLE™ – Advanced spicul…" (3)
- "Niacinamide(2%)" (3)
- "Niacinamide(5%)" (3)
- "Retinol(0.1%)" (3)
- "Squalane (2%)" (3)
- "1,2-Hexanediol (3%)" (2)
- "[Capsule] Vitamin C 41.2% / Glutathione 5% / Caviar Complex" (2)
- "[Serum] Caviar Complex 30% / Salmon PDRN (100% Pure) 4,000ppm / 3D Hyaluronic Acid / Panthenol" (2)
- "Aloe Barbadensis Leaf Juice* (0.09199%)" (2)
- "Aloe Barbadensis Leaf Polysaccharides* (0.00001%)" (2)
- "and cruelty-free 100% free from paraben" (2)

### Entries that look like marketing text: 995 names

Found with the same word-pattern check the splitting script uses (long entries, or entries with several everyday words such as "helps", "skin", "for").

- "Sales restriction: This brand cannot be sold to Australia" (38)
- "Sales restriction: This brand cannot be sold to United Arab Emirates" (23)
- "It suggests moisture due to the ingredient ability of peach flower extract You can show a moist production that combines the fluffyness of the supplemental tannin. It co…" (15)
- "and enriched with 10 layers of hyaluronic acid for intense" (12)
- "[FREE GIFT — PO:DL Barley Hyaluronic Frozen40 Essence Pads — 2ea]" (11)
- "COPERNICIA CERIFERA (CARNAUBA) WAX / COPERNICIA CERIFERA CERA / CIRE DE CARNAUBA" (11)
- "Black rice : fermented 100% korean-produced black rice extracts retore to the skin" (10)
- "[+/- MAY CONTAIN: TITANIUM DIOXIDE (CI 77891), IRON OXIDES (CI 77492), IRON OXIDES (CI 77491), IRON OXIDES (CI 77499)]" (9)
- "Sales restriction: This brand cannot be sold to Germany" (9)
- "Contains 'Borphyrin' ingredients from France's 'Sedema' International Patent Ingredients Contains a number of ingredients that can relieve irritation and lip care" (8)
- "promoting excellent wound healing and skin regeneration. It also has soothing properties that help in trouble care. Additionally" (8)
- "Sales restriction: This brand cannot be sold to China" (8)

### Entries containing a colon (labels, "name : description"): 373 names

- "Sales restriction: This brand cannot be sold to Australia" (38)
- "Sales restriction: This brand cannot be sold to United Arab Emirates" (23)
- "[FREE GIFT — PO:DL Barley Hyaluronic Frozen40 Essence Pads — 2ea]" (11)
- "Black rice : fermented 100% korean-produced black rice extracts retore to the skin" (10)
- "[+/- MAY CONTAIN: TITANIUM DIOXIDE (CI 77891), IRON OXIDES (CI 77492), IRON OXIDES (CI 77491), IRON OXIDES (CI 77499)]" (9)
- "Sales restriction: This brand cannot be sold to Germany" (9)
- "Sales restriction: This brand cannot be sold to China" (8)
- "* Centella Asiatica Extract : Soothes and replenishes skin hydration level." (6)
- "* Hyalu-Cica Formula : Our unique combination of Centella Asiatica Extract and Hyaluronic Acids simultaneously heals and hydrates…" (5)
- "Centella Asiatica Extract: Soothes and hydrates" (5)
- "Cica Reedle™+PHYTO PDRN® Pana: Helps improve scalp circulation by gently removing dead skin cells and impurities" (5)
- "KEY INGREDIENTS Niacinamide: Improves skin tone and texture Ascorbic Acid (Vitamin C): Brightens skin and boosts collagen Hydroly…" (5)

## What this means for the ingredient database

- 382 products (11.3%) need ingredient text sourced or re-entered before they can be structured.
- The 12045 distinct names overstate the real number of ingredients: 7516 appear once, and many of those are misspellings, machine translations, prose fragments or labels.
- A normalisation step (case, punctuation, water synonyms, known misspellings) and a filter for prose and labels are needed before the names can be used as a reference list.
