#!/usr/bin/env python3
"""
SEO master audit by hardcoded sitemaps.

Usage:
    python3 scripts/seo_master_audit.py --workers 12 --timeout 20
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html as html_lib
import json
import random
import re
import shutil
import statistics
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

try:
    import requests  # type: ignore
except Exception:  # pragma: no cover
    requests = None

try:
    from bs4 import BeautifulSoup  # type: ignore
except Exception:  # pragma: no cover
    BeautifulSoup = None


SITEMAP_URLS = [
    "https://mosritual.net/page-sitemap1.xml",
    "https://mosritual.net/page-sitemap2.xml",
    "https://mosritual.net/product-sitemap1.xml",
    "https://mosritual.net/product-sitemap2.xml",
    "https://mosritual.net/product-sitemap3.xml",
    "https://mosritual.net/product-sitemap4.xml",
    "https://mosritual.net/product-sitemap5.xml",
    "https://mosritual.net/services-sitemap.xml",
    "https://mosritual.net/reviews-sitemap.xml",
    "https://mosritual.net/cemeteries-sitemap.xml",
    "https://mosritual.net/product_cat-sitemap.xml",
]

USER_AGENT = "Mozilla/5.0 (compatible; SEOInventoryBot/1.0; +https://mosritual.net/)"
HTML_TOO_LARGE_ERROR = "HTML_TOO_LARGE_TRUNCATED"
MAX_CSV_VALUE_LEN = 300
MAX_DUP_URLS = 20
MAX_DUP_URLS_CELL = 4000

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


@dataclass
class UrlTask:
    url: str
    page_type: str
    source_sitemap: str


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def detect_page_type(source_sitemap: str) -> str:
    src = source_sitemap.lower()
    if "page-sitemap" in src:
        return "page"
    if "product-sitemap" in src:
        return "product"
    if "services-sitemap" in src:
        return "service"
    if "reviews-sitemap" in src:
        return "review"
    if "cemeteries-sitemap" in src:
        return "cemetery"
    if "product_cat-sitemap" in src:
        return "product_category"
    return "unknown"


def source_priority(source_sitemap: str) -> int:
    src = source_sitemap.lower()
    for marker, prio in SITEMAP_PRIORITY.items():
        if marker in src:
            return prio
    return 0


def should_exclude_url(url: str) -> bool:
    path = urlparse(url).path
    return path in EXCLUDED_PATHS


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def normalize_for_duplicates(value: str) -> str:
    return normalize_space(value).lower()


def fetch_sitemap_xml(url: str, timeout: int) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def extract_loc_urls(xml_bytes: bytes) -> List[str]:
    root = ET.fromstring(xml_bytes)
    urls: List[str] = []
    for elem in root.iter():
        tag_name = elem.tag.split("}", 1)[-1] if "}" in elem.tag else elem.tag
        if tag_name != "url":
            continue
        for child in list(elem):
            child_name = child.tag.split("}", 1)[-1] if "}" in child.tag else child.tag
            if child_name == "loc" and child.text:
                loc = child.text.strip()
                if loc:
                    urls.append(loc)
                break
    return urls


def collect_urls_from_sitemaps(timeout: int) -> Tuple[List[UrlTask], List[Dict[str, object]]]:
    tasks_map: Dict[str, UrlTask] = {}
    sitemap_stats: List[Dict[str, object]] = []

    for sitemap in SITEMAP_URLS:
        try:
            xml_bytes = fetch_sitemap_xml(sitemap, timeout=timeout)
            urls = extract_loc_urls(xml_bytes)
            sitemap_stats.append({"sitemap": sitemap, "url_count": len(urls)})
            page_type = detect_page_type(sitemap)
            for url in urls:
                if should_exclude_url(url):
                    continue
                existing = tasks_map.get(url)
                if existing is None:
                    tasks_map[url] = UrlTask(url=url, page_type=page_type, source_sitemap=sitemap)
                    continue
                if source_priority(sitemap) > source_priority(existing.source_sitemap):
                    tasks_map[url] = UrlTask(url=url, page_type=page_type, source_sitemap=sitemap)
        except (HTTPError, URLError, ET.ParseError, ValueError, TimeoutError) as exc:
            sitemap_stats.append({"sitemap": sitemap, "url_count": 0})
            print(f"[ERROR] Failed sitemap {sitemap}: {exc}", file=sys.stderr)
        except Exception as exc:  # pragma: no cover
            sitemap_stats.append({"sitemap": sitemap, "url_count": 0})
            print(f"[ERROR] Unexpected sitemap failure {sitemap}: {exc}", file=sys.stderr)
    tasks = list(tasks_map.values())
    return tasks, sitemap_stats


def read_response_limited_stream(read_chunk, max_html_bytes: int) -> Tuple[bytes, bool]:
    chunks: List[bytes] = []
    total = 0
    truncated = False
    while True:
        chunk = read_chunk(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_html_bytes:
            keep = len(chunk) - (total - max_html_bytes)
            if keep > 0:
                chunks.append(chunk[:keep])
            truncated = True
            break
        chunks.append(chunk)
    return b"".join(chunks), truncated


def fetch_html(
    url: str,
    timeout: int,
    max_html_bytes: int,
) -> Dict[str, object]:
    # Small jitter in each worker to avoid burst traffic.
    time.sleep(random.uniform(0.05, 0.15))

    result: Dict[str, object] = {
        "final_url": "",
        "status_code": None,
        "redirected": False,
        "html": "",
        "error": "",
    }

    if requests is not None and BeautifulSoup is not None:
        try:
            response = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
                allow_redirects=True,
                stream=True,
            )
            result["status_code"] = response.status_code
            result["final_url"] = str(response.url or url)
            result["redirected"] = str(response.url or url) != url

            content_chunks: List[bytes] = []
            total = 0
            truncated = False
            for chunk in response.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                total += len(chunk)
                if total > max_html_bytes:
                    keep = len(chunk) - (total - max_html_bytes)
                    if keep > 0:
                        content_chunks.append(chunk[:keep])
                    truncated = True
                    break
                content_chunks.append(chunk)
            response.close()

            encoding = response.encoding or "utf-8"
            result["html"] = b"".join(content_chunks).decode(encoding, errors="replace")
            if truncated:
                result["error"] = HTML_TOO_LARGE_ERROR
            return result
        except Exception as exc:
            result["status_code"] = "ERR"
            result["final_url"] = url
            result["redirected"] = False
            result["error"] = f"FETCH_ERROR: {exc}"
            return result

    try:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=timeout) as response:
            status_code = getattr(response, "status", None) or response.getcode()
            final_url = response.geturl() or url
            body, truncated = read_response_limited_stream(response.read, max_html_bytes)
            content_type = response.headers.get_content_charset() if response.headers else None
            encoding = content_type or "utf-8"
            html_text = body.decode(encoding, errors="replace")

            result["status_code"] = status_code
            result["final_url"] = final_url
            result["redirected"] = final_url != url
            result["html"] = html_text
            if truncated:
                result["error"] = HTML_TOO_LARGE_ERROR
            return result
    except HTTPError as exc:
        result["status_code"] = exc.code
        result["final_url"] = url
        result["redirected"] = False
        result["error"] = f"HTTP_ERROR: {exc}"
        return result
    except (URLError, TimeoutError) as exc:
        result["status_code"] = "ERR"
        result["final_url"] = url
        result["redirected"] = False
        result["error"] = f"FETCH_ERROR: {exc}"
        return result
    except Exception as exc:  # pragma: no cover
        result["status_code"] = "ERR"
        result["final_url"] = url
        result["redirected"] = False
        result["error"] = f"FETCH_ERROR: {exc}"
        return result


def parse_html_bs4(html_text: str) -> Dict[str, object]:
    soup = BeautifulSoup(html_text, "html.parser")

    title = normalize_space(soup.title.get_text(" ", strip=True)) if soup.title else ""

    meta_description = ""
    meta_desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    if meta_desc_tag and meta_desc_tag.get("content"):
        meta_description = normalize_space(meta_desc_tag.get("content", ""))

    canonical = ""
    canonical_tag = soup.find("link", attrs={"rel": re.compile(r"\bcanonical\b", re.I)})
    if canonical_tag and canonical_tag.get("href"):
        canonical = normalize_space(canonical_tag.get("href", ""))

    robots_meta = ""
    robots_tag = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
    if robots_tag and robots_tag.get("content"):
        robots_meta = normalize_space(robots_tag.get("content", ""))

    h1 = ""
    h1_tag = soup.find("h1")
    if h1_tag:
        h1 = normalize_space(h1_tag.get_text(" ", strip=True))

    for tag_name in ("script", "style", "noscript"):
        for tag in soup.find_all(tag_name):
            tag.decompose()
    text = normalize_space(soup.get_text(" ", strip=True))
    word_count = len(re.findall(r"\w+", text, flags=re.UNICODE))

    return {
        "title": title,
        "meta_description": meta_description,
        "h1": h1,
        "canonical": canonical,
        "robots_meta": robots_meta,
        "word_count_text": word_count,
    }


def _extract_attr(tag_text: str, attr_name: str) -> str:
    m = re.search(
        rf"""\b{re.escape(attr_name)}\s*=\s*(['"])(.*?)\1""",
        tag_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if m:
        return normalize_space(html_lib.unescape(m.group(2)))
    return ""


def parse_html_stdlib(html_text: str) -> Dict[str, object]:
    title_match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    title = ""
    if title_match:
        title_raw = re.sub(r"<[^>]+>", " ", title_match.group(1))
        title = normalize_space(html_lib.unescape(title_raw))

    meta_description = ""
    robots_meta = ""
    canonical = ""
    for m in re.finditer(r"<meta\b[^>]*>", html_text, re.IGNORECASE | re.DOTALL):
        tag = m.group(0)
        name = _extract_attr(tag, "name").lower()
        content = _extract_attr(tag, "content")
        if name == "description" and not meta_description:
            meta_description = content
        if name == "robots" and not robots_meta:
            robots_meta = content

    for m in re.finditer(r"<link\b[^>]*>", html_text, re.IGNORECASE | re.DOTALL):
        tag = m.group(0)
        rel = _extract_attr(tag, "rel").lower()
        href = _extract_attr(tag, "href")
        if "canonical" in rel and href:
            canonical = href
            break

    h1 = ""
    h1_match = re.search(r"<h1\b[^>]*>(.*?)</h1>", html_text, re.IGNORECASE | re.DOTALL)
    if h1_match:
        h1_raw = re.sub(r"<[^>]+>", " ", h1_match.group(1))
        h1 = normalize_space(html_lib.unescape(h1_raw))

    stripped = re.sub(
        r"<(script|style|noscript)\b[^>]*>.*?</\1>",
        " ",
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    plain = re.sub(r"<[^>]+>", " ", stripped)
    plain = normalize_space(html_lib.unescape(plain))
    word_count = len(re.findall(r"\w+", plain, flags=re.UNICODE))

    return {
        "title": title,
        "meta_description": meta_description,
        "h1": h1,
        "canonical": canonical,
        "robots_meta": robots_meta,
        "word_count_text": word_count,
    }


def parse_html_fields(html_text: str) -> Dict[str, object]:
    if BeautifulSoup is not None:
        return parse_html_bs4(html_text)
    return parse_html_stdlib(html_text)


def process_one(task: UrlTask, timeout: int, max_html_bytes: int) -> Dict[str, object]:
    fetched_at = now_iso()
    fetched = fetch_html(task.url, timeout=timeout, max_html_bytes=max_html_bytes)

    status_code = fetched.get("status_code")
    error = str(fetched.get("error") or "")
    html_text = str(fetched.get("html") or "")

    parsed = {
        "title": "",
        "meta_description": "",
        "h1": "",
        "canonical": "",
        "robots_meta": "",
        "word_count_text": 0,
    }
    if html_text:
        try:
            parsed = parse_html_fields(html_text)
        except Exception as exc:
            if error:
                error = f"{error}; PARSE_ERROR: {exc}"
            else:
                error = f"PARSE_ERROR: {exc}"

    return {
        "url": task.url,
        "page_type": task.page_type,
        "source_sitemap": task.source_sitemap,
        "final_url": str(fetched.get("final_url") or ""),
        "status_code": status_code,
        "redirected": bool(fetched.get("redirected")),
        "title": str(parsed.get("title") or ""),
        "meta_description": str(parsed.get("meta_description") or ""),
        "h1": str(parsed.get("h1") or ""),
        "canonical": str(parsed.get("canonical") or ""),
        "robots_meta": str(parsed.get("robots_meta") or ""),
        "word_count_text": int(parsed.get("word_count_text") or 0),
        "fetched_at": fetched_at,
        "error": error,
    }


def write_inventory_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    fieldnames = [
        "url",
        "page_type",
        "source_sitemap",
        "final_url",
        "status_code",
        "redirected",
        "title",
        "meta_description",
        "h1",
        "canonical",
        "robots_meta",
        "word_count_text",
        "fetched_at",
        "error",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            out_row = dict(row)
            out_row["redirected"] = "true" if bool(row.get("redirected")) else "false"
            writer.writerow(out_row)


def build_errors_rows(rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    errors: List[Dict[str, object]] = []
    for row in rows:
        status_code = row.get("status_code")
        error = str(row.get("error") or "")
        is_error = bool(error) or status_code != 200
        if not is_error:
            continue
        errors.append(
            {
                "url": row.get("url", ""),
                "page_type": row.get("page_type", ""),
                "source_sitemap": row.get("source_sitemap", ""),
                "status_code_or_ERR": status_code if status_code is not None else "ERR",
                "final_url": row.get("final_url", ""),
                "error": error,
            }
        )
    return errors


def write_errors_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    fieldnames = [
        "url",
        "page_type",
        "source_sitemap",
        "status_code_or_ERR",
        "final_url",
        "error",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_duplicates_rows(rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    fields = ["title", "meta_description", "h1", "canonical"]
    buckets: Dict[Tuple[str, str], List[str]] = defaultdict(list)

    for row in rows:
        if row.get("status_code") != 200:
            continue
        if str(row.get("error") or ""):
            continue
        url = str(row.get("url") or "")
        for field in fields:
            normalized = normalize_for_duplicates(str(row.get(field) or ""))
            if not normalized:
                continue
            buckets[(field, normalized)].append(url)

    dup_rows: List[Dict[str, object]] = []
    for (field, value_norm), urls in buckets.items():
        if len(urls) < 2:
            continue
        shown_urls = urls[:MAX_DUP_URLS]
        urls_cell = " | ".join(shown_urls)
        remaining = len(urls) - len(shown_urls)
        if remaining > 0:
            urls_cell = f"{urls_cell} | ...(+{remaining})"
        if len(urls_cell) > MAX_DUP_URLS_CELL:
            urls_cell = urls_cell[: MAX_DUP_URLS_CELL - 3] + "..."

        value_hash = hashlib.sha1(value_norm.encode("utf-8")).hexdigest()
        value_for_csv = value_norm[:MAX_CSV_VALUE_LEN]

        dup_rows.append(
            {
                "field": field,
                "value": value_for_csv,
                "count": len(urls),
                "urls": urls_cell,
                "value_hash": value_hash,
            }
        )

    dup_rows.sort(key=lambda x: (-int(x["count"]), str(x["field"]), str(x["value_hash"])))
    return dup_rows


def write_duplicates_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    fieldnames = ["field", "value", "count", "urls", "value_hash"]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def word_count_stats(rows: List[Dict[str, object]]) -> Dict[str, float]:
    values = [
        int(row.get("word_count_text") or 0)
        for row in rows
        if row.get("status_code") == 200 and not str(row.get("error") or "")
    ]
    if not values:
        return {"min": 0, "max": 0, "avg": 0, "median": 0}
    return {
        "min": min(values),
        "max": max(values),
        "avg": round(float(sum(values)) / len(values), 2),
        "median": float(statistics.median(values)),
    }


def build_summary(
    rows: List[Dict[str, object]],
    sitemap_stats: List[Dict[str, object]],
) -> Dict[str, object]:
    counts_by_page_type = Counter(str(row.get("page_type") or "unknown") for row in rows)
    status_hist = Counter(str(row.get("status_code") if row.get("status_code") is not None else "ERR") for row in rows)
    redirects_count = sum(1 for row in rows if bool(row.get("redirected")))
    errors_count = sum(1 for row in rows if str(row.get("error") or ""))

    successful_rows = [row for row in rows if row.get("status_code") == 200 and not str(row.get("error") or "")]
    top_20_by_wc = sorted(successful_rows, key=lambda r: int(r.get("word_count_text") or 0), reverse=True)[:20]
    top_20_short_wc = sorted(successful_rows, key=lambda r: int(r.get("word_count_text") or 0))[:20]

    return {
        "timestamp": now_iso(),
        "sitemaps": sitemap_stats,
        "counts_by_page_type": dict(counts_by_page_type),
        "status_code_histogram": dict(status_hist),
        "redirects_count": redirects_count,
        "errors_count": errors_count,
        "word_count_stats": word_count_stats(rows),
        "top_20_by_word_count": [
            {
                "url": row.get("url", ""),
                "page_type": row.get("page_type", ""),
                "word_count_text": int(row.get("word_count_text") or 0),
            }
            for row in top_20_by_wc
        ],
        "top_20_shortest_by_word_count": [
            {
                "url": row.get("url", ""),
                "page_type": row.get("page_type", ""),
                "word_count_text": int(row.get("word_count_text") or 0),
            }
            for row in top_20_short_wc
        ],
    }


def write_summary_json(path: Path, summary: Dict[str, object]) -> None:
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def create_backups(out_dir: Path, timestamp: str) -> None:
    backup_dir = out_dir / "backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    files = [
        "seo_inventory.csv",
        "sitemap_errors.csv",
        "summary.json",
        "duplicates.csv",
    ]
    for name in files:
        src = out_dir / name
        if src.exists():
            dst = backup_dir / f"{name}.{timestamp}.bak"
            shutil.copy2(src, dst)


def write_urls_txt(out_dir: Path, tasks: List[UrlTask]) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    urls_path = out_dir / "urls.txt"
    urls = [task.url for task in tasks]
    urls_path.write_text("\n".join(urls) + ("\n" if urls else ""), encoding="utf-8")
    return urls_path


def run_crawl(
    tasks: List[UrlTask],
    workers: int,
    timeout: int,
    max_html_bytes: int,
) -> List[Dict[str, object]]:
    total = len(tasks)
    rows: List[Optional[Dict[str, object]]] = [None] * total
    task_map: Dict[object, int] = {}
    processed = 0
    errors = 0
    redirects = 0

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for idx, task in enumerate(tasks):
            future = executor.submit(process_one, task, timeout, max_html_bytes)
            task_map[future] = idx

        for future in as_completed(task_map):
            idx = task_map[future]
            task = tasks[idx]
            try:
                row = future.result()
            except Exception as exc:  # pragma: no cover
                row = {
                    "url": task.url,
                    "page_type": task.page_type,
                    "source_sitemap": task.source_sitemap,
                    "final_url": task.url,
                    "status_code": "ERR",
                    "redirected": False,
                    "title": "",
                    "meta_description": "",
                    "h1": "",
                    "canonical": "",
                    "robots_meta": "",
                    "word_count_text": 0,
                    "fetched_at": now_iso(),
                    "error": f"UNHANDLED_WORKER_ERROR: {exc}",
                }

            rows[idx] = row
            processed += 1
            if str(row.get("error") or ""):
                errors += 1
            if bool(row.get("redirected")):
                redirects += 1
            if processed % 50 == 0 or processed == total:
                print(f"processed {processed}/{total}, errors {errors}, redirects {redirects}")

    return [row for row in rows if row is not None]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SEO master audit by sitemap")
    parser.add_argument("--workers", type=int, default=12, help="Number of worker threads")
    parser.add_argument("--timeout", type=int, default=20, help="Request timeout in seconds")
    parser.add_argument("--out-dir", type=str, default="out", help="Output directory")
    parser.add_argument(
        "--max-html-bytes",
        type=int,
        default=3145728,
        help="Maximum HTML bytes to read per page",
    )
    parser.add_argument(
        "--no-fetch",
        action="store_true",
        help="Only download sitemaps and save URL list to out/urls.txt",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "backup").mkdir(parents=True, exist_ok=True)

    tasks, sitemap_stats = collect_urls_from_sitemaps(timeout=args.timeout)
    print(f"Sitemaps done. Unique URLs collected: {len(tasks)}")

    if args.no_fetch:
        urls_path = write_urls_txt(out_dir, tasks)
        print(f"--no-fetch mode: saved URLs to {urls_path.as_posix()}")
        print(json.dumps({"timestamp": now_iso(), "url_count": len(tasks)}, ensure_ascii=False))
        return 0

    rows = run_crawl(
        tasks=tasks,
        workers=max(1, int(args.workers)),
        timeout=max(1, int(args.timeout)),
        max_html_bytes=max(1, int(args.max_html_bytes)),
    )

    inventory_path = out_dir / "seo_inventory.csv"
    errors_path = out_dir / "sitemap_errors.csv"
    summary_path = out_dir / "summary.json"
    duplicates_path = out_dir / "duplicates.csv"

    write_inventory_csv(inventory_path, rows)
    errors_rows = build_errors_rows(rows)
    write_errors_csv(errors_path, errors_rows)

    summary = build_summary(rows, sitemap_stats)
    write_summary_json(summary_path, summary)

    duplicates_rows = build_duplicates_rows(rows)
    write_duplicates_csv(duplicates_path, duplicates_rows)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    create_backups(out_dir, timestamp)

    print("Reports written:")
    print(f"- {inventory_path.as_posix()}")
    print(f"- {errors_path.as_posix()}")
    print(f"- {summary_path.as_posix()}")
    print(f"- {duplicates_path.as_posix()}")
    print("Summary snapshot:")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # Keep script resilient and always exit 0.
        print(f"[ERROR] Fatal issue, exiting with code 0: {exc}", file=sys.stderr)
        raise SystemExit(0)
