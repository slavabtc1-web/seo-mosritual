#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(pwd)"
REPORT_DIR="docs/_cemeteries_data/reports"
SCRIPT="docs/_cemeteries_data/map_dataset_id_dry_run.py"
DATASET="out/cemeteries_dataset.json"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi

if ! command -v wp >/dev/null 2>&1; then
  echo "ERROR: wp-cli not found"
  exit 2
fi

if [[ ! -f "$DATASET" ]]; then
  echo "ERROR: dataset missing at $DATASET"
  exit 2
fi

if [[ ! -f "$SCRIPT" ]]; then
  echo "ERROR: script missing at $SCRIPT"
  exit 2
fi

mkdir -p "$REPORT_DIR"

echo "Running from: $ROOT_DIR"
echo "Dataset: $DATASET"
echo "Script:  $SCRIPT"
echo

python3 "$SCRIPT"

echo
echo "Artifacts:"
echo " - $REPORT_DIR/map_dry_run.json"
echo " - $REPORT_DIR/unmatched.csv"
echo " - $REPORT_DIR/duplicates.csv"
