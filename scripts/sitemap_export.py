#!/usr/bin/env python3
"""
README
------
Export sitemap URLs in a clean, de-duplicated form:
    py scripts/sitemap_export.py

Outputs:
- out/sitemap_urls_all.txt          (all unique URLs from all sitemap files)
- out/sitemap_urls.txt              (clean URLs after exclusions)
- out/sitemap_excluded_urls.csv     (excluded URLs + reason)
- out/sitemap_duplicate_urls.csv    (URLs found in multiple sitemap files)
"""

from __future__ import annotations

import csv
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


SITEMAP_INDEX_URL = "https://mosritual.net/sitemap_index.xml"
USER_AGENT = "Mozilla/5.0 (compatible; SitemapExportBot/2.0; +https://mosritual.net/)"

OUTPUT_DIR = Path("out")
BACKUP_DIR = OUTPUT_DIR / "backup"
OUTPUT_FILE_CLEAN = OUTPUT_DIR / "sitemap_urls.txt"
OUTPUT_FILE_ALL = OUTPUT_DIR / "sitemap_urls_all.txt"
EXCLUDED_CSV = OUTPUT_DIR / "sitemap_excluded_urls.csv"
DUPLICATES_CSV = OUTPUT_DIR / "sitemap_duplicate_urls.csv"

EXCLUDED_PATHS = {
    "/cart/",
    "/checkout/",
    "/my-account/",
    "/refund_returns/",
    "/refund%5Freturns/",
}

SITEMAP_PRIORITY = {
    "product-sitemap": 100,
    "product_cat-sitemap": 90,
    "services-sitemap": 80,
    "reviews-sitemap": 70,
    "cemeteries-sitemap": 60,
    "page-sitemap": 10,
}


def fetch_xml(url: str, timeout: int = 20) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def extract_loc_entries(xml_bytes: bytes) -> List[Tuple[str, str]]:
    root = ET.fromstring(xml_bytes)
    entries: List[Tuple[str, str]] = []
    for elem in root.iter():
        tag_name = elem.tag.split("}", 1)[-1]
        if tag_name not in {"url", "sitemap"}:
            continue
        loc = None
        for child in list(elem):
            child_name = child.tag.split("}", 1)[-1]
            if child_name == "loc" and child.text:
                loc = child.text.strip()
                break
        if loc:
            entries.append((tag_name, loc))
    return entries


def sitemap_priority(sitemap_url: str) -> int:
    src = sitemap_url.lower()
    for marker, prio in SITEMAP_PRIORITY.items():
        if marker in src:
            return prio
    return 0


def should_exclude(url: str) -> Tuple[bool, str]:
    path = urlparse(url).path
    if path in EXCLUDED_PATHS:
        return True, "utility-page"
    return False, ""


def save_backup(files: List[Path]) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target_dir = BACKUP_DIR / f"sitemap_export_{timestamp}"
    target_dir.mkdir(parents=True, exist_ok=True)
    for f in files:
        if f.exists():
            shutil.copy2(f, target_dir / f.name)
    return target_dir


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    try:
        index_xml = fetch_xml(SITEMAP_INDEX_URL)
        index_entries = extract_loc_entries(index_xml)
        sitemap_urls = [loc for kind, loc in index_entries if kind == "sitemap"]
    except (HTTPError, URLError, TimeoutError, ET.ParseError, ValueError) as exc:
        print(f"[ERROR] Failed sitemap index: {exc}", file=sys.stderr)
        return 0

    url_sources: Dict[str, List[str]] = {}
    successful_sitemaps = 0
    total_urls_raw = 0

    for sitemap_url in sitemap_urls:
        try:
            xml_data = fetch_xml(sitemap_url)
            entries = extract_loc_entries(xml_data)
            urls = [loc for kind, loc in entries if kind == "url"]
            successful_sitemaps += 1
            total_urls_raw += len(urls)
            for url in urls:
                url_sources.setdefault(url, []).append(sitemap_url)
        except (HTTPError, URLError, TimeoutError, ET.ParseError, ValueError) as exc:
            print(f"[ERROR] Failed sitemap: {sitemap_url} -> {exc}", file=sys.stderr)
        except Exception as exc:
            print(f"[ERROR] Unexpected failure: {sitemap_url} -> {exc}", file=sys.stderr)

    all_unique_urls = list(url_sources.keys())

    excluded_rows: List[Dict[str, str]] = []
    clean_urls: List[str] = []
    for url in all_unique_urls:
        exclude, reason = should_exclude(url)
        if exclude:
            excluded_rows.append({"url": url, "reason": reason})
            continue
        clean_urls.append(url)

    duplicate_rows: List[Dict[str, str]] = []
    dedup_choice_changes = 0
    for url, sources in url_sources.items():
        if len(sources) < 2:
            continue
        sorted_sources = sorted(sources, key=sitemap_priority, reverse=True)
        chosen = sorted_sources[0]
        if chosen != sources[0]:
            dedup_choice_changes += 1
        duplicate_rows.append(
            {
                "url": url,
                "sources": " | ".join(sorted_sources),
                "chosen_source": chosen,
            }
        )
    duplicate_rows.sort(key=lambda r: r["url"])

    backup_dir = save_backup([OUTPUT_FILE_CLEAN, OUTPUT_FILE_ALL, EXCLUDED_CSV, DUPLICATES_CSV])

    OUTPUT_FILE_ALL.write_text("\n".join(all_unique_urls) + ("\n" if all_unique_urls else ""), encoding="utf-8")
    OUTPUT_FILE_CLEAN.write_text("\n".join(clean_urls) + ("\n" if clean_urls else ""), encoding="utf-8")

    with EXCLUDED_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["url", "reason"])
        writer.writeheader()
        writer.writerows(excluded_rows)

    with DUPLICATES_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["url", "sources", "chosen_source"])
        writer.writeheader()
        writer.writerows(duplicate_rows)

    print(f"Sitemaps processed successfully: {successful_sitemaps}/{len(sitemap_urls)}")
    print(f"Total URLs found (raw): {total_urls_raw}")
    print(f"Unique URLs (all): {len(all_unique_urls)}")
    print(f"Excluded URLs: {len(excluded_rows)}")
    print(f"Clean URLs: {len(clean_urls)}")
    print(f"Duplicates across sitemaps: {len(duplicate_rows)}")
    print(f"Dedup preferred-source changes: {dedup_choice_changes}")
    print(f"Saved clean: {OUTPUT_FILE_CLEAN.as_posix()}")
    print(f"Saved all: {OUTPUT_FILE_ALL.as_posix()}")
    print(f"Saved excluded report: {EXCLUDED_CSV.as_posix()}")
    print(f"Saved duplicate report: {DUPLICATES_CSV.as_posix()}")
    print(f"Backup dir: {backup_dir.as_posix()}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[ERROR] Fatal issue, but exiting with code 0: {exc}", file=sys.stderr)
        raise SystemExit(0)
