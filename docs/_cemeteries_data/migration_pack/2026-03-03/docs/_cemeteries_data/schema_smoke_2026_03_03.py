#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import random
import re
import subprocess
from pathlib import Path


DATE_TAG = "2026-03-03"
BASE_URL = "https://mosritual.net"
REPORTS_DIR = Path("docs/_cemeteries_data/reports")
LOG_PATH = Path("wp-content/uploads/schema-cemetery.log")

CSV_OUT = REPORTS_DIR / f"schema_smoke_{DATE_TAG}.csv"
JSON_OUT = REPORTS_DIR / f"schema_smoke_{DATE_TAG}.json"
LOG_OUT = REPORTS_DIR / f"schema_log_not_found_{DATE_TAG}.txt"


def run_wp_json(args: list[str]) -> object:
    raw = subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")
    return json.loads(raw) if raw.strip() else []


def run_wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def fetch_page(url: str) -> tuple[int, str]:
    marker = "__HTTP_CODE__:"
    cmd = [
        "curl",
        "-sS",
        "-L",
        "--max-time",
        "30",
        "-w",
        f"\n{marker}%{{http_code}}\n",
        url,
    ]
    out = subprocess.check_output(cmd, text=True, encoding="utf-8", errors="replace")
    idx = out.rfind(marker)
    if idx == -1:
        return 0, out
    body = out[:idx].rstrip()
    code_part = out[idx + len(marker) :].strip().splitlines()[0].strip()
    try:
        code = int(code_part)
    except Exception:
        code = 0
    return code, body


def parse_ldjson_scripts(html: str) -> list[str]:
    return re.findall(
        r"<script[^>]*type=['\"]application/ld\+json['\"][^>]*>(.*?)</script>",
        html,
        flags=re.I | re.S,
    )


def extract_debug_signal(html: str) -> tuple[str, int | None, str]:
    m = re.search(
        r"cemetery_dataset_id=([^;]+);\s*dataset_found=([01]);\s*dataset_source=([^\s<]+)",
        html,
        flags=re.I,
    )
    if not m:
        return "", None, ""
    dataset_id = (m.group(1) or "").strip()
    found = int(m.group(2))
    source = (m.group(3) or "").strip()
    return dataset_id, found, source


def pick_sample(posts: list[dict], with_meta_target: int = 70, without_meta_target: int = 30) -> list[dict]:
    with_meta = []
    without_meta = []
    for p in posts:
        meta = (p.get("cemetery_dataset_id") or "").strip()
        if meta:
            with_meta.append(p)
        else:
            without_meta.append(p)

    rng = random.Random(20260303)
    rng.shuffle(with_meta)
    rng.shuffle(without_meta)

    sample = with_meta[: min(with_meta_target, len(with_meta))] + without_meta[
        : min(without_meta_target, len(without_meta))
    ]
    sample.sort(key=lambda x: int(x["ID"]))
    return sample


