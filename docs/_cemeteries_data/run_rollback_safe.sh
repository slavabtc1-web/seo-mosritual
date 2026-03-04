#!/usr/bin/env bash
set -euo pipefail

SCRIPT="docs/_cemeteries_data/rollback_cemetery_dataset_id.py"

if [[ $# -lt 1 ]]; then
  echo "Usage: ./docs/_cemeteries_data/run_rollback_safe.sh <backup_json_path>"
  exit 2
fi

if ! command -v wp >/dev/null 2>&1; then
  echo "ERROR: wp-cli not found"
  exit 2
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi
[[ -f "$SCRIPT" ]] || { echo "ERROR: missing $SCRIPT"; exit 2; }

python3 "$SCRIPT" "$1"
