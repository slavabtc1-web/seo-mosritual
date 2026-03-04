#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path


DATE = "2026-03-03"
DECISIONS_DIR = Path("docs/_cemeteries_data/decisions")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")

TRIAGE_PATH = REPORTS_DIR / f"unresolved_triage_{DATE}.json"
EXCEPTIONS_PATH = DECISIONS_DIR / "exceptions_map.json"
BACKUP_PATH = DECISIONS_DIR / f"exceptions_map.json.bak_{DATE}_before_missing_overrides"
REPORT_PATH = REPORTS_DIR / f"exceptions_extend_missing_report_{DATE}.json"


def main() -> None:
    DECISIONS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    triage = json.loads(TRIAGE_PATH.read_text(encoding="utf-8"))
    exceptions = json.loads(EXCEPTIONS_PATH.read_text(encoding="utf-8"))
    if not isinstance(exceptions, dict):
        exceptions = {}
    by_id = exceptions.get("by_wp_id")
    by_slug = exceptions.get("by_wp_slug")
    if not isinstance(by_id, dict):
        by_id = {}
    if not isinstance(by_slug, dict):
        by_slug = {}

    shutil.copy2(EXCEPTIONS_PATH, BACKUP_PATH)

    added_wp_ids = []
    conflicts = []

    items = triage.get("items", [])
    for row in items:
        if not isinstance(row, dict):
            continue
        if row.get("category") != "missing_in_dataset":
            continue
        wp_id = int(row.get("wp_id"))
        slug = str(row.get("slug") or "")
        ds_id = f"override-wp-{wp_id}"

        id_key = str(wp_id)
        if id_key in by_id and str(by_id[id_key]) != ds_id:
            conflicts.append(
                {"key": f"by_wp_id:{id_key}", "existing": by_id[id_key], "proposed": ds_id}
            )
        elif id_key not in by_id:
            by_id[id_key] = ds_id
            added_wp_ids.append(wp_id)

        if slug:
            if slug in by_slug and str(by_slug[slug]) != ds_id:
                conflicts.append(
                    {"key": f"by_wp_slug:{slug}", "existing": by_slug[slug], "proposed": ds_id}
                )
            elif slug not in by_slug:
                by_slug[slug] = ds_id

    out = {"by_wp_id": by_id, "by_wp_slug": by_slug}
    EXCEPTIONS_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "added_count": len(added_wp_ids),
        "conflict_count": len(conflicts),
        "added_wp_ids": added_wp_ids,
        "conflicts": conflicts,
        "backup_path": str(BACKUP_PATH),
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
