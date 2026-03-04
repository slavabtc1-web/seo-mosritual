from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from config import BACKUPS_DIR


def create_backup(slug: str, payload: dict[str, Any], score_before: int) -> Path:
    day = datetime.now().strftime("%Y-%m-%d")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    target_dir = BACKUPS_DIR / day
    target_dir.mkdir(parents=True, exist_ok=True)
    out_file = target_dir / f"{slug}_backup_{ts}.json"
    wrapped = {
        "slug": slug,
        "timestamp": ts,
        "score_before": score_before,
        "payload": payload,
    }
    out_file.write_text(json.dumps(wrapped, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_file


def restore_backup(slug: str, date_value: str) -> dict[str, Any]:
    target_dir = BACKUPS_DIR / date_value
    if not target_dir.exists():
        raise FileNotFoundError(f"Backup date folder not found: {target_dir}")
    files = sorted(target_dir.glob(f"{slug}_backup_*.json"))
    if not files:
        raise FileNotFoundError(f"No backup files for slug={slug} date={date_value}")
    latest = files[-1]
    return json.loads(latest.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Restore cemetery backup")
    parser.add_argument("--page", required=True, help="Slug to restore")
    parser.add_argument("--date", required=True, help="Date folder YYYY-MM-DD")
    args = parser.parse_args()
    data = restore_backup(args.page, args.date)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
