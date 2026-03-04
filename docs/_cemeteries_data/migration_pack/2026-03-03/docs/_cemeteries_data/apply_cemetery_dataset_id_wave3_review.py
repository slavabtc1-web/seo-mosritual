#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import subprocess
from datetime import datetime
from pathlib import Path


DATE = datetime.now().strftime("%Y-%m-%d")
TS = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
BASE = Path("docs/_cemeteries_data")
DECISIONS = BASE / "decisions"
BACKUPS = BASE / "backups"
REPORTS = BASE / "reports"

CSV_PATH = DECISIONS / "review_decisions_template_2026-03-03.csv"
BACKUP_PATH = BACKUPS / f"cemetery_dataset_id_before_wave3_{TS}.json"
REPORT_PATH = REPORTS / f"apply_wave3_report_{TS}.json"


def wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def count_with_meta() -> int:
    q = """
SELECT COUNT(DISTINCT p.ID) c
FROM wp_posts p
JOIN wp_postmeta pm ON pm.post_id=p.ID
WHERE p.post_type='cemeteries'
  AND p.post_status='publish'
  AND pm.meta_key='cemetery_dataset_id'
  AND pm.meta_value <> '';
"""
    out = wp_text(["db", "query", q, "--skip-column-names"]).strip()
    try:
        return int(out)
    except Exception:
        return 0


def load_existing_meta(wp_ids: list[int]) -> dict[str, str | None]:
    result = {str(i): None for i in wp_ids}
    if not wp_ids:
        return result
    ids_sql = ",".join(str(i) for i in sorted(set(wp_ids)))
    q = f"""
SELECT post_id, meta_value
FROM wp_postmeta
WHERE meta_key='cemetery_dataset_id'
  AND post_id IN ({ids_sql});
"""
    out = wp_text(["db", "query", q, "--skip-column-names"])
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            result[str(parts[0])] = parts[1]
    return result


def verify_targets(expected: dict[int, str]) -> tuple[int, list[dict]]:
    if not expected:
        return 0, []
    ids_sql = ",".join(str(i) for i in sorted(expected.keys()))
    q = f"""
SELECT p.ID, p.post_name, COALESCE(pm.meta_value,'') as meta_value
FROM wp_posts p
LEFT JOIN wp_postmeta pm ON pm.post_id=p.ID AND pm.meta_key='cemetery_dataset_id'
WHERE p.ID IN ({ids_sql});
"""
    out = wp_text(["db", "query", q, "--skip-column-names"])
    ok = 0
    failed = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        wp_id = int(parts[0])
        slug = parts[1]
        got = parts[2]
        exp = expected.get(wp_id, "")
        if got == exp:
            ok += 1
        else:
            failed.append({"wp_id": wp_id, "wp_slug": slug, "expected": exp, "actual": got})
    return ok, failed


def main() -> None:
    BACKUPS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    rows = list(csv.DictReader(CSV_PATH.open("r", encoding="utf-8", newline="")))
    targets: list[dict] = []
    for row in rows:
        if str(row.get("decision") or "").strip() != "apply_exception":
            continue
        wp_id = str(row.get("wp_id") or "").strip()
        dataset_id = str(row.get("chosen_dataset_id") or "").strip()
        slug = str(row.get("wp_slug") or "").strip()
        if wp_id.isdigit() and dataset_id:
            targets.append({"wp_id": int(wp_id), "wp_slug": slug, "dataset_id": dataset_id})

    before_count = count_with_meta()
    backup = load_existing_meta([x["wp_id"] for x in targets])
    BACKUP_PATH.write_text(json.dumps(backup, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    updated_ok = []
    updated_failed = []
    for row in targets:
        try:
            wp_text(["post", "meta", "update", str(row["wp_id"]), "cemetery_dataset_id", row["dataset_id"]])
            updated_ok.append(row)
        except subprocess.CalledProcessError as e:
            updated_failed.append({**row, "error": str(e)})

    expected = {x["wp_id"]: x["dataset_id"] for x in targets}
    verified_ok_count, verify_failed_items = verify_targets(expected)
    after_count = count_with_meta()

    report = {
        "date": DATE,
        "timestamp": TS,
        "target_count": len(targets),
        "updated_ok": len(updated_ok),
        "updated_failed": len(updated_failed),
        "verified_ok_count": verified_ok_count,
        "verify_failed_count": len(verify_failed_items),
        "total_with_meta_before": before_count,
        "total_with_meta_after": after_count,
        "backup_path": str(BACKUP_PATH),
        "updated_ok_items": updated_ok,
        "updated_failed_items": updated_failed,
        "verify_failed_items": verify_failed_items,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "target_count": len(targets),
                "updated_ok": len(updated_ok),
                "updated_failed": len(updated_failed),
                "total_with_meta_before": before_count,
                "total_with_meta_after": after_count,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print(str(REPORT_PATH))


if __name__ == "__main__":
    main()
