#!/usr/bin/env bash
set -euo pipefail

BASE="out/cemeteries_dataset.json"
PATCH="docs/_cemeteries_data/decisions/dataset_patch.json"
SCRIPT="docs/_cemeteries_data/merge_dataset_with_patch.py"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi

[[ -f "$BASE" ]] || { echo "ERROR: missing $BASE"; exit 2; }
[[ -f "$PATCH" ]] || { echo "ERROR: missing $PATCH"; exit 2; }
[[ -f "$SCRIPT" ]] || { echo "ERROR: missing $SCRIPT"; exit 2; }

python3 "$SCRIPT"
