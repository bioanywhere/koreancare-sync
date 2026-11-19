"""Plain-language report for normalize.py. Every number comes from the `stats` dict."""


def n(x):
    return format(x, ',')


def pct(a, b):
    return '%.1f%%' % (100.0 * a / b) if b else 'n/a'


def render(s):
    st = s['status']
    P = s['products']
    cross = s['cross']
    fl = s['flags']
    m = s['methods']
    total_links = sum(m.values())
    L = []
    A = L.append

    A('# Ingredient normalisation: what the cleaned-up ingredient data looks like')
    A('')
    A('This is step 3 of the ingredient database. It is an offline analysis: **nothing in the Shopify store was '
      'read or changed in this step.** The script `normalize.py` re-read the supplier text saved by the audit '
      '(`../parsed/products.jsonl`), cleaned it, and compared every name with an official ingredient list. '
      'Every number below was written by the script from its own output (`stats.json`); none was typed by hand.')
    A('')
    A('## The short version')
    A('')
    A('- The audit counted **%s** different "names". After cleaning there are **%s verified ingredients** '
      '(found in the EU reference list), **%s candidates** (not in the list, but they look like ingredient names '
      'and recur) and **%s unmatched leftovers** (typos, mistranslations, labels, one-offs).'
      % (n(s['audit_distinct']), n(s['verified']), n(s['candidate']), n(s['unmatched'])))
    A('- Of %s products: **%s complete** (%s), **%s partial** (%s), **%s missing** (%s).'
      % (n(P), n(st.get('complete', 0)), pct(st.get('complete', 0), P), n(st.get('partial', 0)),
         pct(st.get('partial', 0), P), n(st.get('missing', 0)), pct(st.get('missing', 0), P)))
    A('- Water is now one ingredient found in **%s** products (the audit showed "Water" in %s).'
      % (n(s['water_products']), n(s['audit_water'])))
    A('- "Complete" means: a real list was found and every name in it was linked. It does **not** prove that the '
      'supplier\'s text is itself complete or correct.')
    A('')
    A('## The reference list that was used')
    A('')
    A('- **What:** the European Commission\'s CosIng "Ingredients and Fragrance inventory" (%s entries): INCI name, '
      'CAS number, function(s) and a restriction column that points to the annexes of the EU cosmetics regulation.'
      % n(s['ref_entries']))
    A('- **Where it came from:** the official download address no longer serves the file (it returns the CosIng '
      'web page) and the Commission\'s data service needs an access key, so an **unofficial public copy** was used: '
      'the file `COSING_Ingredients-Fragrance Inventory_v2.csv` from the Hugging Face dataset `nad949/CosIng`, '
      'retrieved 2026-11-19. Exact address, checksum and everything that was tried are in `reference/SOURCE.md`.')
    A('- **How current:** the newest entry in the file is dated **%s**. Ingredients registered after that are not '
      'in it and will show up here as candidates or unmatched even if they are legitimate.' % s['ref_latest_update'])
    A('- **Not verified against the live database.** Treat "verified" as "matches this copy of CosIng", not as a '
      'legal or regulatory confirmation.')
    A('')
    A('## What "verified", "candidate" and "unmatched" mean')
    A('')
    A('| Class | Meaning | Distinct names | In the master file? |')
    A('|---|---|---:|---|')
    A('| verified | The supplier\'s name matches an entry of the reference list | %s | yes |' % n(s['verified']))
    A('| candidate | Not in the reference; looks like an ingredient name and appears in at least %d products of at '
      'least %d brands. **Inferred, not confirmed** | %s | yes, marked "candidate" |'
      % (s['candidate_min_products'], s['candidate_min_brands'], n(s['candidate'])))
    A('| unmatched | Everything else that is not plainly a sentence: typos, mistranslations, shade labels, one-offs '
      '| %s | no, see `review_unmatched.tsv` |' % n(s['unmatched']))
    A('| **total** | | **%s** (was %s) | |' % (n(s['distinct_now']), n(s['audit_distinct'])))
    A('')
    A('- %s of the %s unmatched names appear in only one product.' % (n(s['unmatched_once']), n(s['unmatched'])))
    A('- %s unmatched names are one or two letters away from a reference name (for example "thromethamine" / '
      'TROMETHAMINE). These are **suggestions only** and were not merged; they are listed next to the name in '
      '`review_unmatched.tsv` for a person to approve or reject.' % n(s['unmatched_with_suggestion']))
    A('- %s of the verified ingredients appear in only one product.' % n(s['verified_once']))
    A('- Marketing sentences, headings, sales-restriction notices and gift notes are removed and are in neither '
      'list.')
    A('')
    A('### How a supplier name gets matched (and how often each rule fired)')
    A('')
    A('Only these rules link a name to a reference entry. A name that needs anything else stays unmatched.')
    A('')
    A('| Rule | Example | Times used | Share |')
    A('|---|---|---:|---:|')
    rules = [
        ('exact', 'Same name apart from capitals, spaces, hyphens, punctuation', '"1,2- Hexanediol", "Buty lene Glycol"'),
        ('parenthesis-dropped', 'Reference name with an extra bracketed note or common name',
         '"Melaleuca Alternifolia (Tea Tree) Leaf Water", "Titanium Dioxide (CI 77891)"'),
        ('cosing-cross-reference', 'The reference itself points a common name to the INCI name',
         '"Water" -> AQUA, "Honey" -> MEL, "Beeswax" -> CERA ALBA'),
        ('parenthesis-content', 'A colour label followed by a reference name in brackets',
         '"Red 7 Lake (CI 15850)" -> CI 15850'),
        ('space-split', 'Several reference names run together without commas', '"Water Talc" -> Water + Talc'),
        ('manual-alias', 'Hand-written alias table (%d entries: %s)' % (len(s['manual_aliases']),
                                                                       ', '.join(s['manual_aliases'])),
         '"Fragrance" -> PARFUM'),
        ('same-ingredient-slash', 'One ingredient printed in several languages', '"WATER / AQUA / EAU"'),
        ('cosing-synonym', 'Synonym printed in the reference row (INN or pharmacopoeia name, or the synonym list '
                           'of a cross-referenced entry)', '"Purified Water" -> AQUA, "Mineral Oil" -> PARAFFINUM LIQUIDUM'),
        ('slash-split', 'Two different reference names joined by a slash', '"Ceramide NS/Ceramide NG"'),
    ]
    for k, desc, ex in rules:
        if m.get(k):
            A('| %s | %s | %s | %s |' % (desc, ex, n(m[k]), pct(m[k], total_links)))
    A('')
    A('- Hand-written aliases are in `manual_aliases.tsv`, each with its justification. "Water = Aqua" did not need '
      'a hand alias: the reference file documents it. "Vitamin E" is linked to Tocopherol because the reference '
      'description of Tocopherol names it.')
    A('- Every synonym taken from the reference that was actually used is listed in `reference_synonyms_used.tsv`. '
      'Every place where run-together names were split is listed in `review_space_splits.tsv`.')
    A('- The abbreviations AHA, BHA, PHA and LHA are never matched automatically. "BHA" is a real ingredient name '
      '(a preservative) but K-beauty texts mostly use it as shorthand for salicylic acid, so it is left for review.')
    A('- **Functions** in `ingredients_master.tsv` are copied from the reference file and exist only for verified '
      'ingredients. Candidates have no function, CAS number or other facts: nothing was filled in from memory. '
      'No benefits or skin-type claims were added anywhere.')
    A('')
    A('## Products: complete, partial, missing')
    A('')
    A('| Status | Products | Share | What it means |')
    A('|---|---:|---:|---|')
    A('| complete | %s | %s | A full list was found, it has at least 5 ingredients, and every name is linked |'
      % (n(st.get('complete', 0)), pct(st.get('complete', 0), P)))
    A('| partial | %s | %s | Some ingredients linked, but names are left over or the text is only a highlights list |'
      % (n(st.get('partial', 0)), pct(st.get('partial', 0), P)))
    A('| missing | %s | %s | No text, or no ingredient could be linked |'
      % (n(st.get('missing', 0)), pct(st.get('missing', 0), P)))
    A('')
    A('- Of the %s complete products, **%s are linked only to verified ingredients**; the other %s also contain at '
      'least one candidate (an inferred ingredient).'
      % (n(st.get('complete', 0)), n(s['complete_all_verified']), n(st.get('complete', 0) - s['complete_all_verified'])))
    A('- Partial: %s have left-over names; %s are short or highlights-only texts; %s have only a "Key Ingredients" '
      'section. (A product can be in more than one group.)'
      % (n(s['partial_with_unmatched']), n(s['partial_short']), n(s['partial_key_only'])))
    A('- **%s partial products would become complete if a person approved the spelling suggestions** for their '
      'left-over names.' % n(s['fixable_by_suggestions']))
    A('- Missing: %s have no ingredient text at all; %s have text that contains no linkable ingredient (marketing '
      'sentences, benefit phrases, patch materials); %s are contact lenses, whose "material / water content" text is not a cosmetic '
      'ingredient list and was skipped on purpose.' % (n(s['missing_no_text']), n(s['missing_no_list']), n(s['missing_lens'])))
    A('- In total %s product-to-ingredient links were made; %s left-over names remain across %s products.'
      % (n(s['links']), n(s['unmatched_mentions']), n(s['products_with_unmatched'])))
    A('')
    A('### Compared with the audit')
    A('')
    A('The audit sorted products into usable / unparseable / missing by whether the text could be split. This step '
      'sorts them by whether the names could be linked, so the groups are not the same thing.')
    A('')
    A('| Audit said | Now complete | Now partial | Now missing |')
    A('|---|---:|---:|---:|')
    labels = (('ok', 'usable list'), ('unparseable', 'unparseable'), ('missing', 'missing'))
    for a, lab in labels:
        A('| %s | %s | %s | %s |' % (lab, *(n(cross.get('%s -> %s' % (a, b), 0)) for b in ('complete', 'partial', 'missing'))))
    up = cross.get('unparseable -> complete', 0) + cross.get('unparseable -> partial', 0)
    A('')
    A('- **%s products the audit called unparseable now have linked ingredients** (%s complete, %s partial). '
      '%s of them are lists written with spaces instead of commas (the Madeca21-style texts), rebuilt by '
      'recognising reference names; %s are short or highlights-only texts. Across all products, %s whole lists '
      'were rebuilt this way.'
      % (n(up), n(cross.get('unparseable -> complete', 0)), n(cross.get('unparseable -> partial', 0)),
         n(s['unparseable_now_linked_space']), n(s['unparseable_now_linked_short']), n(s['lists_recovered'])))
    A('- %s products the audit called usable are now only partial, almost always because some names could not be '
      'linked. %s "usable" products turned out to contain no ingredient at all (benefit phrases only).'
      % (n(cross.get('ok -> partial', 0)), n(cross.get('ok -> missing', 0))))
    A('')
    A('### What was removed or repaired on the way (number of products)')
    A('')
    nice = [
        ('key_ingredients_section_dropped', '"Key Ingredients" section set aside because a full list exists'),
        ('highlight_or_prose_paragraph_dropped', 'Highlights or marketing paragraph next to the real list dropped'),
        ('prose_removed', 'Marketing or usage sentences removed'),
        ('descriptions_removed', '"Name: what it does" reduced to the name'),
        ('multi_list', 'Several lists in one text (shades, set items): union kept in first-seen order, flagged `multi_list`'),
        ('labels_removed', 'Shade or item labels removed'),
        ('sales_restriction_removed', '"Sales restriction: ..." notice removed'),
        ('may_contain_list', '"May contain" wrapper removed, colourants kept'),
        ('gift_note_removed', 'Free-gift note removed'),
        ('space_separated_list_recovered', 'Whole list without commas rebuilt from reference names'),
        ('prose_only_named_ingredients_kept', 'Sentences only: named ingredients kept, sentence fragments dropped'),
        ('low_match_rate', 'Long list where fewer than about 4 in 10 names matched (usually machine translation)'),
    ]
    A('| What | Products |')
    A('|---|---:|')
    for k, d in nice:
        if fl.get(k):
            A('| %s | %s |' % (d, n(fl[k])))
    A('')
    A('Percentages, ppm values, asterisks, trailing full stops and "(nano)" are stripped from names; brackets that '
      'are part of the name are kept in the supplier spelling. Each product row in `product_ingredients.jsonl` '
      'carries its own flags.')
    A('')
    A('## What happened to Water')
    A('')
    A('The reference lists water as AQUA and itself says that "Water" is the same thing. All spellings below now '
      'point to one ingredient (handle `aqua`, shown as "Water"), found in **%s products**. "Eau" is the only part '
      'that needed the hand-written alias.' % n(s['water_products']))
    A('')
    A('| Supplier spelling | Times |')
    A('|---|---:|')
    for sp, c in s['water_spellings'][:20]:
        A('| %s | %s |' % (sp.replace('|', '/').replace('\\', '\\\\'), n(c)))
    if len(s['water_spellings']) > 20:
        A('| ...and %d more spellings | %s |' % (len(s['water_spellings']) - 20,
                                                n(sum(c for _, c in s['water_spellings'][20:]))))
    A('')
    A('Flower waters, sea water, birch sap and similar are separate ingredients and were not merged into Water.')
    A('')
    A('## The 30 most common ingredients after normalisation')
    A('')
    A('Functions are quoted from the reference file (CosIng), not written by the assistant.')
    A('')
    A('| # | Shown as | INCI name (reference) | Class | Products | Functions (CosIng) |')
    A('|---:|---|---|---|---:|---|')
    for i, ((disp, inci, cl, c), h) in enumerate(zip(s['top30'], s['top30_handles']), 1):
        A('| %d | %s | %s | %s | %s | %s |' % (i, disp, inci or '-', cl, n(c),
                                               (s['top30_functions'].get(h) or '-').lower()))
    A('')
    A('## Sanity check')
    A('')
    sc = s.get('spotcheck') or []
    if sc:
        fixed = [r for r in sc if r[1] == 'issue-fixed']
        still = [r for r in sc if r[1] == 'issue-open']
        okc = len(sc) - len(fixed) - len(still)
        brands = len({r[3].lower() for r in sc})
        now = {k: sum(1 for r in sc if r[5] == k) for k in ('complete', 'partial', 'missing')}
        unp = sum(1 for r in sc if r[4] == 'unparseable')
        A('After the script was finished, **%d products from %d different brands** were drawn at random (a fixed '
          'random seed, one product per brand; now %d complete, %d partial, %d missing; %d of them were '
          '"unparseable" in the audit). For each one the raw supplier text was read against the result: first and '
          'last names, order, the number of names against a simple comma count, every left-over name, and what was '
          'removed. Short lists were read in full; for long lists the middle was checked by count, not name by name.'
          % (len(sc), brands, now['complete'], now['partial'], now['missing'], unp))
        A('')
        A('- **%d of %d agreed with the raw text. %d had a problem (%s of the products checked).**'
          % (okc, len(sc), len(fixed) + len(still), pct(len(fixed) + len(still), len(sc))))
        A('- %d of the problems were fixed in the script and the products re-run. %d remain open: these are texts '
          'made of marketing sentences, where an ingredient named in the middle of a sentence was not picked up.'
          % (len(fixed), len(still)))
        A('- Every problem found was a name that should have been linked and was not. **No name linked to the wrong '
          'ingredient was found in this sample.**')
        A('- Before this final sample, several dozen other products were read while the script was being written. '
          'Those readings found and led to fixes for: a highlights line placed above the real list; shade labels '
          'glued to a name; two ingredients run together and swallowed by a colour code in brackets; "BHA" taken '
          'for the preservative; a name lost because a disclaimer sentence followed it without a comma; a "Key '
          'ingredients" heading above what was really the full list.')
        A('- This is a small sample of %s products, checked by the same assistant that wrote the script, not by an '
          'independent person. Expect a few percent of products to still have an entry that is wrong or missing, '
          'mostly in multi-shade products, machine-translated lists and marketing-style texts.' % n(P))
        A('')
        A('| Product | Brand | Audit | Now | Result | Note |')
        A('|---|---|---|---|---|---|')
        for h, res, note, brand, a, b in sc:
            A('| `%s` | %s | %s | %s | %s | %s |' % (h, brand, a, b, res, note))
    else:
        A('No spot-check file was found.')
    A('')
    A('## Biggest remaining problems')
    A('')
    A('1. **Machine-translated lists.** Many texts were translated from Korean by software, giving names such as '
      '"polysolbate 60", "setearyl alcohol" or "synthetic fluorofluorophosphate". They cannot be matched safely. '
      'They are the main reason %s products are partial, and some of them recur often enough to be counted as '
      '"candidates" although they are really misspellings.' % n(s['partial_with_unmatched']))
    A('2. **Common names instead of INCI names.** "Green Tea Extract", "Shea Butter", "Olive Oil", "Red Iron Oxide" '
      'are real things but not reference names, and the reference does not say which INCI entry they stand for. '
      'They are candidates. The most frequent: %s.'
      % ', '.join('%s (%d)' % (a, b) for a, b in s['top_candidates'][:10]))
    A('3. **Korean/Japanese colour names.** %s names such as "red 202" or "yellow 4" (in %s products) have no '
      'entry in the reference and were left unmatched.' % (n(s['colour_names']), n(s['colour_products'])))
    A('4. **Texts that are not ingredient lists.** %s products have text but no linkable ingredient, and %s more '
      'have only a short or highlights text. These need the real list from the supplier or the packaging.'
      % (n(s['missing_no_list']), n(s['partial_short'])))
    A('5. **Multi-shade and set products (%s).** The stored result is the union of all lists. It does not say which '
      'shade or item contains what.' % n(fl.get('multi_list', 0)))
    A('6. **Supplier lists that are themselves incomplete.** Some "complete" products have a text that visibly '
      'starts in the middle of a formula. The script cannot detect that.')
    A('7. **Reference age and status.** The copy of CosIng is unofficial and ends in %s. %s linked ingredients have '
      'something in the reference\'s Restriction column (%s of them mention Annex II). That column is copied into '
      '`ingredients_master.tsv` as-is; it has **not** been interpreted, and an entry there does not by itself mean '
      'a product is non-compliant.' % (s['ref_latest_update'], n(s['restricted_in_use']), n(s['annex_ii_mentions'])))
    A('8. **Things matched literally.** A stray word that happens to be a reference name is linked as written '
      '(for example "Collagen" or "Gold" inside a sentence). %s verified ingredients occur in a single product; '
      'those are the ones most worth a glance.' % n(s['verified_once']))
    A('')
    A('Most frequent left-over names (suggestion in brackets where one exists, not applied):')
    A('')
    for name, c, sug in s['top_unmatched'][:20]:
        A('- "%s" in %s products%s' % (name, n(c), (' (close to %s)' % sug) if sug else ''))
    A('')
    A('## Decisions for the store owner')
    A('')
    A('1. **Approve spelling fixes?** `review_unmatched.tsv` lists %s left-over names with a close reference name. '
      'Approving the correct ones would complete about %s more products. Someone has to look at each: a few '
      'suggestions are wrong.' % (n(s['unmatched_with_suggestion']), n(s['fixable_by_suggestions'])))
    A('2. **What to do with the %s candidates?** Options: create them as "unreviewed" ingredient records, map the '
      'common names to INCI names by hand (for example Shea Butter), or leave them out until reviewed.'
      % n(s['candidate']))
    A('3. **Titanium dioxide: one record or two?** The reference has two entries for the same substance, '
      'TITANIUM DIOXIDE (%s products here) and the colour code CI 77891 (%s products; %s have both). The script '
      'keeps whichever the supplier printed first. Say if they should be shown as one ingredient. The same question '
      'applies to the iron oxides, which appear both as "Iron Oxides (CI 77491)" (linked to the colour code) and as '
      '"Red Iron Oxide" (candidate).' % (n(s['titanium_dioxide_products']), n(s['ci_77891_products']), n(s['both_tio2'])))
    A('4. **Colour names.** Should a table translating "red 202", "yellow 4" and similar to CI numbers be added? It '
      'needs a source you trust; none was invented here.')
    A('5. **Display names.** Handles follow the reference name (`aqua`, `parfum`, `mel`); the display name is the '
      'most common supplier spelling ("Water", "Fragrance", "Honey"). Confirm that is what the storefront should show.')
    A('6. **Multi-shade products.** Is one combined list per product acceptable, or are per-shade lists needed?')
    A('7. **Non-cosmetic products.** Contact lenses (%s), food supplements, patches and K-pop goods: exclude them '
      'from the ingredient database?' % n(s['missing_lens']))
    A('8. **The %s products with no usable list** (%s without any text): ask the supplier, or leave the ingredient '
      'section empty on those pages?' % (n(st.get('missing', 0)), n(s['missing_no_text'])))
    A('9. **Official reference.** If you can download the current CosIng export yourself from the Commission\'s '
      'website, put it in `reference/` and the script can be re-run against it.')
    A('')
    A('## Files in this folder')
    A('')
    A('- `ingredients_master.tsv`: one row per verified or candidate ingredient (%s rows): handle, display name, '
      'INCI name, CAS number, functions, classification, product count, every supplier spelling mapped to it, '
      'source, and the reference\'s restriction column.' % n(s['verified'] + s['candidate']))
    A('- `product_ingredients.jsonl`: one line per product: id, handle, status, ingredient handles in declared '
      'order, unmatched names, flags, and a short hash of the supplier text.')
    A('- `review_unmatched.tsv`: left-over names by frequency with the nearest reference name, if any.')
    A('- `review_space_splits.tsv`: every run-together text that was split into several names.')
    A('- `reference_synonyms_used.tsv`: synonyms and cross-references taken from the reference file.')
    A('- `manual_aliases.tsv`: the hand-written aliases and why.')
    A('- `reference/`: the downloaded reference file and `SOURCE.md` (where it came from).')
    A('- `spotcheck.tsv`: the products checked by hand. `stats.json`: all numbers in this report.')
    A('- `normalize.py`, `report_text.py`: the script. Re-run with `python3 -I normalize.py`; same input, same output.')
    A('')
    return '\n'.join(L)
