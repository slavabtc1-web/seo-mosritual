#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path


DATE = "2026-03-03"
DECISIONS_DIR = Path("docs/_cemeteries_data/decisions")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")

PATCH_PATH = DECISIONS_DIR / "dataset_patch.json"
PROPOSALS_PATH = DECISIONS_DIR / f"patch_proposals_{DATE}.json"
BACKUP_PATH = DECISIONS_DIR / f"dataset_patch.json.bak_{DATE}_before_proposals_merge"
REPORT_PATH = REPORTS_DIR / f"patch_merge_report_{DATE}.json"


def load_array(path: Path) -> list:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # Graceful fallback if accidentally stored as object.
        return [data]
    return []


def main() -> None:
    DECISIONS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    current = load_array(PATCH_PATH)
    proposals = load_array(PROPOSALS_PATH)

    if PATCH_PATH.exists():
        shutil.copy2(PATCH_PATH, BACKUP_PATH)

    by_id = {}
    for row in current:
        rid = str(row.get("id")) if isinstance(row, dict) else ""
        if rid:
            by_id[rid] = row

    before_count = len(current)
    added_ids = []
    conflict_ids = []

    for row in proposals:
        if not isinstance(row, dict):
            continue
        rid = str(row.get("id") or "")
        if rid == "":
            continue
        if rid in by_id:
            conflict_ids.append(rid)
            continue
        by_id[rid] = row
        added_ids.append(rid)

    # Preserve original order + append new ids in proposal order.
    seen = set()
    merged = []
    for row in current:
        if not isinstance(row, dict):
            continue
        rid = str(row.get("id") or "")
        if rid and rid in by_id and rid not in seen:
            merged.append(by_id[rid])
            seen.add(rid)
    for rid in added_ids:
        if rid in by_id and rid not in seen:
            merged.append(by_id[rid])
            seen.add(rid)

    PATCH_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "before_count": before_count,
        "added_count": len(added_ids),
        "conflict_count": len(conflict_ids),
        "after_count": len(merged),
        "added_ids": added_ids,
        "conflict_ids": conflict_ids,
        "backup_path": str(BACKUP_PATH),
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
