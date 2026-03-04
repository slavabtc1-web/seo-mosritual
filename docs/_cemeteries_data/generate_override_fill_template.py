#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path


PATCH_PATH = Path("docs/_cemeteries_data/decisions/dataset_patch.json")
OUT_CSV = Path("docs/_cemeteries_data/decisions/override_fill_template.csv")

FIELDS = [
    "patch_id",
    "wp_id",
    "wp_slug",
    "wp_title",
    "name",
    "address",
    "city",
    "region",
    "lat",
    "lon",
    "workTime",
    "contacts",
    "note",
]


def _wp_field(wp_id: int, field: str) -> str:
    """
    Best-effort wp-cli read.
    Returns empty string if wp is unavailable or the command fails.
    """
    try:
        out = subprocess.run(
            ["wp", "post", "get", str(wp_id), f"--field={field}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        if out.returncode != 0:
            return ""
        return (out.stdout or "").strip()
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return ""


def _to_csv_val(v) -> str:
    if v is None:
        return ""
    s = str(v).strip()
    return "" if s.lower() == "null" else s


def main() -> None:
    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    if not isinstance(patch, list):
        raise SystemExit("dataset_patch.json must be a JSON array")

    rows = []
    for row in patch:
        if not isinstance(row, dict):
            continue
        rid = str(row.get("id") or "")
        if not rid.startswith("override-wp-"):
            continue
        wp_tail = rid.replace("override-wp-", "").strip()
        if not wp_tail.isdigit():
            continue
        wp_id = int(wp_tail)

        wp_slug = _wp_field(wp_id, "post_name")
        wp_title = _wp_field(wp_id, "post_title")

        name = _to_csv_val(row.get("name")) or wp_title

        rows.append(
            {
                "patch_id": rid,
                "wp_id": str(wp_id),
                "wp_slug": wp_slug,
                "wp_title": wp_title,
                "name": name,
                "address": _to_csv_val(row.get("address")),
                "city": _to_csv_val(row.get("city")),
                "region": _to_csv_val(row.get("region")),
                "lat": _to_csv_val(row.get("lat")),
                "lon": _to_csv_val(row.get("lon")),
                "workTime": _to_csv_val(row.get("workTime")),
                "contacts": _to_csv_val(row.get("contacts")),
                "note": _to_csv_val(row.get("note")),
            }
        )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print(json.dumps({"written": str(OUT_CSV), "rows": len(rows)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

