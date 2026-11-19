# Second review of the ingredient texts (step 10, parts A and B)

Date: 2026-11-19. **This review was done by an AI model, not by a specialist.** Every text and every link
was checked against public references, but nobody with dermatological or regulatory training has read it.
The records are therefore marked `ai_source_checked`, a new status between `ai_draft` and `reviewed`;
`reviewed` stays reserved for a human.

## In short

| | Count |
|---|---:|
| Ingredient records with a text, all now `ai_source_checked` | 348 |
| ...first 200 (step 6): formulation helpers | 126 (123 unchanged, 3 reworded) |
| ...first 200 (step 6): skin-care ingredients | 74 (42 unchanged, 5 reworded only, 27 with links changed) |
| ...added in this step (part B) | 148 |
| Records that failed and were emptied | 0 |
| Skin-concern links removed / added among the 74 | 15 / 2 |
| Skin-type links removed among the 74 | 17 |
| Skin-care ingredients of the first 200 with at least one concern, before / after | 63 / 52 |
| Different reference pages cited | 261 |

Read back from Shopify after loading: 348 records compared field by field, 0 differences; every record still
starts its source list with the CosIng link and has its new references appended; no record outside the file
has a text, a concern or a skin type.

## How the check was done

- For each of the 74 skin-care ingredients I looked for at least one reference that is not CosIng and not
  marketing: safety assessments of the Cosmetic Ingredient Review (CIR, published in the International Journal
  of Toxicology), peer-reviewed dermatology reviews and trials (read on PubMed / PubMed Central), one US FDA
  page (alpha hydroxy acids), PubChem (what a compound is) and NCBI Taxonomy (which plant a Latin name is).
- `review.jsonl` says for every reference **how it was read**: "abstract read", "full text read (machine
  summary of the page)", "title only" or "name and identity looked up". Most CIR reports were read as abstracts
  only: they confirm the function of an ingredient group in cosmetics, not every detail.
- A statement or link stayed only if a reference supports it. A concern link whose only basis was CosIng's
  function list or common marketing was removed. Where the evidence exists but is thin (one small study,
  laboratory work), the wording was softened ("used in" instead of "commonly used in") and the note says so.
- The 126 helpers were checked against their CosIng function and general chemistry, as agreed; no web
  reference was looked up for them except one.
- The writing rules of step 6 still apply and are enforced by the loader (no treat / cure / heal / prevent,
  no numbers, no study claims, at most 45 words; the longest text is 38 words).

## What changed in the first 200, and why

