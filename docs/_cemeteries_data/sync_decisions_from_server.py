#!/usr/bin/env python3
"""
Sync decisions/patch from server into repo (source of truth = server).
Expects server files to be placed in docs/_cemeteries_data/sync_from_server/
(mirror layout: decisions/, out/, and .md at top level).
Creates .bak_sync_<date> for existing local files, then overwrites.
No DB changes.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
STAGING = REPO_ROOT / "docs/_cemeteries_data/sync_from_server"
DATE = datetime.now().strftime("%Y-%m-%d")
BAK_SUFFIX = f".bak_sync_{DATE}"

# (path inside sync_from_server, path in repo relative to REPO_ROOT)
SYNC_PAIRS = [
    ("decisions/dataset_patch.json", "docs/_cemeteries_data/decisions/dataset_patch.json"),
    ("decisions/exceptions_map.json", "docs/_cemeteries_data/decisions/exceptions_map.json"),
    ("decisions/skip_list.json", "docs/_cemeteries_data/decisions/skip_list.json"),
    ("DONE_READY_FOR_INDEX.md", "docs/_cemeteries_data/DONE_READY_FOR_INDEX.md"),
    ("CONTEXT.md", "docs/_cemeteries_data/CONTEXT.md"),
    ("out/cemeteries_dataset_merged.json", "out/cemeteries_dataset_merged.json"),
]


def main() -> None:
    staging_base = STAGING
    if not staging_base.exists():
        print(f"Staging dir missing: {staging_base}")
        print("Create it and put server files there (see SYNC_DECISIONS_FROM_SERVER.md).")
        raise SystemExit(1)

    summary = []
    for rel_src, rel_dst in SYNC_PAIRS:
        src = staging_base / rel_src
        dst = REPO_ROOT / rel_dst
        if not src.exists():
            summary.append({"file": rel_dst, "action": "skip", "reason": "not_in_staging"})
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            bak = Path(str(dst) + BAK_SUFFIX)
            shutil.copy2(dst, bak)
            summary.append({"file": rel_dst, "action": "backup", "backup": str(bak)})
        shutil.copy2(src, dst)
        summary.append({"file": rel_dst, "action": "applied"})

    # Diff summary
    report = []
    if (REPO_ROOT / "docs/_cemeteries_data/decisions/dataset_patch.json").exists():
        try:
            patch = json.loads((REPO_ROOT / "docs/_cemeteries_data/decisions/dataset_patch.json").read_text(encoding="utf-8"))
            n = len(patch) if isinstance(patch, list) else 0
            override = sum(1 for r in (patch if isinstance(patch, list) else []) if isinstance(r, dict) and str(r.get("id", "")).startswith("override-wp-"))
            report.append(f"dataset_patch.json: length={n}, override-wp-*={override}")
        except Exception as e:
            report.append(f"dataset_patch.json: read error {e}")
    if (REPO_ROOT / "docs/_cemeteries_data/decisions/exceptions_map.json").exists():
        try:
            m = json.loads((REPO_ROOT / "docs/_cemeteries_data/decisions/exceptions_map.json").read_text(encoding="utf-8"))
            by_id = len(m.get("by_wp_id") or {})
            by_slug = len(m.get("by_wp_slug") or {})
            report.append(f"exceptions_map.json: by_wp_id={by_id}, by_wp_slug={by_slug}")
        except Exception as e:
            report.append(f"exceptions_map.json: read error {e}")
    if (REPO_ROOT / "out/cemeteries_dataset_merged.json").exists():
        try:
            merged = json.loads((REPO_ROOT / "out/cemeteries_dataset_merged.json").read_text(encoding="utf-8"))
            report.append(f"cemeteries_dataset_merged.json: length={len(merged) if isinstance(merged, list) else 0}")
        except Exception as e:
            report.append(f"cemeteries_dataset_merged.json: read error {e}")

    print("Sync summary:")
    for s in summary:
        print(f"  {s}")
    print("Counts after sync:")
    for r in report:
        print(f"  {r}")


if __name__ == "__main__":
    main()
