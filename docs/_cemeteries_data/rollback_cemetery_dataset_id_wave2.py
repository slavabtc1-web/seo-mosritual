#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


DATE = "2026-03-03"
REPORT_PATH = Path(f"docs/_cemeteries_data/reports/rollback_wave2_report_{DATE}.json")


def wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(
            "Usage: python3 docs/_cemeteries_data/rollback_cemetery_dataset_id_wave2.py <backup_json_path>"
        )
    backup_path = Path(sys.argv[1])
    if not backup_path.exists():
        raise SystemExit(f"Backup not found: {backup_path}")

    data = json.loads(backup_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("Backup file must be object")

    success = 0
    failed_items = []
    for wp_id, old_value in data.items():
        wp_id_s = str(wp_id)
        try:
            if old_value is None or str(old_value) == "":
                wp_text(["post", "meta", "delete", wp_id_s, "cemetery_dataset_id"])
            else:
                wp_text(["post", "meta", "update", wp_id_s, "cemetery_dataset_id", str(old_value)])
            success += 1
        except subprocess.CalledProcessError as e:
            failed_items.append({"wp_id": wp_id_s, "old_value": old_value, "error": str(e)})

    report = {
        "date": DATE,
        "backup_path": str(backup_path),
        "total": len(data),
        "success": success,
        "failed": len(failed_items),
        "failed_items": failed_items,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"total": len(data), "success": success, "failed": len(failed_items)}, ensure_ascii=False, indent=2))
    print(str(REPORT_PATH))


if __name__ == "__main__":
    main()