| Ingredient | Change | Reason |
|---|---|---|
| niacinamide | concern added: dark-spots; text changed | Dark spots added: the review reports reduced hyperpigmented area in controlled trials. Pores from the review, sebum from the Draelos trials. |
| caprylic-capric-triglyceride | text changed | "usually" softened to "often": the source of the fatty acids was not checked. |
| allantoin | concern removed: redness-and-sensitivity, dryness; skin type removed: sensitive | Both links and the skin type removed: the only reference read (CIR) calls it a skin-conditioning agent; the soothing and skin-protecting functions come from CosIng alone. The US skin-protectant monograph (21 CFR 347) would support them but could not be opened from this environment. |
| ceramide-np | skin type removed: sensitive | Barrier and dryness links supported by the moisturiser reviews (ceramides, cholesterol and fatty acids as barrier lipids). Skin type Sensitive removed: no reference read ties ceramides to sensitive skin specifically. |
| silica | text changed | "mineral powder" removed: cosmetic silica is commonly made synthetically. |
| asiaticoside | skin type removed: sensitive | Named as an active Centella compound in the reviews; the supporting work is laboratory and animal work, so the wording stays "commonly used in". Skin type Sensitive removed (no human cosmetic data read for the single compound). |
| beta-glucan | concern removed: redness-and-sensitivity; skin type removed: sensitive; text changed | Review covers moisturising use; "soothing", the Redness link and skin type Sensitive removed (not in the reference). |
| madecassoside | skin type removed: sensitive | Named as an active Centella compound in the reviews; the supporting work is laboratory and animal work, so the wording stays "commonly used in". Skin type Sensitive removed (no human cosmetic data read for the single compound). |
| asiatic-acid | skin type removed: sensitive | Named as an active Centella compound in the reviews; the supporting work is laboratory and animal work, so the wording stays "commonly used in". Skin type Sensitive removed (no human cosmetic data read for the single compound). |
| triethoxycaprylylsilane | text changed | It is a silane, not a silicone; wording corrected. |
| madecassic-acid | skin type removed: sensitive | Named as an active Centella compound in the reviews; the supporting work is laboratory and animal work, so the wording stays "commonly used in". Skin type Sensitive removed (no human cosmetic data read for the single compound). |
| dipotassium-glycyrrhizate | skin type removed: sensitive | CIR: skin-conditioning agent; soothing-type effects reported in laboratory and animal work only. Skin type Sensitive removed. |
| hydroxypropyltrimonium-hyaluronate | concern removed: dryness; text changed | No reference found for this derivative itself (the CIR report covers the parent hyaluronic acid). "used in hydrating products" and the Dryness link removed. |
| glycereth-26 | text changed | "without stickiness" removed (a feel claim nothing supports). |
| camellia-sinensis-leaf-extract | skin type removed: combination; text changed | The review finds "some evidence" from small trials that tea polyphenols reduce sebum. Skin type Combination removed (not in the reference). |
| glutathione | text changed | Softened: the review calls the efficacy of topical glutathione questionable (one small controlled trial). Link kept as "used in", flagged as weak. |
| gluconolactone | concern removed: dullness-and-uneven-tone; concern added: dryness; text changed | Dullness link removed (tone effects were reported only in combination with other agents); Dryness added (reviews describe PHAs as humectants and moisturisers). |
| copper-tripeptide-1 | text changed | "commonly" removed. Evidence is mostly laboratory work; the one human study in the Yi review found no objective advantage. Link flagged as weak. |
| macadamia-ternifolia-seed-oil | skin type removed: dry; text changed | "rich" and skin type Dry removed: only the general CIR report on plant oils (emollient use) supports it. |
| ascorbic-acid | text changed | "dullness" removed from the text; the reviews support pigmentation (uneven tone, dark spots), not dullness as such. |
| lecithin | text changed | "usually" softened to "often" (egg and other sources exist). |
| portulaca-oleracea-extract | concern removed: redness-and-sensitivity; skin type removed: sensitive; text changed | Soothing statement, Redness link and skin type removed: what was found is medical or about mixtures, nothing on cosmetic use of the extract alone. |
| houttuynia-cordata-extract | concern removed: redness-and-sensitivity, blemish-prone-skin; text changed | Both links removed: the review is pharmacological (not about skin care) and the blemish link rested on marketing. |
| olea-europaea-fruit-oil | concern removed: dryness; skin type removed: dry; text changed | Dryness link and skin type Dry removed: the plant-oil review reports that olive oil can weaken the skin barrier. |
| salicylic-acid | skin type removed: combination | Text unchanged and strictly cosmetic. Skin type Combination removed (the reviews mention oily skin only). In the US it is also a regulated drug ingredient; no drug claim is made. |
| ulmus-davidiana-root-extract | concern removed: dryness; text changed | "Japanese elm" corrected (that name belongs to one variety). Dryness link removed: a single laboratory study is not enough. |
| scutellaria-baicalensis-root-extract | skin type removed: sensitive | CIR lists skin-conditioning and skin-protectant functions; soothing is the CosIng function. Skin type Sensitive removed. |
| ceramide-ap | skin type removed: sensitive | Barrier and dryness links supported by the moisturiser reviews (ceramides, cholesterol and fatty acids as barrier lipids). Skin type Sensitive removed: no reference read ties ceramides to sensitive skin specifically. |
| ficus-carica-fruit-extract | concern removed: dryness | Dryness link removed: the humectant function comes from CosIng alone. |
| ceramide-eop | skin type removed: sensitive | Barrier and dryness links supported by the moisturiser reviews (ceramides, cholesterol and fatty acids as barrier lipids). Skin type Sensitive removed: no reference read ties ceramides to sensitive skin specifically. |
| anhydroxylitol | concern removed: dryness; text changed | Feel statement and Dryness link removed: only the identity could be confirmed outside CosIng. |
| ceramide-ns | skin type removed: sensitive | Barrier and dryness links supported by the moisturiser reviews (ceramides, cholesterol and fatty acids as barrier lipids). Skin type Sensitive removed: no reference read ties ceramides to sensitive skin specifically. |
| xylitylglucoside | concern removed: dryness; text changed | Feel statement and Dryness link removed: only the identity could be confirmed outside CosIng. |
| palmitoyl-tetrapeptide-7 | concern removed: fine-lines-and-loss-of-firmness; text changed | Fine-lines link removed: not covered by the peptide review; the link rested on marketing. |
| biosaccharide-gum-1 | concern removed: dryness; text changed | "moisturising and soothing products" and the Dryness link removed (not in the reference). |

Main patterns:

- **"Sensitive" skin type**: kept only for panthenol and the two whole-plant Centella extracts (human data on
  soothing). Removed from the four Centella compounds, the ceramides, allantoin, beta-glucan, the licorice
  salt, purslane and skullcap.
