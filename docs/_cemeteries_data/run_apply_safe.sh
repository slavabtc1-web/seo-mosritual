#!/usr/bin/env bash
set -euo pipefail

SCRIPT="docs/_cemeteries_data/apply_cemetery_dataset_id_safe.py"
REQUIRED=(
  "docs/_cemeteries_data/decisions/exceptions_map.json"
  "docs/_cemeteries_data/decisions/skip_list.json"
  "docs/_cemeteries_data/reports/map_dry_run_v2.json"
  "docs/_cemeteries_data/reports/duplicates_v2.csv"
)

if ! command -v wp >/dev/null 2>&1; then
  echo "ERROR: wp-cli not found"
  exit 2
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi
[[ -f "$SCRIPT" ]] || { echo "ERROR: missing $SCRIPT"; exit 2; }

for f in "${REQUIRED[@]}"; do
  [[ -f "$f" ]] || { echo "ERROR: missing $f"; exit 2; }
done

python3 "$SCRIPT"
