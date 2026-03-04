#!/usr/bin/env bash
set -euo pipefail

SCRIPT="docs/_cemeteries_data/map_dataset_id_dry_run_v2.py"
DATASET="out/cemeteries_dataset.json"
REPORT_DIR="docs/_cemeteries_data/reports"

if ! command -v wp >/dev/null 2>&1; then
  echo "ERROR: wp-cli not found"
  exit 2
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi

if [[ ! -f "$DATASET" ]]; then
  echo "ERROR: missing $DATASET"
  exit 2
fi

if [[ ! -f "$SCRIPT" ]]; then
  echo "ERROR: missing $SCRIPT"
  exit 2
fi

mkdir -p "$REPORT_DIR"

echo "Running v2 dry-run mapping..."
python3 "$SCRIPT"
echo
echo "Top-20 unmatched_v2:"
sed -n '1,21p' "$REPORT_DIR/unmatched_v2.csv" || true
echo
echo "Top-20 excluded_v2:"
sed -n '1,21p' "$REPORT_DIR/excluded_v2.csv" || true
