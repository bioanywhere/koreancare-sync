# AI-written product descriptions (step 11, 2026-11-19)

## What was done

251 products had nothing to show under "About this product": the supplier sent only "How to use" and
"Ingredients" (or nothing at all). Each of them now has a short factual description, stored in a new product
field and shown on the product page in place of the missing text. The supplier's own text was not changed.

- **Found**: 251 of 3,401 products (all ACTIVE), using exactly the rule the product page uses.
- **Written**: 251. **Skipped**: 0. Every product could be identified from its title and tags.
- **Stored**: product metafield `beauty.description_ai` ("AI-written description", multi-line text). 251 products
  have it; none of them has supplier About text.
- **Theme**: saved to the live theme but **not published** (see "Theme" below).

| Product type | Descriptions |
|---|---|
| Skin care (serum, cream, toner, pads, eye and lip care) | 79 |
| Makeup | 70 |
| Masks and patches | 26 |
| K-pop albums | 25 |
| Cleansers | 18 |
| Contact lenses (regulated) | 17 |
| Sun care | 12 |
| Hair care | 2 |
| Body care | 1 |
| Beauty tools (a hairband) | 1 |

128 of the 251 have no ingredient list at all, 25 a partial one, 98 a complete one. 87 descriptions are a single
neutral sentence (type, brand, size or shade); 85 name ingredients from the product's own list.

## The rules that were followed

- 1 to 3 sentences, at most 60 words, plain American English.
- Only what the data shows: product type (tags and title), brand, size, shade or version (title and variant
  names), what the title itself names, ingredients that are really in the list, and the supplier's directions.
