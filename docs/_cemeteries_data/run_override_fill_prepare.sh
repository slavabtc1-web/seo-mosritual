#!/usr/bin/env bash
set -euo pipefail

SCRIPT="docs/_cemeteries_data/generate_override_fill_template.py"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi

[[ -f "$SCRIPT" ]] || { echo "ERROR: missing $SCRIPT"; exit 2; }

python3 "$SCRIPT"
echo ""
echo "CSV ready: docs/_cemeteries_data/decisions/override_fill_template.csv"
