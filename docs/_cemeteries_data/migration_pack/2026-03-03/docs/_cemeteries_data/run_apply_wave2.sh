#!/usr/bin/env bash
set -euo pipefail

SCRIPT="docs/_cemeteries_data/apply_cemetery_dataset_id_wave2_missing.py"
REQ=(
  "docs/_cemeteries_data/decisions/exceptions_map.json"
  "docs/_cemeteries_data/reports/unresolved_triage_2026-03-03.json"
)

command -v wp >/dev/null 2>&1 || { echo "ERROR: wp-cli not found"; exit 2; }
command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 not found"; exit 2; }
[[ -f "$SCRIPT" ]] || { echo "ERROR: missing $SCRIPT"; exit 2; }
for f in "${REQ[@]}"; do
  [[ -f "$f" ]] || { echo "ERROR: missing $f"; exit 2; }
done

python3 "$SCRIPT"
