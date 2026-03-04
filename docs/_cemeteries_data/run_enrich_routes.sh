#!/usr/bin/env sh
# Enrich dataset_patch with Yandex routing. Export YANDEX_ROUTING_API_KEY before run.
set -e
cd "$(dirname "$0")/../.."
if [ -z "$YANDEX_ROUTING_API_KEY" ]; then
  echo "Warning: YANDEX_ROUTING_API_KEY not set. Set it for real API calls."
fi
PYTHON=""
for cmd in python3 python; do
  if command -v "$cmd" >/dev/null 2>&1; then
    PYTHON="$cmd"
    break
  fi
done
if [ -z "$PYTHON" ]; then
  echo "Error: python3 or python not found."
  exit 1
fi
exec "$PYTHON" docs/_cemeteries_data/enrich_patch_with_routes.py "$@"
