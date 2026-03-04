from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, urlopen

SITEMAP_INDEX = "https://mosritual.net/sitemap_index.xml"
USER_AGENT = "Mozilla/5.0 (compatible; CemeteryLinksExport/2.0; +https://mosritual.net)"

OUT_DIR = Path(r"C:\SEO\out")
CEMETERIES_TXT = OUT_DIR / "cemeteries_urls.txt"
CEMETERIES_CSV = OUT_DIR / "cemeteries_urls.csv"
LEGACY_TXT = OUT_DIR / "cemeteries_legacy_urls.txt"
LEGACY_CSV = OUT_DIR / "cemeteries_legacy_urls.csv"
ALL_TXT = OUT_DIR / "cemeteries_all_urls.txt"
ALL_CSV = OUT_DIR / "cemeteries_all_urls.csv"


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


def write_txt(path: Path, urls: list[str]) -> None:
    path.write_text("\n".join(urls) + ("\n" if urls else ""), encoding="utf-8")


def write_csv(path: Path, urls: list[str]) -> None:
    body = "url\n" + "\n".join(urls) + ("\n" if urls else "")
    path.write_text(body, encoding="utf-8")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sitemap_index_urls = extract_loc_urls(fetch_xml(SITEMAP_INDEX))
    page_sitemaps = [u for u in sitemap_index_urls if "/page-sitemap" in u]
    cemeteries_sitemaps = [u for u in sitemap_index_urls if "/cemeteries-sitemap" in u]
    if not cemeteries_sitemaps:
        raise RuntimeError("cemeteries-sitemap.xml not found in sitemap_index.xml")

    cemeteries_urls_raw: list[str] = []
    for cem_sitemap in cemeteries_sitemaps:
        cemeteries_urls_raw.extend(extract_loc_urls(fetch_xml(cem_sitemap)))
    cemeteries_urls = unique_keep_order(cemeteries_urls_raw)

    legacy_urls_raw: list[str] = []
    for page_sitemap in page_sitemaps:
        page_urls = extract_loc_urls(fetch_xml(page_sitemap))
        for url in page_urls:
            if "/poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/" in url:
                legacy_urls_raw.append(url)
    legacy_urls = unique_keep_order(legacy_urls_raw)

    all_urls = unique_keep_order(cemeteries_urls + legacy_urls)

    write_txt(CEMETERIES_TXT, cemeteries_urls)
    write_csv(CEMETERIES_CSV, cemeteries_urls)
    write_txt(LEGACY_TXT, legacy_urls)
    write_csv(LEGACY_CSV, legacy_urls)
    write_txt(ALL_TXT, all_urls)
    write_csv(ALL_CSV, all_urls)

    print(f"CEMETERIES_CPT_TOTAL={len(cemeteries_urls)}")
    print(f"LEGACY_MESTO_TOTAL={len(legacy_urls)}")
    print(f"CEMETERIES_ALL_TOTAL={len(all_urls)}")
    print(str(CEMETERIES_TXT))
    print(str(LEGACY_TXT))
    print(str(ALL_TXT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
