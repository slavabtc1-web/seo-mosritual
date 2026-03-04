#!/usr/bin/env python3
"""
Enrich dataset_patch.json for override-wp-* entries by extracting
address/workTime/contacts/lat/lon from WP post_content (read-only, no DB writes).
Updates only fields that are currently null/empty.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path


DECISIONS_DIR = Path("docs/_cemeteries_data/decisions")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")
PATCH_PATH = DECISIONS_DIR / "dataset_patch.json"


def _wp_post_content(wp_id: str, wp_root: str | None) -> str:
    wp_root = wp_root or "."
    cmd = ["wp", "post", "get", wp_id, "--field=post_content"]
    try:
        out = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=Path(wp_root).resolve(),
            timeout=30,
        )
        if out.returncode != 0:
            return ""
        return (out.stdout or "").strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return ""


def _strip_html_to_text(html: str) -> str:
    txt = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.I | re.S)
    txt = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.I | re.S)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def extract_from_content(html: str) -> dict:
    """Best-effort extraction of address, workTime, phone, lat, lon from post_content."""
    txt = _strip_html_to_text(html)

    address = None
    for pat in [
        r"(?:Адрес|адрес|Местоположение|местоположение)\s*[:\-]\s*([^.]{8,240})",
        r"(?:Как добраться|как добраться)\s*[:\-]\s*([^.]{8,260})",
    ]:
        m = re.search(pat, txt)
        if m:
            address = m.group(1).strip(" ,.;")
            break

    work_time = None
    for pat in [
        r"(?:Режим работы|режим работы|Часы работы|часы работы|Время работы|время работы|График|график)\s*[:\-]\s*([^.]{4,120})",
        r"(?:Режим|режим)\s*[:\-]\s*([^.]{4,120})",
    ]:
        m = re.search(pat, txt)
        if m:
            work_time = m.group(1).strip(" ,.;")
            break

    phone = None
    m_phone = re.search(r"(\+7|8)\s*\(?\d{3}\)?[\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}", txt)
    if m_phone:
        raw = m_phone.group(0)
        digits = re.sub(r"\D", "", raw)
        if len(digits) == 11:
            if digits[0] == "8":
                digits = "7" + digits[1:]
            phone = f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"

    lat = None
    lon = None
    mlat = re.search(r"(?:lat|latitude|широта)\s*[:=]\s*(-?\d{1,2}\.\d+)", html, flags=re.I)
    mlon = re.search(r"(?:lng|lon|longitude|долгота)\s*[:=]\s*(-?\d{1,3}\.\d+)", html, flags=re.I)
    if not mlat:
        mlat = re.search(r'"latitude"\s*:\s*(-?\d{1,2}\.\d+)', html, flags=re.I)
    if not mlon:
        mlon = re.search(r'"longitude"\s*:\s*(-?\d{1,3}\.\d+)', html, flags=re.I)
    if mlat:
        lat = mlat.group(1)
    if mlon:
        lon = mlon.group(1)

    return {
        "address": address,
        "contacts": phone,
        "workTime": work_time,
        "lat": lat,
        "lon": lon,
    }


def _is_empty(val) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and not val.strip():
        return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich dataset_patch from WP post_content")
    parser.add_argument("--apply", action="store_true", help="Write patch (with backup); default is dry-run")
    parser.add_argument("--wp-root", default=None, help="WP root dir for wp-cli (default: . or env WP_ROOT)")
    parser.add_argument("--report-date", default=None, help="Report filename date YYYY-MM-DD (default: today)")
    args = parser.parse_args()
    apply_mode = args.apply
    wp_root = args.wp_root or os.environ.get("WP_ROOT") or "."
    wp_root = str(Path(wp_root).resolve())

    report_date = args.report_date or datetime.now().strftime("%Y-%m-%d")
    report_path = REPORTS_DIR / f"patch_content_enrich_report_{report_date}.json"

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    if not PATCH_PATH.exists():
        raise SystemExit(f"Patch not found: {PATCH_PATH}")

    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    if not isinstance(patch, list):
        raise SystemExit("dataset_patch.json must be a JSON array")

    override_entries = [r for r in patch if isinstance(r, dict) and str(r.get("id", "")).startswith("override-wp-")]
    processed = 0
    updated_address = 0
    updated_workTime = 0
    updated_phone = 0
    updated_geo = 0
    failures: list[dict] = []
    planned: list[dict] = []
    backup_path: Path | None = None

    for row in patch:
        if not isinstance(row, dict):
            continue
        rid = str(row.get("id", ""))
        if not rid.startswith("override-wp-"):
            continue
        wp_id = rid.replace("override-wp-", "").strip()
        if not wp_id.isdigit():
            failures.append({"id": rid, "reason": "invalid wp_id"})
            continue

        content = _wp_post_content(wp_id, wp_root)
        if not content:
            failures.append({"id": rid, "reason": "wp post get failed or empty content"})
            continue

        extracted = extract_from_content(content)
        processed += 1
        changes: dict = {}
        if _is_empty(row.get("address")) and extracted.get("address"):
            changes["address"] = extracted["address"]
            updated_address += 1
            if apply_mode:
                row["address"] = extracted["address"]
        if _is_empty(row.get("workTime")) and extracted.get("workTime"):
            changes["workTime"] = extracted["workTime"]
            updated_workTime += 1
            if apply_mode:
                row["workTime"] = extracted["workTime"]
        if _is_empty(row.get("contacts")) and extracted.get("contacts"):
            changes["contacts"] = extracted["contacts"]
            updated_phone += 1
            if apply_mode:
                row["contacts"] = extracted["contacts"]
        if _is_empty(row.get("lat")) and extracted.get("lat"):
            changes["lat"] = extracted["lat"]
            if apply_mode:
                row["lat"] = extracted["lat"]
        if _is_empty(row.get("lon")) and extracted.get("lon"):
            changes["lon"] = extracted["lon"]
            if apply_mode:
                row["lon"] = extracted["lon"]
        if "lat" in changes or "lon" in changes:
            updated_geo += 1

        if changes:
            planned.append({"id": rid, "wp_id": wp_id, "planned": changes})

    if apply_mode:
        backup_path = DECISIONS_DIR / f"dataset_patch.json.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}_before_content_enrich"
        backup_path.write_text(json.dumps(json.loads(PATCH_PATH.read_text(encoding="utf-8")), ensure_ascii=False, indent=2), encoding="utf-8")
        PATCH_PATH.write_text(json.dumps(patch, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "date": report_date,
        "dry_run": not apply_mode,
        "processed": processed,
        "updated_address": updated_address,
        "updated_workTime": updated_workTime,
        "updated_phone": updated_phone,
        "updated_geo": updated_geo,
        "failures": failures,
        "override_count": len(override_entries),
        "planned_changes": planned[:50],
        "backup_path": str(backup_path) if backup_path else None,
    }

    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "processed": processed,
        "updated_address": updated_address,
        "updated_workTime": updated_workTime,
        "updated_phone": updated_phone,
        "updated_geo": updated_geo,
        "failures_count": len(failures),
        "dry_run": not apply_mode,
        "report_path": str(report_path),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
