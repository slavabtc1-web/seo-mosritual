#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "out"
REPORTS_DIR = ROOT_DIR / "docs" / "_cemeteries_data" / "reports"
BACKUPS_DIR = ROOT_DIR / "docs" / "_cemeteries_data" / "backups"

MAP_REPORT_V2_PATH = REPORTS_DIR / "map_dry_run_v2.json"
NEARBY_PATH = OUT_DIR / "cemeteries_nearby_mapping.json"
TRANSPORT_PATH = OUT_DIR / "cemeteries_transport_mapping.json"


def wp_json(args: list[str]) -> Any:
    raw = subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")
    return json.loads(raw) if raw.strip() else []


def wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def fetch_existing_meta(wp_ids: list[int], keys: list[str]) -> dict[str, dict[str, str | None]]:
    out: dict[str, dict[str, str | None]] = {str(wp_id): {k: None for k in keys} for wp_id in wp_ids}
    if not wp_ids:
        return out
    chunk_size = 200
    for i in range(0, len(wp_ids), chunk_size):
        chunk = wp_ids[i : i + chunk_size]
        ids_sql = ",".join(str(x) for x in chunk)
        for key in keys:
            q = f"""
SELECT post_id, meta_value
FROM wp_postmeta
WHERE meta_key='{key}'
  AND post_id IN ({ids_sql});
"""
            rows = wp_text(["db", "query", q, "--skip-column-names"])
            for line in rows.splitlines():
                parts = line.split("\t")
                if len(parts) >= 2:
                    out[str(parts[0])][key] = parts[1]
    return out


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Safe apply geo nearby/transport mapping to wp_postmeta.")
    p.add_argument("--dry-run", action="store_true", help="Plan only, no writes.")
    p.add_argument("--meta-nearby", default="cemetery_nearby_json", help="Meta key for nearby json.")
    p.add_argument("--meta-transport", default="cemetery_transport_json", help="Meta key for transport json.")
    return p.parse_args()


def wp_available() -> bool:
    try:
        subprocess.check_output(["wp", "--info"], text=True, encoding="utf-8", errors="replace")
        return True
    except Exception:
        return False


def main() -> int:
    args = parse_args()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)

    map_report = json.loads(MAP_REPORT_V2_PATH.read_text(encoding="utf-8"))
    nearby = json.loads(NEARBY_PATH.read_text(encoding="utf-8"))
    transport = json.loads(TRANSPORT_PATH.read_text(encoding="utf-8"))

    matched = map_report.get("matched", [])
    wp_map = {}
    for row in matched:
        wp_id = row.get("wp_id")
        slug = row.get("post_name")
        if isinstance(wp_id, int) and isinstance(slug, str):
            wp_map[slug] = wp_id

    updates = []
    for slug, wp_id in sorted(wp_map.items()):
        payload_nearby = nearby.get(slug)
        payload_transport = transport.get(slug)
        if not payload_nearby and not payload_transport:
            continue
        updates.append(
            {
                "wp_id": wp_id,
                "slug": slug,
                "nearby_json": payload_nearby if payload_nearby else {},
                "transport_json": payload_transport if payload_transport else {},
            }
        )

    wp_ids = [x["wp_id"] for x in updates]
    can_use_wp = wp_available()
    backup = fetch_existing_meta(wp_ids, [args.meta_nearby, args.meta_transport]) if can_use_wp else {}
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUPS_DIR / f"cemeteries_geo_meta_backup_{ts}.json"
    report_path = REPORTS_DIR / f"cemeteries_geo_apply_report_{ts}.json"
    backup_path.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")

    success = []
    failed = []
    if not args.dry_run and can_use_wp:
        for row in updates:
            wp_id = row["wp_id"]
            try:
                wp_text(
                    [
                        "post",
                        "meta",
                        "update",
                        str(wp_id),
                        args.meta_nearby,
                        json.dumps(row["nearby_json"], ensure_ascii=False),
                    ]
                )
                wp_text(
                    [
                        "post",
                        "meta",
                        "update",
                        str(wp_id),
                        args.meta_transport,
                        json.dumps(row["transport_json"], ensure_ascii=False),
                    ]
                )
                success.append({"wp_id": wp_id, "slug": row["slug"]})
            except subprocess.CalledProcessError as e:
                failed.append({"wp_id": wp_id, "slug": row["slug"], "error": str(e)})

    report = {
        "dry_run": bool(args.dry_run),
        "wp_available": bool(can_use_wp),
        "meta_nearby": args.meta_nearby,
        "meta_transport": args.meta_transport,
        "updates_planned": len(updates),
        "success": len(success),
        "failed": len(failed),
        "backup_path": str(backup_path),
        "success_rows": success,
        "failed_rows": failed,
    }
    if not can_use_wp:
        report["note"] = "WP-CLI is unavailable in current environment. Report contains planned updates only."
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(str(report_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
