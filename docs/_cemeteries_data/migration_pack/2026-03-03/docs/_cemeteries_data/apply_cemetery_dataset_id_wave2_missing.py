#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
from pathlib import Path


DATE = "2026-03-03"
DECISIONS = Path("docs/_cemeteries_data/decisions")
REPORTS = Path("docs/_cemeteries_data/reports")
BACKUPS = Path("docs/_cemeteries_data/backups")

EXCEPTIONS_PATH = DECISIONS / "exceptions_map.json"
TRIAGE_PATH = REPORTS / f"unresolved_triage_{DATE}.json"
BACKUP_PATH = BACKUPS / f"cemetery_dataset_id_before_wave2_{DATE}.json"
REPORT_PATH = REPORTS / f"apply_wave2_report_{DATE}.json"


def wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def wp_json(args: list[str]) -> object:
    raw = wp_text(args)
    return json.loads(raw) if raw.strip() else []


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


def load_existing_meta_for_targets(wp_ids: list[int]) -> dict[str, str | None]:
    result = {str(i): None for i in wp_ids}
    if not wp_ids:
        return result
    ids_sql = ",".join(str(i) for i in wp_ids)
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
    ids = sorted(expected.keys())
    if not ids:
        return 0, []
    ids_sql = ",".join(str(i) for i in ids)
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

    exceptions = json.loads(EXCEPTIONS_PATH.read_text(encoding="utf-8"))
    triage = json.loads(TRIAGE_PATH.read_text(encoding="utf-8"))
    by_wp_id = exceptions.get("by_wp_id") if isinstance(exceptions, dict) else {}
    by_wp_slug = exceptions.get("by_wp_slug") if isinstance(exceptions, dict) else {}
    by_wp_id = by_wp_id if isinstance(by_wp_id, dict) else {}
    by_wp_slug = by_wp_slug if isinstance(by_wp_slug, dict) else {}

    targets = []
    input_items = triage.get("items") if isinstance(triage, dict) else []
    input_items = input_items if isinstance(input_items, list) else []
    for row in input_items:
        if not isinstance(row, dict):
            continue
        if row.get("category") != "missing_in_dataset":
            continue
        wp_id = int(row.get("wp_id"))
        slug = str(row.get("slug") or "")
        expected_ds = f"override-wp-{wp_id}"

        ds_by_id = str(by_wp_id.get(str(wp_id)) or "")
        ds_by_slug = str(by_wp_slug.get(slug) or "")
        if ds_by_id != expected_ds:
            targets.append(
                {
                    "wp_id": wp_id,
                    "wp_slug": slug,
                    "dataset_id": expected_ds,
                    "status": "error",
                    "error": f"exceptions_by_wp_id_mismatch:{ds_by_id}",
                }
            )
            continue
        if ds_by_slug != expected_ds:
            targets.append(
                {
                    "wp_id": wp_id,
                    "wp_slug": slug,
                    "dataset_id": expected_ds,
                    "status": "error",
                    "error": f"exceptions_by_wp_slug_mismatch:{ds_by_slug}",
                }
            )
            continue

        targets.append(
            {"wp_id": wp_id, "wp_slug": slug, "dataset_id": expected_ds, "status": "planned", "error": ""}
        )

    planned = [x for x in targets if x["status"] == "planned"]
    errors = [x for x in targets if x["status"] == "error"]

    total_with_meta_before = count_with_meta()
    backup = load_existing_meta_for_targets([x["wp_id"] for x in planned])
    BACKUP_PATH.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")

    updated_ok = []
    updated_failed = []
    for row in planned:
        wp_id = row["wp_id"]
        ds_id = row["dataset_id"]
        try:
            wp_text(["post", "meta", "update", str(wp_id), "cemetery_dataset_id", ds_id])
            updated_ok.append({"wp_id": wp_id, "wp_slug": row["wp_slug"], "dataset_id": ds_id})
        except subprocess.CalledProcessError as e:
            updated_failed.append(
                {"wp_id": wp_id, "wp_slug": row["wp_slug"], "dataset_id": ds_id, "error": str(e)}
            )

    expected_map = {x["wp_id"]: x["dataset_id"] for x in planned}
    verified_ok_count, verify_failed_items = verify_targets(expected_map)
    total_with_meta_after = count_with_meta()

    report = {
        "date": DATE,
        "target_count": len(planned),
        "input_error_count": len(errors),
        "updated_ok": len(updated_ok),
        "updated_failed": len(updated_failed),
        "verified_ok_count": verified_ok_count,
        "failed_items": updated_failed,
        "verify_failed_items": verify_failed_items,
        "input_errors": errors,
        "total_with_meta_before": total_with_meta_before,
        "total_with_meta_after": total_with_meta_after,
        "backup_path": str(BACKUP_PATH),
        "updated_ok_items": updated_ok,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "target_count": len(planned),
                "updated_ok": len(updated_ok),
                "updated_failed": len(updated_failed),
                "total_with_meta_before": total_with_meta_before,
                "total_with_meta_after": total_with_meta_after,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print(str(REPORT_PATH))


if __name__ == "__main__":
    main()