def parse_place_signal(ldjson_scripts: list[str]) -> tuple[int, int, int, int]:
    ldjson_count = len(ldjson_scripts)
    has_cemetery = 0
    has_address = 0
    has_geo = 0
    has_telephone = 0

    place_block = ""
    for s in ldjson_scripts:
        if "additionalType" in s and "Cemetery" in s:
            place_block = s
            has_cemetery = 1
            break
    if not place_block:
        for s in ldjson_scripts:
            if '"@type":"Place"' in s or '"@type": "Place"' in s:
                place_block = s
                break

    if place_block:
        has_address = 1 if re.search(r'"address"\s*:', place_block) else 0
        has_geo = 1 if re.search(r'"geo"\s*:', place_block) else 0
        has_telephone = 1 if re.search(r'"telephone"\s*:', place_block) else 0

    return ldjson_count, has_cemetery, has_address, has_geo, has_telephone


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    posts = run_wp_json(
        [
            "post",
            "list",
            "--post_type=cemeteries",
            "--post_status=publish",
            "--posts_per_page=1000",
            "--format=json",
            "--fields=ID,post_name",
        ]
    )
    if not isinstance(posts, list):
        raise ValueError("Unexpected wp post list response")

    enriched = []
    for p in posts:
        wp_id = int(p["ID"])
        slug = str(p["post_name"])
        try:
            meta_val = run_wp_text(["post", "meta", "get", str(wp_id), "cemetery_dataset_id"]).strip()
        except subprocess.CalledProcessError:
            meta_val = ""
        enriched.append({"ID": wp_id, "post_name": slug, "cemetery_dataset_id": meta_val})

    sample = pick_sample(enriched, with_meta_target=70, without_meta_target=30)

    rows: list[dict] = []
    for p in sample:
        wp_id = int(p["ID"])
        slug = p["post_name"]
        meta_id = (p.get("cemetery_dataset_id") or "").strip()
        url = f"{BASE_URL}/cemeteries/{slug}/?tdebug=1"
        http_code, html = fetch_page(url)

        ldjson_scripts = parse_ldjson_scripts(html)
        ldjson_count, has_cemetery, has_address, has_geo, has_telephone = parse_place_signal(ldjson_scripts)
        dbg_dataset_id, dbg_found, dbg_source = extract_debug_signal(html)

        rows.append(
            {
                "wp_id": wp_id,
                "slug": slug,
                "url": url,
                "meta_dataset_id": meta_id,
                "http_code": http_code,
                "ldjson_count": ldjson_count,
                "has_additionalType_cemetery": has_cemetery,
                "has_address": has_address,
                "has_geo": has_geo,
                "has_telephone": has_telephone,
                "debug_dataset_id": dbg_dataset_id,
                "debug_found": "" if dbg_found is None else dbg_found,
                "debug_source": dbg_source,
            }
        )

    fieldnames = [
        "wp_id",
        "slug",
        "url",
        "meta_dataset_id",
        "http_code",
        "ldjson_count",
        "has_additionalType_cemetery",
        "has_address",
        "has_geo",
        "has_telephone",
        "debug_dataset_id",
        "debug_found",
        "debug_source",
    ]
    with CSV_OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    http_200 = sum(1 for r in rows if int(r["http_code"]) == 200)
    non_200 = len(rows) - http_200
    found0_with_meta = sum(
        1
        for r in rows
        if (r["meta_dataset_id"] or "").strip()
        and str(r["debug_found"]).strip() == "0"
    )
    found1_rows = [r for r in rows if str(r["debug_found"]).strip() == "1"]
    address_found1 = sum(1 for r in found1_rows if int(r["has_address"]) == 1)
    geo_found1 = sum(1 for r in found1_rows if int(r["has_geo"]) == 1)
    telephone_found1 = sum(1 for r in found1_rows if int(r["has_telephone"]) == 1)

    critical = [
        r
        for r in rows
        if int(r["http_code"]) != 200
        or ((r["meta_dataset_id"] or "").strip() and str(r["debug_found"]).strip() == "0")
    ]
    critical_sorted = sorted(
        critical,
        key=lambda r: (0 if int(r["http_code"]) != 200 else 1, int(r["wp_id"])),
    )

    log_report = {"exists": LOG_PATH.exists(), "dataset_id_not_found_count": 0, "lines": []}
    if LOG_PATH.exists():
        data = LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()
        hits = []
        for i, line in enumerate(data, start=1):
            if "dataset_id_not_found" in line:
                hits.append(f"{i}:{line}")
        log_report["dataset_id_not_found_count"] = len(hits)
        log_report["lines"] = hits
        LOG_OUT.write_text("\n".join(hits) + ("\n" if hits else ""), encoding="utf-8")
    else:
        LOG_OUT.write_text("schema-cemetery.log not found\n", encoding="utf-8")

    report = {
        "date": DATE_TAG,
        "sample_counts": {
            "total": len(rows),
            "target_with_meta": 70,
            "target_without_meta": 30,
            "actual_with_meta": sum(1 for r in rows if (r["meta_dataset_id"] or "").strip()),
            "actual_without_meta": sum(1 for r in rows if not (r["meta_dataset_id"] or "").strip()),
        },
        "summary": {
            "http_200": http_200,
            "non_200": non_200,
            "found0_with_meta": found0_with_meta,
            "found1_total": len(found1_rows),
            "address_among_found1": address_found1,
            "geo_among_found1": geo_found1,
            "telephone_among_found1": telephone_found1,
        },
        "log_report": log_report,
        "critical_top10": critical_sorted[:10],
        "rows": rows,
    }
    JSON_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(f"log_dataset_id_not_found_count={log_report['dataset_id_not_found_count']}")
    print(str(CSV_OUT))
    print(str(JSON_OUT))
    print(str(LOG_OUT))
    print("critical_top10:")
    print(json.dumps(report["critical_top10"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
