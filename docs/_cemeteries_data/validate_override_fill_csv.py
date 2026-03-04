#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


DEFAULT_CSV = Path("docs/_cemeteries_data/decisions/override_fill_template.csv")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")


@dataclass
class Issue:
    level: str  # "error" | "warn"
    row_num: int
    patch_id: str
    field: str
    message: str


def normalize_float(s: str) -> float | None:
    s = (s or "").strip().replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def normalize_phone(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return ""
    digits = re.sub(r"\D", "", s)
    if len(digits) == 11:
        if digits[0] == "8":
            digits = "7" + digits[1:]
        if digits[0] == "7":
            return f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"
    # fallback: keep only digits (and leading + if present)
    return digits


def read_rows(csv_path: Path) -> list[dict[str, str]]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        rows: list[dict[str, str]] = []
        for row in r:
            rows.append({k: (v or "").strip() for k, v in row.items()})
        return rows


def validate_rows(rows: list[dict[str, str]]) -> tuple[list[Issue], dict]:
    issues: list[Issue] = []
    ok_count = 0
    warn_count = 0
    error_count = 0

    for idx, row in enumerate(rows, start=2):  # header is line 1
        patch_id = (row.get("patch_id") or "").strip()
        name = (row.get("name") or "").strip()

        if not patch_id:
            issues.append(Issue("error", idx, "", "patch_id", "missing patch_id"))
        elif not patch_id.startswith("override-wp-"):
            issues.append(Issue("warn", idx, patch_id, "patch_id", "patch_id does not start with override-wp-"))

        if not name:
            issues.append(Issue("error", idx, patch_id, "name", "name is empty"))

        address = (row.get("address") or "").strip()
        if address and len(address) < 8:
            issues.append(Issue("warn", idx, patch_id, "address", "address looks too short (<8 chars)"))

        lat_s = (row.get("lat") or "").strip()
        lon_s = (row.get("lon") or "").strip()
        if lat_s:
            lat = normalize_float(lat_s)
            if lat is None:
                issues.append(Issue("error", idx, patch_id, "lat", "lat is not a number"))
            elif not (-90.0 <= lat <= 90.0):
                issues.append(Issue("error", idx, patch_id, "lat", "lat out of range (-90..90)"))
        if lon_s:
            lon = normalize_float(lon_s)
            if lon is None:
                issues.append(Issue("error", idx, patch_id, "lon", "lon is not a number"))
            elif not (-180.0 <= lon <= 180.0):
                issues.append(Issue("error", idx, patch_id, "lon", "lon out of range (-180..180)"))

        if (lat_s and not lon_s) or (lon_s and not lat_s):
            issues.append(Issue("warn", idx, patch_id, "geo", "only one of lat/lon is filled"))

        contacts = (row.get("contacts") or "").strip()
        if contacts:
            normalized = normalize_phone(contacts)
            if not normalized:
                issues.append(Issue("warn", idx, patch_id, "contacts", "contacts provided but normalization is empty"))
            elif len(re.sub(r"\D", "", normalized)) < 10:
                issues.append(Issue("warn", idx, patch_id, "contacts", "contacts looks too short after normalization"))

        # classify row as ok if it has no issues; else counted by issue types
        row_errors = [i for i in issues if i.row_num == idx and i.level == "error"]
        row_warns = [i for i in issues if i.row_num == idx and i.level == "warn"]
        if not row_errors and not row_warns:
            ok_count += 1

    warn_count = sum(1 for i in issues if i.level == "warn")
    error_count = sum(1 for i in issues if i.level == "error")

    summary = {"ok_count": ok_count, "warn_count": warn_count, "error_count": error_count}
    return issues, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate override_fill_template.csv")
    parser.add_argument("--csv", default=str(DEFAULT_CSV), help="Path to CSV (default: override_fill_template.csv)")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    date = datetime.now().strftime("%Y-%m-%d")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / f"override_fill_validate_{date}.json"

    if not csv_path.exists():
        raise SystemExit(f"CSV not found: {csv_path}")

    rows = read_rows(csv_path)
    issues, summary = validate_rows(rows)

    report = {
        "date": date,
        "csv": str(csv_path),
        **summary,
        "issues": [i.__dict__ for i in issues],
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"report": str(report_path), **summary}, ensure_ascii=False, indent=2))

    if summary["error_count"] > 0:
        raise SystemExit(2)


if __name__ == "__main__":
    main()

