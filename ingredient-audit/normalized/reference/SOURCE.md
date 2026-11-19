# Reference file: provenance

File: `COSING_Ingredients-Fragrance_Inventory_v2.csv` (6,261,077 bytes)
SHA-256: `e414d9b336ee8117b0853991d9d75f8b0075372512b3550255a962b959acf02f`
Retrieved: 2026-11-19

Downloaded from (public mirror on Hugging Face, dataset `nad949/CosIng`, revision
`2978cd39d1856dc05b286b138c46fe65fd85ef6d`, uploaded 2025-03-10):

    https://huggingface.co/datasets/nad949/CosIng/resolve/main/COSING_Ingredients-Fragrance%20Inventory_v2.csv

What it is: a copy of the European Commission's CosIng "Ingredients and Fragrance inventory" export
(the file name is the Commission's own export name). Columns: COSING Ref No, INCI name, INN name,
Ph. Eur. Name, CAS No, EC No, Chem/IUPAC Name / Description, Restriction, Function, Update Date.
30,080 rows. The newest "Update Date" inside the file is 2023-06-13, so entries added to CosIng after
mid-2023 are not in it.

Why a mirror: the official source was tried first on 2026-11-19.
- `https://ec.europa.eu/growth/tools-databases/cosing/pdf/COSING_Ingredients-Fragrance%20Inventory_v2.csv`
  (the former official download address) now returns the CosIng web application page, not the file.
- `https://api.tech.ec.europa.eu/cosing20/1.0/api/cosmetics/search` (the web application's data service)
  answers 401: it needs an access key. No attempt was made to obtain or reuse one.
- `https://data.europa.eu` search found no CosIng inventory dataset.
- GitHub repositories that mirror CosIng (e.g. `biobricks-ai/cosing-kg`) were not readable from this
  session (GitHub access is limited to the project repository), so they were skipped.

Caveats: this is an unofficial copy. It was not checked against the live CosIng database. The same file
(identical size) is published by three other Hugging Face accounts, which is weak corroboration only.
The file is used as data only (read with a CSV parser); nothing from it is executed.
The four annex spreadsheets in the same mirror (Annex II to V) were not downloaded; the inventory's own
"Restriction" column (annex/entry numbers) is carried into `ingredients_master.tsv`.
