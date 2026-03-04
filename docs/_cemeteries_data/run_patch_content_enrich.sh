#!/usr/bin/env bash
# 1) Dry-run patch content enrichment (report only).
# 2) If OK, run with --apply to update dataset_patch.json (with backup).
set -euo pipefail

SCRIPT="docs/_cemeteries_data/enrich_patch_from_wp_content.py"
PATCH="docs/_cemeteries_data/decisions/dataset_patch.json"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi

[[ -f "$SCRIPT" ]] || { echo "ERROR: missing $SCRIPT"; exit 2; }
[[ -f "$PATCH" ]] || { echo "ERROR: missing $PATCH"; exit 2; }

if [[ "${1:-}" == "--apply" ]] || [[ "${1:-}" == "apply" ]]; then
  echo "=== Apply (backup + write patch) ==="
  python3 "$SCRIPT" --apply
  echo ""
  echo "Done. Next: run_merge_preview.sh and check 5 URLs with ?tdebug=1"
else
  echo "=== Dry-run ==="
  python3 "$SCRIPT"
  echo ""
  echo "If the report looks good, run: $0 --apply"
  echo "Then: run_merge_preview.sh and check 5 URLs with ?tdebug=1"
fi
