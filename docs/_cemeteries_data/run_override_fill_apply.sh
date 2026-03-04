#!/usr/bin/env bash
set -euo pipefail

CSV="${1:-docs/_cemeteries_data/decisions/override_fill_template.csv}"
VALIDATE="docs/_cemeteries_data/validate_override_fill_csv.py"
APPLY="docs/_cemeteries_data/apply_override_fill_csv_to_patch.py"
MERGE="docs/_cemeteries_data/run_merge_preview.sh"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi

[[ -f "$VALIDATE" ]] || { echo "ERROR: missing $VALIDATE"; exit 2; }
[[ -f "$APPLY" ]] || { echo "ERROR: missing $APPLY"; exit 2; }
[[ -f "$MERGE" ]] || { echo "ERROR: missing $MERGE"; exit 2; }
[[ -f "$CSV" ]] || { echo "ERROR: missing CSV $CSV"; exit 2; }

echo "== Validate CSV =="
python3 "$VALIDATE" --csv "$CSV"

echo ""
echo "== Apply CSV to patch (backup + write) =="
python3 "$APPLY" --csv "$CSV"

echo ""
echo "== Merge preview (out/cemeteries_dataset_merged.json) =="
bash "$MERGE"

echo ""
echo "Next: check 5 override URLs with ?tdebug=1 (address/geo should appear if filled)."
