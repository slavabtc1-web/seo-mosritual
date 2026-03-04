#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path


BASE_PATH = Path("out/cemeteries_dataset.json")
PATCH_PATH = Path("docs/_cemeteries_data/decisions/dataset_patch.json")
MERGED_PATH = Path("out/cemeteries_dataset_merged.json")
REPORT_PATH = Path("docs/_cemeteries_data/reports/dataset_merge_report.json")


def main() -> None:
    base = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    if not isinstance(base, list):
        raise ValueError("Base dataset must be a JSON array")
    if not isinstance(patch, list):
        raise ValueError("Patch dataset must be a JSON array")

    base_by_id = {}
    base_order = []
    for row in base:
        key = str(row.get("id"))
        base_by_id[key] = row
        base_order.append(key)

    overwritten_ids = []
    added_ids = []

    for row in patch:
        key = str(row.get("id"))
        if key in base_by_id:
            overwritten_ids.append(key)
        else:
            added_ids.append(key)
            base_order.append(key)
        base_by_id[key] = row

    merged = [base_by_id[k] for k in base_order]

    MERGED_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    MERGED_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "base_count": len(base),
        "patch_count": len(patch),
        "merged_count": len(merged),
        "overwritten_ids": overwritten_ids,
        "added_ids": added_ids,
        "merged_path": str(MERGED_PATH),
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
