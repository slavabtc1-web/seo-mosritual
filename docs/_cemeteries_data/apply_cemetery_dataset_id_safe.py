#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List


DECISIONS_DIR = Path("docs/_cemeteries_data/decisions")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")
BACKUPS_DIR = Path("docs/_cemeteries_data/backups")

EXCEPTIONS_PATH = DECISIONS_DIR / "exceptions_map.json"
SKIP_PATH = DECISIONS_DIR / "skip_list.json"
MAP_REPORT_PATH = REPORTS_DIR / "map_dry_run_v2.json"
DUP_CSV_PATH = REPORTS_DIR / "duplicates_v2.csv"

DATE = datetime.now().strftime("%Y-%m-%d")
BACKUP_PATH = BACKUPS_DIR / f"cemetery_dataset_id_before_apply_{DATE}.json"
APPLY_REPORT_PATH = REPORTS_DIR / f"apply_report_{DATE}.json"


def wp_json(args: List[str]) -> object:
    raw = subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")
    return json.loads(raw) if raw.strip() else []


def wp_text(args: List[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def fetch_existing_meta_bulk(wp_ids: List[int], key: str) -> Dict[str, str | None]:
    result: Dict[str, str | None] = {str(i): None for i in wp_ids}
    if not wp_ids:
        return result

    chunk_size = 200
    for i in range(0, len(wp_ids), chunk_size):
        chunk = wp_ids[i : i + chunk_size]
        ids_sql = ",".join(str(x) for x in chunk)
        q = f"""
SELECT post_id, meta_value
FROM wp_postmeta
WHERE meta_key='{key}'
  AND post_id IN ({ids_sql});
"""
        out = wp_text(["db", "query", q, "--skip-column-names"])
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                result[str(parts[0])] = parts[1]
    return result


def load_duplicate_wp_ids() -> set[int]:
    if not DUP_CSV_PATH.exists():
        return set()
    out: set[int] = set()
    with DUP_CSV_PATH.open(encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        for row in rd:
            ids = str(row.get("wp_ids", "")).split("|")
            for item in ids:
                item = item.strip()
                if item.isdigit():
                    out.add(int(item))
    return out


def verify_with_meta_count() -> int:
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


def verify_sample_rows(limit: int = 50) -> List[dict]:
    q = f"""
SELECT p.ID, p.post_name, pm.meta_value
FROM wp_posts p
LEFT JOIN wp_postmeta pm
  ON pm.post_id=p.ID AND pm.meta_key='cemetery_dataset_id'
WHERE p.post_type='cemeteries' AND p.post_status='publish'
ORDER BY p.ID ASC
LIMIT {int(limit)};
"""
    out = wp_text(["db", "query", q, "--skip-column-names"])
    rows = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 3:
            rows.append({"wp_id": int(parts[0]), "slug": parts[1], "cemetery_dataset_id": parts[2]})
    return rows


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)

    posts = wp_json(
        [
            "post",
            "list",
            "--post_type=cemeteries",
            "--post_status=publish",
            "--posts_per_page=1000",
            "--format=json",
            "--fields=ID,post_title,post_name",
        ]
    )
    if not isinstance(posts, list):
        raise ValueError("Unexpected wp post list response")

    exceptions = json.loads(EXCEPTIONS_PATH.read_text(encoding="utf-8"))
    skip = json.loads(SKIP_PATH.read_text(encoding="utf-8"))
    map_report = json.loads(MAP_REPORT_PATH.read_text(encoding="utf-8"))

    by_wp_id = {int(k): str(v) for k, v in (exceptions.get("by_wp_id") or {}).items()}
    by_wp_slug = {str(k): str(v) for k, v in (exceptions.get("by_wp_slug") or {}).items()}
    skip_ids = set(int(x) for x in (skip.get("wp_ids") or []))
    skip_slugs = set(str(x) for x in (skip.get("wp_slugs") or []))

    matched_map = {}
    for row in map_report.get("matched", []):
        matched_map[int(row["wp_id"])] = {
            "dataset_id": str(row["dataset_id"]),
            "method": row.get("method", "matched"),
        }
    unmatched_ids = set(int(row["wp_id"]) for row in map_report.get("unmatched", []))
    duplicate_wp_ids = load_duplicate_wp_ids()

    to_set_meta = []
    skipped = []
    unresolved = []
    wp_used_ids = []

    for post in posts:
        wp_id = int(post["ID"])
        slug = str(post.get("post_name") or "")

        if wp_id in skip_ids or slug in skip_slugs:
            skipped.append({"wp_id": wp_id, "wp_slug": slug, "reason": "skip_list"})
            continue

        wp_used_ids.append(wp_id)

        if wp_id in by_wp_id:
            to_set_meta.append(
                {"wp_id": wp_id, "wp_slug": slug, "dataset_id": by_wp_id[wp_id], "reason": "exception_by_wp_id"}
            )
            continue
        if slug in by_wp_slug:
            to_set_meta.append(
                {"wp_id": wp_id, "wp_slug": slug, "dataset_id": by_wp_slug[slug], "reason": "exception_by_wp_slug"}
            )
            continue
        if wp_id in duplicate_wp_ids:
            unresolved.append({"wp_id": wp_id, "wp_slug": slug, "reason": "duplicate_conflict"})
            continue
        if wp_id in unmatched_ids:
            unresolved.append({"wp_id": wp_id, "wp_slug": slug, "reason": "unmatched_v2"})
            continue
        if wp_id in matched_map:
            item = matched_map[wp_id]
            to_set_meta.append(
                {
                    "wp_id": wp_id,
                    "wp_slug": slug,
                    "dataset_id": item["dataset_id"],
                    "reason": f"matched_{item['method']}",
                }
            )
            continue

        unresolved.append({"wp_id": wp_id, "wp_slug": slug, "reason": "no_match_in_v2"})

    # Backup old values for all wp_used.
    backup = fetch_existing_meta_bulk(wp_used_ids, "cemetery_dataset_id")
    BACKUP_PATH.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")

    # Apply in batches.
    success = []
    failed = []
    batch_size = 100
    for i in range(0, len(to_set_meta), batch_size):
        batch = to_set_meta[i : i + batch_size]
        for row in batch:
            wp_id = int(row["wp_id"])
            ds_id = str(row["dataset_id"])
            try:
                wp_text(["post", "meta", "update", str(wp_id), "cemetery_dataset_id", ds_id])
                success.append({"wp_id": wp_id, "dataset_id": ds_id})
            except subprocess.CalledProcessError as e:
                failed.append({"wp_id": wp_id, "dataset_id": ds_id, "error": str(e)})
        print(f"Applied batch {i // batch_size + 1}: {len(batch)} rows")

    publish_total = len(posts)
    with_meta = verify_with_meta_count()
    sample_50 = verify_sample_rows(50)

    report = {
        "date": DATE,
        "plan_counts": {
            "to_set_meta": len(to_set_meta),
            "skipped": len(skipped),
            "unresolved": len(unresolved),
            "wp_publish_total": publish_total,
            "wp_used": len(wp_used_ids),
        },
        "apply_counts": {
            "success": len(success),
            "failed": len(failed),
        },
        "verify_counts": {
            "publish_total": publish_total,
            "with_meta": with_meta,
        },
        "backup_path": str(BACKUP_PATH),
        "to_set_meta": to_set_meta,
        "skipped": skipped,
        "unresolved": unresolved,
        "failed": failed,
        "verify_sample_50": sample_50,
    }
    APPLY_REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(report["plan_counts"], ensure_ascii=False, indent=2))
    print(json.dumps(report["verify_counts"], ensure_ascii=False, indent=2))
    print(str(APPLY_REPORT_PATH))


if __name__ == "__main__":
    main()
