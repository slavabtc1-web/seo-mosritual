#!/usr/bin/env python3
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


SITEMAP_INDEX_URL = "https://mosritual.net/sitemap_index.xml"
USER_AGENT = "Mozilla/5.0 (compatible; SeoSitemapAutoAudit/1.0; +https://mosritual.net)"

OUT_DIR = Path("out")
HISTORY_DIR = OUT_DIR / "auto_sitemap_audit_history"
LATEST_JSON = OUT_DIR / "auto_sitemap_audit_latest.json"
LATEST_MD = OUT_DIR / "auto_sitemap_audit_latest.md"

UTILITY_PATHS = {"/cart/", "/checkout/", "/my-account/", "/refund_returns/", "/refund%5Freturns/"}


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str


def fetch_url(url: str, timeout: int = 20) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()


def extract_loc_entries(xml_bytes: bytes) -> List[Tuple[str, str]]:
    root = ET.fromstring(xml_bytes)
    entries: List[Tuple[str, str]] = []
    for elem in root.iter():
        tag = elem.tag.split("}", 1)[-1]
        if tag not in {"url", "sitemap"}:
            continue
        loc = None
        for child in elem:
            ctag = child.tag.split("}", 1)[-1]
            if ctag == "loc" and child.text:
                loc = child.text.strip()
                break
        if loc:
            entries.append((tag, loc))
    return entries


def status_code(url: str, timeout: int = 15) -> int:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:
        return getattr(resp, "status", 200)


def contains_mojibake(url: str, timeout: int = 15) -> bool:
    raw = fetch_url(url, timeout=timeout)
    text = raw.decode("utf-8", errors="ignore")
    return ("Ð" in text) or ("Ñ" in text)


