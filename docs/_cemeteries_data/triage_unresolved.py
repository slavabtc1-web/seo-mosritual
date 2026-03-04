#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Dict, List


ROOT_REPORTS = Path("docs/_cemeteries_data/reports")
DECISIONS = Path("docs/_cemeteries_data/decisions")
OUT_DATE = "2026-03-03"

MAP_V2 = ROOT_REPORTS / "map_dry_run_v2.json"
DUP_V2 = ROOT_REPORTS / "duplicates_v2.csv"
SKIP_LIST = DECISIONS / "skip_list.json"
MERGED_DATASET = Path("out/cemeteries_dataset_merged.json")
BASE_DATASET = Path("out/cemeteries_dataset.json")

OUT_JSON = ROOT_REPORTS / f"unresolved_triage_{OUT_DATE}.json"
OUT_CSV = ROOT_REPORTS / f"unresolved_triage_{OUT_DATE}.csv"


def wp_json(args: List[str]) -> object:
    raw = subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")
    return json.loads(raw) if raw.strip() else []


def wp_text(args: List[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def load_existing_meta_ids(key: str) -> set[int]:
    q = f"""
SELECT DISTINCT p.ID
FROM wp_posts p
JOIN wp_postmeta pm ON pm.post_id=p.ID
WHERE p.post_type='cemeteries'
  AND p.post_status='publish'
  AND pm.meta_key='{key}'
  AND pm.meta_value <> '';
"""
    out = wp_text(["db", "query", q, "--skip-column-names"])
    ids = set()
    for line in out.splitlines():
        line = line.strip()
        if line.isdigit():
            ids.add(int(line))
    return ids


def load_dataset_map() -> Dict[str, dict]:
    path = MERGED_DATASET if MERGED_DATASET.exists() else BASE_DATASET
    rows = json.loads(path.read_text(encoding="utf-8"))
    out: Dict[str, dict] = {}
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict) and "id" in row:
                out[str(row["id"])] = row
    return out


def extract_address_geo_hint(post_content: str) -> dict:
    html = post_content or ""
    text = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.I | re.S)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    addr = ""
    for pat in [
        r"(?:Адрес|адрес|Местоположение|местоположение)\s*[:\-]\s*([^.]{8,240})",
        r"(?:Как добраться|как добраться)\s*[:\-]\s*([^.]{8,260})",
    ]:
        m = re.search(pat, text)
        if m:
            addr = m.group(1).strip(" ,.;")
            break

    lat = None
    lon = None
    mlat = re.search(r"(?:lat|latitude|широта)\s*[:= ]\s*(-?\d{1,2}\.\d+)", html, flags=re.I)
    mlon = re.search(r"(?:lng|lon|longitude|долгота)\s*[:= ]\s*(-?\d{1,3}\.\d+)", html, flags=re.I)
    if mlat:
        lat = mlat.group(1)
    if mlon:
        lon = mlon.group(1)

    return {"address_hint": addr, "lat_hint": lat, "lon_hint": lon}


def is_likely_skip(slug: str, title: str) -> str:
    s = (slug or "").lower()
    t = (title or "").lower()
    patterns = [
        ("ritualnaya-sluzhba", "service_page_slug"),
        ("ramenskaya-ritualnaya-sluzhba-kladbishhe", "service_page_slug"),
        ("panteon", "special_page_slug"),
    ]
    for needle, reason in patterns:
        if needle in s:
            return reason
    if "-2" in s and "кладбище" in t:
        return "duplicate_numbered_slug"
    return ""


def load_post_contents_bulk(wp_ids: List[int]) -> Dict[int, str]:
    out: Dict[int, str] = {}
    if not wp_ids:
        return out
    chunk_size = 200
    for i in range(0, len(wp_ids), chunk_size):
        chunk = wp_ids[i : i + chunk_size]
        ids_sql = ",".join(str(x) for x in chunk)
        q = f"""
SELECT ID, post_content
FROM wp_posts
WHERE ID IN ({ids_sql});
"""
        raw = wp_text(["db", "query", q, "--skip-column-names"])
        for line in raw.splitlines():
            parts = line.split("\t", 1)
            if len(parts) == 2 and parts[0].isdigit():
                out[int(parts[0])] = parts[1]
    return out


