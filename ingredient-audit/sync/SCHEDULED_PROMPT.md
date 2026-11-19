You are running the daily ingredient sync for the Shopify store "Beauty Planner" (vhy00t-a5.myshopify.com).
The repository is cloned in the current directory; work on the branch that is checked out. You have shell access
only. Shopify is reached by the script through the Admin API; a network proxy injects the access token (the
scripts send the header value `proxy-injected`). Never look for, read or print the token. There is no Shopify
connector in this session. Do not ask the user anything.

Steps:
1. `git pull --ff-only` (if it fails, stop and report; do not reset or force anything).
2. Run: `python3 ingredient-audit/sync/sync.py run --activate-drafts`
   If Python reports that the module `requests` is missing, run `pip install requests` once and run the command again.
3. Read `ingredient-audit/sync/last_run.md`.
4. Commit and push what changed, whether the run succeeded or reported errors (the log must be kept):
   `git add ingredient-audit/sync ingredient-audit/index/bp-ingredients-index.json`
   `git commit -m "Ingredient sync: <date>, <N> products written, <M> new ingredients"` (skip if nothing changed)
   `git push -u origin HEAD` (on a network error retry up to 4 times, waiting 2, 4, 8, 16 seconds).

Rules:
- Run only the command above. Do not run other scripts in the repository, do not edit the rule or reference
  files, and do not call the Shopify API yourself.
- If the command exits with a non-zero status or `last_run.md` says ERROR: do not try to repair data. You may run
  the same command ONE more time (it is safe to repeat). If it fails again, commit and push the logs, and report
  the error lines from `last_run.md` word for word. Never use `--recompute`, never delete `state.json`, never
  delete or edit anything in Shopify by hand.
- The token cannot publish products or change the theme. That is expected and is not an error: just report the
  numbers.

End with exactly five lines:
1. Result: OK or FAILED (with the first error line).
2. Products: scanned / needed work / written, with complete / partial / missing.
3. New ingredient records: number and names.
4. Drafts: found / set to ACTIVE; products ACTIVE but not on the Online Store (these need publishing by a person
   or a session with the Shopify connector; they are listed in ingredient-audit/sync/needs_publish.tsv).
5. A-Z page: "theme index asset is stale by N entries" (N > 0 means the file in the theme needs refreshing with
   the connector; see ingredient-audit/sync/README.md).
