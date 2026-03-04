#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

# Ensure we can import sibling scripts when run from repo/WP root.
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from validate_override_fill_csv import normalize_float, normalize_phone, read_rows, validate_rows  # noqa: E402


PATCH_PATH = Path("docs/_cemeteries_data/decisions/dataset_patch.json")
DEFAULT_CSV = Path("docs/_cemeteries_data/decisions/override_fill_template.csv")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")

UPDATABLE_FIELDS = ["name", "address", "city", "region", "lat", "lon", "workTime", "contacts", "note"]


def _is_empty(v) -> bool:
    if v is None:
        return True
    if isinstance(v, str) and not v.strip():
        return True
    return False


def _append_note(existing: str | None, add: str) -> str:
    existing = (existing or "").strip()
    if not existing:
        return add
    if add in existing:
        return existing
    sep = ";" if not existing.endswith(";") else ""
    return existing + sep + add


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply override fill CSV to dataset_patch.json")
    parser.add_argument("--csv", default=str(DEFAULT_CSV), help="CSV path (default: override_fill_template.csv)")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        raise SystemExit(f"CSV not found: {csv_path}")
    if not PATCH_PATH.exists():
        raise SystemExit(f"Patch not found: {PATCH_PATH}")

    date = datetime.now().strftime("%Y-%m-%d")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    rows = read_rows(csv_path)
    issues, summary = validate_rows(rows)
    if summary["error_count"] > 0:
        # validator contract: errors block apply
        raise SystemExit(2)

    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    if not isinstance(patch, list):
        raise SystemExit("dataset_patch.json must be a JSON array")

    by_id: dict[str, dict] = {}
    for row in patch:
        if isinstance(row, dict) and row.get("id") is not None:
            by_id[str(row.get("id"))] = row

    updated_count = 0
    skipped_count = 0
    missing_patch_ids: list[str] = []
    fields_updated = Counter()

    for r in rows:
        patch_id = (r.get("patch_id") or "").strip()
        if not patch_id:
            skipped_count += 1
            continue
        target = by_id.get(patch_id)
        if not target:
            missing_patch_ids.append(patch_id)
            continue

        changed = False
        for f in UPDATABLE_FIELDS:
            if f not in r:
                continue
            val = (r.get(f) or "").strip()
            if not val:
                continue  # never overwrite with empty

            if f in ("lat", "lon"):
                num = normalize_float(val)
                if num is None:
                    continue
                # keep as float in JSON (more natural downstream)
                new_val = float(num)
            elif f == "contacts":
                new_val = normalize_phone(val) or val
            elif f == "note":
                # note itself is appended separately below
                new_val = val
            else:
                new_val = val

            if f == "note":
                # don't overwrite; treat as user-provided segment
                existing_note = target.get("note")
                existing_note_s = str(existing_note) if existing_note is not None else ""
                merged_note = _append_note(existing_note_s, new_val)
                if merged_note != existing_note_s:
                    target["note"] = merged_note
                    fields_updated["note"] += 1
                    changed = True
                continue

            # Update only if CSV has value; do not guard against non-empty in patch
            # (CSV is source of truth for filled values).
            if target.get(f) != new_val:
                target[f] = new_val
                fields_updated[f] += 1
                changed = True

        if changed:
            filled_tag = f"filled_from_csv_{date}"
            before = str(target.get("note") or "")
            after = _append_note(before, filled_tag)
            if after != before:
                target["note"] = after
                fields_updated["note"] += 1
            updated_count += 1
        else:
            skipped_count += 1

    backup_path = PATCH_PATH.with_name(PATCH_PATH.name + f".bak_{ts}_before_override_fill")
    shutil.copy2(PATCH_PATH, backup_path)
    PATCH_PATH.write_text(json.dumps(patch, ensure_ascii=False, indent=2), encoding="utf-8")

    apply_report_path = REPORTS_DIR / f"override_fill_apply_{date}.json"
    report = {
        "date": date,
        "csv": str(csv_path),
        "backup_path": str(backup_path),
        "updated_count": updated_count,
        "skipped_count": skipped_count,
        "missing_patch_ids": missing_patch_ids,
        "fields_updated_stats": dict(fields_updated),
        "validation_summary": summary,
        "validation_issues_sample": [i.__dict__ for i in issues[:50]],
    }
    apply_report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"report": str(apply_report_path), "updated_count": updated_count}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

