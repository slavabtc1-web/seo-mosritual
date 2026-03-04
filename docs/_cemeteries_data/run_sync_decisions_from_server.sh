#!/usr/bin/env bash
# Sync decisions from server (staging → repo). Run from repo root.
# 1) Put server files in docs/_cemeteries_data/sync_from_server/ (see SYNC_DECISIONS_FROM_SERVER.md)
# 2) Run this script
set -euo pipefail

SCRIPT="docs/_cemeteries_data/sync_decisions_from_server.py"
STAGING="docs/_cemeteries_data/sync_from_server"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found"
  exit 2
fi

[[ -d "$STAGING" ]] || { echo "ERROR: staging dir missing: $STAGING"; echo "See SYNC_DECISIONS_FROM_SERVER.md"; exit 2; }
python3 "$SCRIPT"
