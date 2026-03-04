#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

SITEMAP_INDEX_URL = "https://mosritual.net/sitemap_index.xml"
USER_AGENT = "Mozilla/5.0 (compatible; SitemapLogicAudit/1.0; +https://mosritual.net)"

LEGACY_CEMETERY_PREFIX = "/poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/"
CEMETERIES_PREFIX = "/cemeteries/"
UTILITY_PATHS = {
    "/cart/",
    "/checkout/",
    "/my-account/",
    "/refund_returns/",
    "/refund%5Freturns/",
}


def fetch_xml(url: str, timeout: int = 30) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as response:
        return response.read()


def extract_loc_urls(xml_data: bytes) -> list[str]:
    root = ET.fromstring(xml_data)
    urls: list[str] = []
    for elem in root.iter():
        tag = elem.tag.split("}", 1)[-1]
        if tag not in {"url", "sitemap"}:
            continue
        loc = None
        for child in elem:
            child_tag = child.tag.split("}", 1)[-1]
            if child_tag == "loc" and child.text:
                loc = child.text.strip()
                break
        if loc:
            urls.append(loc)
    return urls


def unique_keep_order(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for url in urls:
        if url in seen:
            continue
        seen.add(url)
        out.append(url)
    return out


def get_path(url: str) -> str:
    return urlparse(url).path


def slug_from_path(path: str, prefix: str) -> str:
    if not path.startswith(prefix):
        return ""
    tail = path[len(prefix) :]
    return tail.strip("/")


def write_lines(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> int:
    out_dir = Path("out")
    out_dir.mkdir(parents=True, exist_ok=True)

    sitemap_index_urls = extract_loc_urls(fetch_xml(SITEMAP_INDEX_URL))
    sitemap_to_urls: dict[str, list[str]] = {}
    for sitemap_url in sitemap_index_urls:
        sitemap_to_urls[sitemap_url] = extract_loc_urls(fetch_xml(sitemap_url))

    page_sitemaps = [u for u in sitemap_index_urls if "/page-sitemap" in u]
    cemeteries_sitemaps = [u for u in sitemap_index_urls if "/cemeteries-sitemap" in u]
    if not cemeteries_sitemaps:
        raise RuntimeError("cemeteries-sitemap.xml not found in sitemap_index.xml")

    page_urls = unique_keep_order([u for s in page_sitemaps for u in sitemap_to_urls.get(s, [])])
    cemeteries_urls = unique_keep_order([u for s in cemeteries_sitemaps for u in sitemap_to_urls.get(s, [])])

    page_legacy_urls = [u for u in page_urls if get_path(u).startswith(LEGACY_CEMETERY_PREFIX)]
    page_utility_urls = [u for u in page_urls if get_path(u) in UTILITY_PATHS]

    url_to_sitemaps: dict[str, set[str]] = defaultdict(set)
    for sitemap_url, urls in sitemap_to_urls.items():
        for url in urls:
            url_to_sitemaps[url].add(sitemap_url)
    duplicate_across_sitemaps = {
        url: sorted(list(sitemaps))
        for url, sitemaps in url_to_sitemaps.items()
        if len(sitemaps) > 1
    }

    cpt_slug_to_url: dict[str, str] = {}
    for url in cemeteries_urls:
        slug = slug_from_path(get_path(url), CEMETERIES_PREFIX)
        if slug:
            cpt_slug_to_url[slug] = url

    legacy_slug_to_url: dict[str, str] = {}
    for url in page_legacy_urls:
        slug = slug_from_path(get_path(url), LEGACY_CEMETERY_PREFIX)
        if slug:
            legacy_slug_to_url[slug] = url

    overlap_slugs = sorted(set(cpt_slug_to_url.keys()) & set(legacy_slug_to_url.keys()))
    cpt_only_slugs = sorted(set(cpt_slug_to_url.keys()) - set(legacy_slug_to_url.keys()))
    legacy_only_slugs = sorted(set(legacy_slug_to_url.keys()) - set(cpt_slug_to_url.keys()))

    report = {
        "sitemap_index_url": SITEMAP_INDEX_URL,
        "sitemap_index_count": len(sitemap_index_urls),
        "page_sitemaps_count": len(page_sitemaps),
        "cemeteries_sitemap_urls": cemeteries_sitemaps,
        "counts": {
            "page_urls_total": len(page_urls),
            "cemeteries_urls_total": len(cemeteries_urls),
            "page_legacy_cemetery_urls_total": len(page_legacy_urls),
            "page_utility_urls_total": len(page_utility_urls),
            "duplicate_urls_across_sitemaps_total": len(duplicate_across_sitemaps),
            "overlap_slugs_total": len(overlap_slugs),
            "cemeteries_only_slugs_total": len(cpt_only_slugs),
            "legacy_only_slugs_total": len(legacy_only_slugs),
        },
        "page_utility_urls": page_utility_urls,
        "duplicate_urls_across_sitemaps": duplicate_across_sitemaps,
        "overlap_slugs": overlap_slugs,
        "cemeteries_only_slugs_sample_20": cpt_only_slugs[:20],
        "legacy_only_slugs_sample_20": legacy_only_slugs[:20],
        "logic_actions_recommended": [
            "1) Оставить /cemeteries/ как основной SEO-кластер кладбищ в cemeteries-sitemap.xml",
            "2) URL из legacy-кластера /mesto-na-kladbishhe/ использовать как справочные или переводить в noindex",
            "3) Удалить utility URL (/cart/, /checkout/, /my-account/) из page-sitemap",
            "4) Проверить и зафиксировать 1 canonical-стратегию между legacy и /cemeteries/",
            "5) Догружать новые кладбища только в основной кластер, чтобы не множить дубль-структуры",
        ],
    }

    report_path = out_dir / "sitemap_logic_report.json"
    actions_path = out_dir / "sitemap_logic_actions.txt"
    utility_csv_path = out_dir / "sitemap_page_utility_urls.csv"
    overlap_csv_path = out_dir / "sitemap_cemetery_slug_overlap.csv"

    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    write_lines(actions_path, report["logic_actions_recommended"])
    write_csv(
        utility_csv_path,
        ["url", "path", "reason"],
        [[u, get_path(u), "utility-page-in-page-sitemap"] for u in page_utility_urls],
    )
    write_csv(
        overlap_csv_path,
        ["slug", "cemeteries_url", "legacy_url"],
        [[slug, cpt_slug_to_url.get(slug, ""), legacy_slug_to_url.get(slug, "")] for slug in overlap_slugs],
    )

    print(f"SITEMAP_INDEX_COUNT={len(sitemap_index_urls)}")
    print(f"PAGE_URLS_TOTAL={len(page_urls)}")
    print(f"CEMETERIES_URLS_TOTAL={len(cemeteries_urls)}")
    print(f"PAGE_LEGACY_CEMETERY_URLS_TOTAL={len(page_legacy_urls)}")
    print(f"PAGE_UTILITY_URLS_TOTAL={len(page_utility_urls)}")
    print(f"OVERLAP_SLUGS_TOTAL={len(overlap_slugs)}")
    print(str(report_path))
    print(str(actions_path))
    print(str(utility_csv_path))
    print(str(overlap_csv_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