def build_markdown(report: Dict) -> str:
    checks = report["checks"]
    lines = [
        "# Auto Sitemap Audit",
        "",
        f"- Generated at: `{report['generated_at']}`",
        f"- Sitemap index: `{report['sitemap_index_url']}`",
        "",
        "## Core Metrics",
        f"- Total sitemap files: `{report['metrics']['sitemap_files_total']}`",
        f"- Total URLs (raw): `{report['metrics']['urls_total_raw']}`",
        f"- Unique URLs: `{report['metrics']['urls_total_unique']}`",
        f"- Cemeteries URLs: `{report['metrics']['cemeteries_urls']}`",
        f"- Legacy for-order URLs in sitemap: `{report['metrics']['for_order_urls']}`",
        f"- Legacy mesto URLs in sitemap: `{report['metrics']['mesto_urls']}`",
        f"- Utility URLs in sitemap: `{report['metrics']['utility_urls']}`",
        "",
        "## Checks",
    ]
    for c in checks:
        status = "PASS" if c["passed"] else "FAIL"
        lines.append(f"- `{status}` {c['name']}: {c['details']}")

    lines.extend(
        [
            "",
            "## Recommended Actions",
            "- Keep only canonical `/cemeteries/` URLs in sitemap.",
            "- Keep utility pages out of sitemap (`cart`, `checkout`, `my-account`).",
            "- Keep legacy paths on 301 and monitor redirect chains.",
            "- Re-run this audit after every bulk publish or URL-structure change.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    now_utc = datetime.now(UTC)
    generated_at = now_utc.isoformat(timespec="seconds").replace("+00:00", "Z")
    stamp = now_utc.strftime("%Y%m%d_%H%M%S")

    try:
        index_entries = extract_loc_entries(fetch_url(SITEMAP_INDEX_URL))
        sitemap_urls = [loc for kind, loc in index_entries if kind == "sitemap"]
    except (HTTPError, URLError, ET.ParseError, TimeoutError, ValueError) as exc:
        report = {
            "generated_at": generated_at,
            "sitemap_index_url": SITEMAP_INDEX_URL,
            "fatal_error": str(exc),
            "checks": [],
            "metrics": {},
        }
        LATEST_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        LATEST_MD.write_text("# Auto Sitemap Audit\n\n- FATAL: cannot read sitemap index.\n", encoding="utf-8")
        print(f"FATAL={exc}")
        return 0

    urls_raw: List[str] = []
    url_sources: Dict[str, List[str]] = defaultdict(list)
    sitemap_failures: List[str] = []

    for sm in sitemap_urls:
        try:
            entries = extract_loc_entries(fetch_url(sm))
            page_urls = [loc for kind, loc in entries if kind == "url"]
            urls_raw.extend(page_urls)
            for u in page_urls:
                url_sources[u].append(sm)
        except Exception as exc:  # noqa: BLE001
            sitemap_failures.append(f"{sm} -> {exc}")

    unique_urls = list(url_sources.keys())
    paths = [urlparse(u).path for u in unique_urls]

    cem_count = sum("/cemeteries/" in u for u in unique_urls)
    for_order_count = sum("/cemeteries-for-order/" in u for u in unique_urls)
    mesto_count = sum("/poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/" in u for u in unique_urls)
    utility_count = sum(p in UTILITY_PATHS for p in paths)
    duplicate_count = sum(1 for _, srcs in url_sources.items() if len(srcs) > 1)

    sample_cem_urls = [u for u in unique_urls if "/cemeteries/" in u][:3]
    sample_statuses = []
    mojibake_hits = 0
    for u in sample_cem_urls:
        code = 0
        try:
            code = status_code(u)
            if contains_mojibake(u):
                mojibake_hits += 1
        except Exception:  # noqa: BLE001
            code = 0
        sample_statuses.append({"url": u, "status_code": code})

    checks = [
        CheckResult(
            name="Sitemap index reachable",
            passed=True,
            details=f"found {len(sitemap_urls)} child sitemaps",
        ),
        CheckResult(
            name="No for-order URLs in sitemap",
            passed=for_order_count == 0,
            details=f"count={for_order_count}",
        ),
        CheckResult(
            name="No legacy mesto URLs in sitemap",
            passed=mesto_count == 0,
            details=f"count={mesto_count}",
        ),
        CheckResult(
            name="No utility URLs in sitemap",
            passed=utility_count == 0,
            details=f"count={utility_count}",
        ),
        CheckResult(
            name="Sample cemetery pages return HTTP 200",
            passed=all(s["status_code"] == 200 for s in sample_statuses) if sample_statuses else False,
            details=", ".join(f"{s['status_code']}:{s['url']}" for s in sample_statuses) if sample_statuses else "no sample urls",
        ),
        CheckResult(
            name="No mojibake on sampled cemetery pages",
            passed=mojibake_hits == 0,
            details=f"sample_mojibake_hits={mojibake_hits}",
        ),
    ]

    report = {
        "generated_at": generated_at,
        "sitemap_index_url": SITEMAP_INDEX_URL,
        "metrics": {
            "sitemap_files_total": len(sitemap_urls),
            "urls_total_raw": len(urls_raw),
            "urls_total_unique": len(unique_urls),
            "cemeteries_urls": cem_count,
            "for_order_urls": for_order_count,
            "mesto_urls": mesto_count,
            "utility_urls": utility_count,
            "duplicate_urls_across_sitemaps": duplicate_count,
            "sitemap_fetch_failures": len(sitemap_failures),
        },
        "sample_statuses": sample_statuses,
        "sitemap_failures": sitemap_failures,
        "checks": [{"name": c.name, "passed": c.passed, "details": c.details} for c in checks],
    }

    md = build_markdown(report)

    history_json = HISTORY_DIR / f"auto_sitemap_audit_{stamp}.json"
    history_md = HISTORY_DIR / f"auto_sitemap_audit_{stamp}.md"
    history_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    history_md.write_text(md, encoding="utf-8")
    LATEST_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    LATEST_MD.write_text(md, encoding="utf-8")

    print(f"CHECKS_TOTAL={len(checks)}")
    print(f"CHECKS_FAILED={sum(1 for c in checks if not c.passed)}")
    print(f"LATEST_JSON={LATEST_JSON.as_posix()}")
    print(f"LATEST_MD={LATEST_MD.as_posix()}")
    print(f"HISTORY_JSON={history_json.as_posix()}")
    print(f"HISTORY_MD={history_md.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
