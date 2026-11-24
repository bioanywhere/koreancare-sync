#!/usr/bin/env bash
# Nightly refresh of the subscription data, run after the ingredient / routine / filter sync:
#   sizes (pack.*) -> refill estimates (refill.*) -> tags bp-refill and bp-subscribe (collection "Subscribe & save").
# Every step compares with what Shopify holds and writes only the difference; it stops at the first failure.
# Prints one SUMMARY line per step. Usage: bash subscriptions/nightly.sh
set -euo pipefail
cd "$(dirname "$0")/.."
log=$(mktemp)
run() { echo "--- $*"; "$@" 2>&1 | grep -v -e THROTTLED -e 'transport error' | tee -a "$log"; }

run python3 pack/export_catalog.py
run python3 pack/audit_pack.py
run python3 pack/apply_pack.py --write
run python3 pack/export_catalog.py            # read back, so the refill step sees the new sizes
run python3 refill/estimate.py --write
run python3 refill/tag_eligible.py --write
run python3 subscriptions/tag_subscribable.py --write

echo
echo "SUMMARY sizes:        $(grep -m1 '"variant_status"' -A4 "$log" | tr -d '\n ' | cut -c1-120)"
echo "SUMMARY no size yet:  $(python3 -c "import json;print(json.load(open('pack/data/report.json'))['variant_status'].get('unknown',0))") variants (new products the listing gives no size for need a research run: pack/research/BRIEF.md)"
echo "SUMMARY refill:       $(grep -m1 'with an estimate' "$log")"
echo "SUMMARY written:      $(grep 'metafields to set' "$log" | tr '\n' ';')"
echo "SUMMARY tags:         $(grep -e '^eligible products' -e '^products with a subscription plan' "$log" | tr '\n' ';')"
if grep -q -e '^ERROR' -e 'batches with errors: [1-9]' "$log"; then echo "SUMMARY errors: yes, see the lines starting with ERROR above"; exit 1; fi
echo "SUMMARY errors: none"
