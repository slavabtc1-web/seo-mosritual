#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any


BASE_DIR = Path("docs/_cemeteries_data")
DECISIONS_DIR = BASE_DIR / "decisions"
BACKUPS_DIR = BASE_DIR / "backups"
REPORTS_DIR = BASE_DIR / "reports"

CSV_PATH = DECISIONS_DIR / "review_decisions_template_2026-03-03.csv"
EXCEPTIONS_PATH = DECISIONS_DIR / "exceptions_map.json"
SKIP_PATH = DECISIONS_DIR / "skip_list.json"


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ensure_exception_shape(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        data = {}
    by_wp_id = data.get("by_wp_id")
    by_wp_slug = data.get("by_wp_slug")
    data["by_wp_id"] = by_wp_id if isinstance(by_wp_id, dict) else {}
    data["by_wp_slug"] = by_wp_slug if isinstance(by_wp_slug, dict) else {}
    return data


def ensure_skip_shape(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        data = {}
    wp_ids = data.get("wp_ids")
    wp_slugs = data.get("wp_slugs")
    reasons = data.get("reasons")
    data["wp_ids"] = wp_ids if isinstance(wp_ids, list) else []
    data["wp_slugs"] = wp_slugs if isinstance(wp_slugs, list) else []
    data["reasons"] = reasons if isinstance(reasons, dict) else {}
    return data


def main() -> None:
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    backup_dir = BACKUPS_DIR / f"review_decisions_{ts}"
    backup_dir.mkdir(parents=True, exist_ok=True)

    rows = list(csv.DictReader(CSV_PATH.open("r", encoding="utf-8", newline="")))
    exceptions = ensure_exception_shape(read_json(EXCEPTIONS_PATH, {}))
    skip = ensure_skip_shape(read_json(SKIP_PATH, {}))

    write_json(backup_dir / "exceptions_map.before.json", exceptions)
    write_json(backup_dir / "skip_list.before.json", skip)

    apply_rows = []
    skip_rows = []
    hold_rows = []
    invalid_rows = []

    for row in rows:
        wp_id = str(row.get("wp_id") or "").strip()
        wp_slug = str(row.get("wp_slug") or "").strip()
        decision = str(row.get("decision") or "").strip()
        chosen_dataset_id = str(row.get("chosen_dataset_id") or "").strip()

        if decision == "apply_exception":
            if not wp_id.isdigit() or not chosen_dataset_id:
                invalid_rows.append(
                    {
                        "wp_id": wp_id,
                        "wp_slug": wp_slug,
                        "decision": decision,
                        "reason": "invalid_apply_exception_row",
                    }
                )
                continue
            exceptions["by_wp_id"][wp_id] = chosen_dataset_id
            exceptions["by_wp_slug"][wp_slug] = chosen_dataset_id
            apply_rows.append({"wp_id": int(wp_id), "wp_slug": wp_slug, "dataset_id": chosen_dataset_id})
        elif decision == "skip":
            if not wp_id.isdigit():
                invalid_rows.append(
                    {"wp_id": wp_id, "wp_slug": wp_slug, "decision": decision, "reason": "invalid_skip_row"}
                )
                continue
            skip_rows.append({"wp_id": int(wp_id), "wp_slug": wp_slug})
            if int(wp_id) not in skip["wp_ids"]:
                skip["wp_ids"].append(int(wp_id))
            if wp_slug and wp_slug not in skip["wp_slugs"]:
                skip["wp_slugs"].append(wp_slug)
            skip["reasons"][wp_id] = "review_decisions_wave3_skip"
            if wp_slug:
                skip["reasons"][wp_slug] = "review_decisions_wave3_skip"
        else:
            hold_rows.append({"wp_id": wp_id, "wp_slug": wp_slug, "decision": decision or "hold"})

    skip["wp_ids"] = sorted(set(int(x) for x in skip["wp_ids"]))
    skip["wp_slugs"] = sorted(set(str(x) for x in skip["wp_slugs"]))

    write_json(EXCEPTIONS_PATH, exceptions)
    write_json(SKIP_PATH, skip)

    report = {
        "timestamp": ts,
        "csv_path": str(CSV_PATH),
        "backup_dir": str(backup_dir),
        "counts": {
            "total_rows": len(rows),
            "apply_exception": len(apply_rows),
            "skip": len(skip_rows),
            "hold_or_other": len(hold_rows),
            "invalid_rows": len(invalid_rows),
        },
        "apply_rows": apply_rows,
        "skip_rows": skip_rows,
        "hold_rows": hold_rows,
        "invalid_rows": invalid_rows,
        "written_files": [str(EXCEPTIONS_PATH), str(SKIP_PATH)],
    }
    report_path = REPORTS_DIR / f"apply_review_decisions_report_{ts}.json"
    write_json(report_path, report)

    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    print(str(report_path))


if __name__ == "__main__":
    main()