def main() -> None:
    ROOT_REPORTS.mkdir(parents=True, exist_ok=True)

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
        raise ValueError("Unexpected post list")

    skip = json.loads(SKIP_LIST.read_text(encoding="utf-8"))
    skip_ids = set(int(x) for x in (skip.get("wp_ids") or []))
    skip_slugs = set(str(x) for x in (skip.get("wp_slugs") or []))

    report_v2 = json.loads(MAP_V2.read_text(encoding="utf-8"))
    unmatched_v2_map = {int(r["wp_id"]): r for r in report_v2.get("unmatched", [])}
    akul_block = report_v2.get("akulovskoe", {}) if isinstance(report_v2, dict) else {}

    duplicate_dataset_ids = set()
    if DUP_V2.exists():
        with DUP_V2.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            for row in rd:
                ds = str(row.get("dataset_id") or "").strip()
                if ds:
                    duplicate_dataset_ids.add(ds)

    dataset_map = load_dataset_map()

    resolved_ids = load_existing_meta_ids("cemetery_dataset_id")
    unresolved = []
    missing_ids_for_hint: List[int] = []
    for p in posts:
        wp_id = int(p["ID"])
        slug = str(p.get("post_name") or "")
        title = str(p.get("post_title") or "")

        if wp_id in skip_ids or slug in skip_slugs:
            continue

        if wp_id in resolved_ids:
            continue

        row_v2 = unmatched_v2_map.get(wp_id, {})
        candidates = row_v2.get("candidates", []) if isinstance(row_v2, dict) else []
        reason = str(row_v2.get("reason") or "") if isinstance(row_v2, dict) else ""
        top1 = candidates[0] if len(candidates) > 0 else {}
        top2 = candidates[1] if len(candidates) > 1 else {}
        top1_score = float(top1.get("total_score", 0) or 0)
        top2_score = float(top2.get("total_score", 0) or 0)
        top1_ds = str(top1.get("dataset_id") or "")

        category = "manual_review"
        notes = []

        skip_reason = is_likely_skip(slug, title)
        if skip_reason:
            category = "likely_skip"
            notes.append(skip_reason)
        elif slug == "akulovskoe-kladbishhe" and int(akul_block.get("dataset_hits_by_substring_akulov", -1)) == 0:
            category = "missing_in_dataset"
            notes.append("dataset_missing_record")
        elif (not candidates) or top1_score < 0.45:
            category = "missing_in_dataset"
            notes.append("low_or_no_candidates")
        elif reason.startswith("low_margin_") and (
            top1_ds in duplicate_dataset_ids
            or abs(top1_score - top2_score) < 0.08
            or (top1.get("dataset_name") == top2.get("dataset_name") and top1.get("dataset_name"))
        ):
            category = "ambiguous_duplicate"
            notes.append("duplicate_or_low_margin")
        else:
            category = "manual_review"

        hint = {"address_hint": "", "lat_hint": None, "lon_hint": None}

        enriched_candidates = []
        for c in candidates[:3]:
            ds_id = str(c.get("dataset_id") or "")
            ds = dataset_map.get(ds_id, {})
            enriched_candidates.append(
                {
                    "dataset_id": ds_id,
                    "dataset_name": c.get("dataset_name"),
                    "score": c.get("total_score"),
                    "address": ds.get("address"),
                    "city": ds.get("city"),
                    "region": ds.get("region"),
                }
            )

        unresolved.append(
            {
                "wp_id": wp_id,
                "slug": slug,
                "title": title,
                "category": category,
                "notes": ";".join(notes),
                "reason_v2": reason,
                "top_candidate_id": top1_ds or None,
                "top_candidate_score": round(top1_score, 4) if top1 else None,
                "candidates": enriched_candidates,
                "patch_hints": hint,
            }
        )
        if category == "missing_in_dataset":
            missing_ids_for_hint.append(wp_id)

    # Fill content-derived hints for missing-in-dataset rows in bulk.
    content_map = load_post_contents_bulk(missing_ids_for_hint)
    for row in unresolved:
        if row["category"] != "missing_in_dataset":
            continue
        hint = extract_address_geo_hint(content_map.get(int(row["wp_id"]), ""))
        row["patch_hints"] = hint
        if hint.get("address_hint"):
            notes = row.get("notes", "")
            row["notes"] = (notes + ";has_address_hint").strip(";")

    counts = Counter(row["category"] for row in unresolved)

    report_out = {
        "date": OUT_DATE,
        "publish_total": len(posts),
        "unresolved_total": len(unresolved),
        "counts_by_category": dict(counts),
        "items": unresolved,
    }
    OUT_JSON.write_text(json.dumps(report_out, ensure_ascii=False, indent=2), encoding="utf-8")

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "wp_id",
                "slug",
                "title",
                "category",
                "top_candidate_id",
                "top_candidate_score",
                "notes",
            ]
        )
        for r in unresolved:
            w.writerow(
                [
                    r["wp_id"],
                    r["slug"],
                    r["title"],
                    r["category"],
                    r["top_candidate_id"] or "",
                    r["top_candidate_score"] if r["top_candidate_score"] is not None else "",
                    r["notes"],
                ]
            )

    print(json.dumps({"counts_by_category": dict(counts), "unresolved_total": len(unresolved)}, ensure_ascii=False, indent=2))
    print("TOP-20:")
    for i, r in enumerate(unresolved[:20], start=1):
        print(
            f"{i}. {r['wp_id']} | {r['slug']} | {r['category']} | cand={r['top_candidate_id']} | score={r['top_candidate_score']} | {r['notes']}"
        )


if __name__ == "__main__":
    main()