- **Olive oil**: the plant-oil review reports that olive oil can weaken the skin barrier, so it is no longer
  linked to dryness or dry skin.
- **Links that rested on marketing only**: heartleaf (blemish-prone, redness), purslane (redness),
  palmitoyl tetrapeptide-7 (fine lines), Ulmus davidiana root (dryness), biosaccharide gum-1,
  anhydroxylitol, xylitylglucoside, fig extract and one hyaluronic acid derivative (dryness).
- **Allantoin** lost both links although it is a well-known skin protectant: the reference that would support
  them (the US skin-protectant monograph, 21 CFR 347) could not be opened from this environment. A human can
  put the links back after reading it.
- **Niacinamide** gained "Dark spots" (reduced hyperpigmented area in controlled trials);
  **gluconolactone** swapped "Dullness" for "Dryness".
- **Salicylic acid**: text unchanged, strictly cosmetic; skin type "Combination" removed.
- One factual correction: Ulmus davidiana is not "the Japanese elm" (that is one variety of it).
  One chemistry correction among the helpers: triethoxycaprylylsilane is a silane, not a silicone.

## Part B: 148 more ingredients

Chosen in order of product count from the ingredients after the first 200, skipping helpers and everything I
could not support. 46 of them carry at least one concern link, 2 a skin type (two more ceramides).

- 97 with a CIR report or a peer-reviewed reference (a few simple compounds only with a PubChem record, then without links): vitamin A forms, vitamin C derivatives, arbutin, kojic
  acid, tranexamic acid, AHAs and PHAs, urea and other humectants, 2 ceramides, 15 plant oils, 14 amino acids,
  collagen and elastin, 5 peptides, tea tree, oat, aloe, honey, seaweeds, rice, two ferments and others.
- 51 "identity only" plant extracts: the text says which plant and plant part it is (checked in NCBI
  Taxonomy) and repeats the CosIng function. No use statement and no link, because I found nothing solid.
- In the new texts the sentence "The EU inventory lists its function(s) as ..." is built by script from the
  CosIng functions stored for the ingredient (at most three are shown; drug-like function names such as
  anti-seborrheic or antimicrobial are left out and replaced by "among others").

Not added although common in the store, because I could not support them: hexapeptide-9, nonapeptide-1,
acetyl tetrapeptide-5 and other peptides, polyglutamic acid, the two silanol hyaluronates, phytosterols,
zinc PCA, kaolin and bentonite (no reference on oil absorption found) and snail secretion filtrate.
Galactomyces ferment filtrate and Bifida ferment lysate were added, but without links.

## What a human should still check

1. **Links flagged as weak or family-level** in `review.jsonl` (6 records): sodium-hyaluronate-crosspolymer, hydrolyzed-sodium-hyaluronate, glutathione, copper-tripeptide-1, olea-europaea-fruit-oil, tripeptide-1.
2. **Tranexamic acid, arbutin, kojic acid, retinol, salicylic acid**: the literature is partly medical. The
   texts only say what products they are used in. Decide whether these "Dark spots" / "Fine lines" /
   "Blemish-prone" links are acceptable in each market (US, Colombia).
3. **Capryloyl salicylic acid**: the CIR panel found the safety data insufficient in 2024. Lactic and glycolic
   acid: the FDA page asks for a sun-sensitivity warning on AHA products. Propolis and tea tree oil: contact
   allergy is documented. None of this is shown to shoppers yet (the `cautions` field is still empty).
4. **The 51 identity-only plant extracts**: common names come from me and were cross-checked with NCBI
   Taxonomy; three label names are older synonyms that NCBI lists under another name (Chamomilla recutita,
   Gardenia florida, Mentha viridis).
5. **CIR group reports** (244 plant oils, amino acids, sugars, ceramides): I read the abstract and did not
   look up each ingredient in the report's own list.
6. The ingredient page still ends with one source line that names CosIng only (a theme setting). The full
   reference links are in each record's `source_urls` but are not shown on the page.
7. Everything is still English only.

## Files

- `review.jsonl`: one line per ingredient: handle, part, before, after, verdict (confirmed / softened /
  links_changed / added), references (url, title, how it was read), notes.
- `review_data.py`: the references and decisions, in one readable file. **Edit this to change a decision.**
- `build_review.py`: builds `review.jsonl` and the final `../enrichment/ingredient_drafts.jsonl` (no network).
- Loading: `python3 ../enrichment/load_enrichment.py check | load | verify`. The loader now writes only
  records that differ, accepts the status `ai_source_checked` and appends references to `source_urls`.

## Mistakes

None on live data in this part.
