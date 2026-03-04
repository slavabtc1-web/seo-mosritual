#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path


REPORTS_DIR = Path("docs/_cemeteries_data/reports")


def wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 docs/_cemeteries_data/rollback_cemetery_dataset_id.py <backup_json_path>")

    backup_path = Path(sys.argv[1])
    if not backup_path.exists():
        raise SystemExit(f"Backup file not found: {backup_path}")

    backup = json.loads(backup_path.read_text(encoding="utf-8"))
    if not isinstance(backup, dict):
        raise SystemExit("Backup file must be a JSON object")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    date = datetime.now().strftime("%Y-%m-%d")
    report_path = REPORTS_DIR / f"rollback_report_{date}.json"

    success = 0
    failed = []
    for wp_id_s, old_value in backup.items():
        wp_id = str(wp_id_s)
        try:
            if old_value is None or str(old_value) == "":
                wp_text(["post", "meta", "delete", wp_id, "cemetery_dataset_id"])
            else:
                wp_text(["post", "meta", "update", wp_id, "cemetery_dataset_id", str(old_value)])
            success += 1
        except subprocess.CalledProcessError as e:
            failed.append({"wp_id": wp_id, "old_value": old_value, "error": str(e)})

    report = {
        "date": date,
        "backup_file": str(backup_path),
        "total": len(backup),
        "success": success,
        "failed": len(failed),
        "failed_items": failed,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"total": len(backup), "success": success, "failed": len(failed)}, ensure_ascii=False, indent=2))
    print(str(report_path))


if __name__ == "__main__":
    main()