- Where an ingredient is named, its place in the list is given honestly ("second ingredient", "near the end of
  the list"). Something far down a long list is not presented as a highlight.
- Percentages and amounts only when the title or the ingredient text states them (for example "Panthenol (10%)").
- No invented texture, scent, finish, results, awards or labels such as "dermatologist tested" or "for all skin
  types". "Vegan" appears only where it is part of the product name, and is quoted as such.
- No medical wording. General statements are cosmetic ones: "often chosen for", "commonly used in products for".
- Sun care: the SPF / PA from the title is repeated and nothing else is said about protection. Sunscreens whose
  title has no SPF get no rating.
- Contact lenses: only what they are (brand, color name, 1-day or 1-month, power as printed in the title, pieces
  per pack, listed material). No benefit statements. No supplements were among the 251.
- Makeup: type, brand, shade names, size. The supplier's "ingredient lists" for much of the makeup are visibly
  incomplete (8 ingredients for a blush), so they were not used.
- Sets: named as a set, with the items listed from the title.
- K-pop albums: album name, artist and version from the title only.

## Examples

| Product | Description |
|---|---|
| [Medicube] Kojic Acid Turmeric Niacinamide Serum 30ml | A water-based serum from Medicube, 30ml. Niacinamide is the second ingredient, turmeric root extract the sixth and kojic acid the ninth. Niacinamide serums are often chosen for uneven-looking tone, visible pores and excess shine. |
| [Purito] Mighty Bamboo Panthenol Cream 100ml | A water-based face cream from Purito, 100ml. Panthenol (10%) is the second ingredient, followed by squalane; niacinamide is sixth and bamboo extract (3,497 ppm) seventh. Panthenol is a moisturizing ingredient commonly used in products for dry or sensitive-feeling skin. |
| [Banilaco] Overnight Firming Retinol Sleeping Mask 100ml | A water-based sleeping mask from Banila Co, 100ml, applied as the last step of an evening routine. Niacinamide is fifth in the ingredient list, with squalane and bakuchiol soon after. Retinol, named in the title, is near the end of the list. |
| [PyunkangYul] Deep Cleansing Oil 290ml | An oil-type cleanser from Pyunkang Yul, 290ml. The base is ethylhexyl stearate and isopropyl myristate, and the list also includes sunflower, jojoba, macadamia, sweet almond and avocado oils. |
| [BeautyOfJoseon] Relief Sun Aqua-fresh Rice+B5 (SPF50+ PA++++) 50mL | A sunscreen from Beauty of Joseon, 50ml, labelled SPF50+ PA++++. Rice seed water is the second ingredient after water, and panthenol (vitamin B5) is also in the list. It goes on as the final step of a skincare routine. |
| [Banilaco] Romantic Blush Lip & Cheek 3.7g - Calm Calm | A lip and cheek blush from Banila Co in the shade Calm Calm, 3.7g. |
| [Unleashia] A by Unleashia Pillow Kiss Lip Pencil 0.3g - 3 Colors | A lip pencil from A by Unleashia, 0.3g, in 3 colors: No.1 Lovesome, No.2 Charming and No.3 Bare Shadow. |
| [cocoview] Crescent Gray 1month 0.00D 2ea/1Pack | cocoview colored contact lenses in Crescent Gray: 1-month lenses, 0.00D, 2 lenses per pack. The listed material is HEMA with 55% water content. |
| [MIXSOON] (Step 1,2,3) Bean Cleansing Oil, Centella Cleansing Foam, Centella Asiatica Toner  Sachet [1.5ml*3ea] | A sachet set from MIXSOON with three 1.5ml sachets: Bean Cleansing Oil, Centella Cleansing Foam and Centella Asiatica Toner. The title labels them steps 1, 2 and 3. |
| [HolikaHolika] Good Cera Super Ceramide Cream 60ml | A face cream from Holika Holika's Good Cera line, 60ml, with "Super Ceramide" in its name. |
| [BLACKPINK] BLACKPINK 3rd MINI ALBUM [DEADLINE] BLACK Ver. | DEADLINE, the 3rd mini album by BLACKPINK, in the BLACK version. |

## The two read-throughs

Before loading, an automatic check ran over all 251 (`descriptions.py check`): length, sentence count, a list of
forbidden words, every number against the product's own data, and every ingredient word against the product's
ingredient text, title or directions. First run: 15 flags. Two were real (two texts had four sentences; both
shortened). The rest were the check being too strict (a shade called "Calm Calm", step numbers written "1,2,3",
shea butter spelled only in Latin in one list) and the check was corrected. No ingredient was named that is not
in its product's data.

The second read by eye removed wording that went a little further than the data:

- "a soap-type cleansing base" (a conclusion, replaced by the ingredient names);
- "which points to a small amount" after "retinol is near the end of the list" (a conclusion, removed);
- "a talc-based powder" for two contour palettes (replaced by "talc and mica are its first two ingredients");
- "with a 1mm tip", "made to be worn with makeup", "100 per container" (not literally in the data);
- "massaged onto dry skin" where the directions say dry hands;
- "then shea butter" where shea butter is eleventh; "further down" where the ingredients are at the very end.

## Theme (saved, not published)

Theme: the live theme, `gid://shopify/OnlineStoreTheme/161928380487`. Two files were changed and saved as one
version. **Visitors see nothing until the theme is published.**

- `blocks/bp-product-info.liquid`: when the supplier About text is empty and `beauty.description_ai` has a value,
  the "About this product" row shows it as one escaped paragraph. When supplier text exists, nothing changed and
  the AI text is never read.
- `snippets/meta-tags.liquid`: on product pages with an AI description, the meta description, `og:description`
  and `twitter:description` use it, but only when the automatic page description is empty or begins with a
  leftover heading ("Details", "Description", "How to use", "Ingredients", "Full Ingredients"). A description
  typed by hand in the admin (Search engine listing) is kept. All other pages are unchanged.

Checked with screenshots of the unpublished version: a serum (Centellian24 Madeca Vitamin 15+), a blush (Banila
Co Romantic Blush, Calm Calm), a contact lens (cocoview Crescent Gray) and a product with supplier text (By
Wishtrend Propolis Energy Boosting Essence). The first three show the new row, open, in the same style as the
other rows; the fourth is unchanged. A temporary on-page readout (removed before saving) confirmed that the
meta description of the serum switched from "How to useApply an appropriate amount..." to the AI text, and that
the By Wishtrend page kept its own.

## What a person should double-check

1. **Publish the theme** when ready; until then the texts are stored but invisible.
2. **Read a sample**, above all the 85 descriptions that name ingredients. The positions are taken from the
   supplier's list; if that list is wrong, the sentence is wrong. `product_descriptions.jsonl` has, per product,
   the facts each text relies on (`facts_used`).
3. **General ingredient sentences** ("niacinamide is commonly used in products for uneven-looking tone") were
   written from general knowledge in cautious wording. If the store prefers none of these, they are the last
   sentence of the text and easy to cut.
4. **Products whose supplier data looks wrong** (described neutrally, data left as it is):
   - `[PyunkangYul] Royal Elegance Hairband` carries a five-item ingredient list.
   - `[PyunkangYul] Barrier Shield Gel Mask 50ml`: the directions are for a spray and name other products, so
     the ingredient list was not trusted; one neutral sentence only.
   - `[Etudehouse] Play Multi Eyes 6.8g - Milky berry` is tagged as a wash-off mask; it is described as eye makeup.
   - `[Medicube] AGE-R Booster Pro Mini White` is a device tagged as a serum; the description repeats the modes
     the supplier lists (red LED, blue LED, electroporation) and no effect. Devices may fall under other rules.
   - `[Banilaco] Silky Glow Highlighter WH01 Forzen 3.6g` exists twice (and "Forzen" is the supplier's spelling).
   - `[Dear Klairs] Illuminating Supple Blemish Cream` and `[haruharuwonder] Rose PDRN Peptide Glowy Balm` are
     tagged as creams; the first is described only as "a cream", the second as a lip balm (per its directions).
   - `[Purito] Mighty Bamboo Panthenol Cream` has a supplier note about countries the brand may not be sold to
     at the end of its ingredient text; it shows in the Ingredients row.
5. **Contact lenses and the device**: the texts make no claims, but whether these products may be sold in the
   United States and Colombia at all is a separate question that this work did not look at.
6. **Shade lists** in a description (for example "in 3 colors: ...") were true on 2026-11-19. If the supplier
   adds or removes a shade, re-run as below and rewrite that line.
7. Six products have supplier About text of only a few words (for example "Lip Tint", "Eye Shadow Palette").
   They count as having supplier text and were left alone.

## Re-running for new products

    python3 ingredient-audit/descriptions/gather_facts.py        # rewrites targets.jsonl (read-only on Shopify)
    python3 ingredient-audit/descriptions/descriptions.py check  # lists "no description yet" products
    # write the new lines into product_descriptions.jsonl (same rules), then:
    python3 ingredient-audit/descriptions/descriptions.py check
    python3 ingredient-audit/descriptions/descriptions.py load
    python3 ingredient-audit/descriptions/descriptions.py verify

- `gather_facts.py` finds every product without About text and saves what is known about it.
- The writing itself is done by an AI session (or a person) reading `targets.jsonl`; there is no automatic writer.
- `load` writes only `beauty.description_ai`, only where the value differs, 25 products per call, and skips a
  product that has received supplier text in the meantime. Running it twice writes nothing the second time.
- `verify` compares all products with the file. On 2026-11-19: 3,401 products, 251 with the field, 0 differences,
  0 on products with supplier text, 0 products without any About text left.
- If the supplier later sends a description for one of the 251, the page shows the supplier text automatically.
  The stored AI text is then unused; `check` reports the line ("not in targets.jsonl") so it can be removed from
  the file, and the field can be cleared in the admin.
- `desc_backup_4.jsonl` in this folder is from earlier work and is not used here.
