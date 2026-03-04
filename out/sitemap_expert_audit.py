from __future__ import annotations

import csv
import json
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


OUT_DIR = Path(r"C:\SEO\out")
CEMETERIES_CSV = OUT_DIR / "cemeteries_urls.csv"

HTTP_CSV = OUT_DIR / "cemeteries_http_status_20260302.csv"
AUDIT_JSON = OUT_DIR / "sitemap_expert_audit_20260302.json"
AUDIT_MD = OUT_DIR / "sitemap_expert_audit_20260302.md"

SITEMAP_INDEX_URL = "https://mosritual.net/sitemap_index.xml"
USER_AGENT = "Mozilla/5.0 (compatible; SitemapExpertAudit/1.0; +https://mosritual.net)"
TIMEOUT = 15
MAX_WORKERS = 8


@dataclass
class UrlCheck:
    url: str
    status_code: int
    final_url: str
    redirected: int
    error: str
    elapsed_ms: int


def fetch_xml(url: str) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"})
    with urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


def extract_loc_urls(xml_bytes: bytes) -> list[str]:
    root = ET.fromstring(xml_bytes)
    out: list[str] = []
    for elem in root.iter():
        if elem.tag.split("}", 1)[-1] not in {"url", "sitemap"}:
            continue
        for child in elem:
            if child.tag.split("}", 1)[-1] == "loc" and child.text:
                out.append(child.text.strip())
                break
    return out


def check_url(url: str) -> UrlCheck:
    last: UrlCheck | None = None
    # Retry transient failures to avoid 503 bursts under load.
    for attempt in range(4):
        t0 = time.perf_counter()
        req = Request(url, headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"})
        try:
            with urlopen(req, timeout=TIMEOUT) as resp:
                code = int(getattr(resp, "status", 200))
                final_url = resp.geturl()
                elapsed = int((time.perf_counter() - t0) * 1000)
                return UrlCheck(
                    url=url,
                    status_code=code,
                    final_url=final_url,
                    redirected=int(final_url.rstrip("/") != url.rstrip("/")),
                    error="",
                    elapsed_ms=elapsed,
                )
        except HTTPError as e:
            elapsed = int((time.perf_counter() - t0) * 1000)
            last = UrlCheck(url=url, status_code=int(e.code), final_url=url, redirected=0, error=f"HTTPError:{e.code}", elapsed_ms=elapsed)
            if int(e.code) in {429, 500, 502, 503, 504} and attempt < 3:
                time.sleep(0.35 * (attempt + 1))
                continue
            return last
        except URLError as e:
            elapsed = int((time.perf_counter() - t0) * 1000)
            last = UrlCheck(url=url, status_code=0, final_url=url, redirected=0, error=f"URLError:{e.reason}", elapsed_ms=elapsed)
            if attempt < 3:
                time.sleep(0.35 * (attempt + 1))
                continue
            return last
        except Exception as e:  # noqa: BLE001
            elapsed = int((time.perf_counter() - t0) * 1000)
            last = UrlCheck(url=url, status_code=0, final_url=url, redirected=0, error=f"Exception:{e}", elapsed_ms=elapsed)
            if attempt < 3:
                time.sleep(0.35 * (attempt + 1))
                continue
            return last
    return last if last else UrlCheck(url=url, status_code=0, final_url=url, redirected=0, error="Unknown", elapsed_ms=0)


def score_audit(
    cem_total: int,
    http_200_count: int,
    http_non_200_count: int,
    cem_duplicates: int,
    unique_all: int,
    raw_all: int,
    utility_count: int,
    legacy_count: int,
) -> tuple[int, dict]:
    parts = {}

    # Availability (35)
    availability = int(round(35 * (http_200_count / cem_total))) if cem_total else 0
    parts["availability_35"] = availability

    # Cemetery duplicates (20)
    parts["cemetery_duplicates_20"] = 20 if cem_duplicates == 0 else 0

    # Global duplicates across sitemaps (15)
    parts["global_duplicates_15"] = 15 if unique_all == raw_all else max(0, 15 - (raw_all - unique_all) * 3)

    # Hygiene (20): utility and legacy paths in sitemap
    hygiene = 20
    if utility_count > 0:
        hygiene -= min(10, utility_count)
    if legacy_count > 0:
        hygiene -= min(10, legacy_count)
    parts["hygiene_20"] = max(0, hygiene)

    # HTTP error penalty guard (10)
    parts["http_error_guard_10"] = 10 if http_non_200_count == 0 else max(0, 10 - min(10, http_non_200_count))

    total = sum(parts.values())
    total = max(1, min(100, total))
    return total, parts


def main() -> int:
    if not CEMETERIES_CSV.exists():
        raise FileNotFoundError(f"Not found: {CEMETERIES_CSV}")

    cem_urls = [row["url"].strip() for row in csv.DictReader(CEMETERIES_CSV.open(encoding="utf-8")) if row.get("url")]
    cem_urls = list(dict.fromkeys(cem_urls))

    # HTTP check of all cemetery URLs.
    checks: list[UrlCheck] = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = [ex.submit(check_url, u) for u in cem_urls]
        for f in as_completed(futs):
            checks.append(f.result())
    checks.sort(key=lambda x: x.url)

    with HTTP_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["url", "status_code", "final_url", "redirected", "error", "elapsed_ms"],
        )
        w.writeheader()
        for c in checks:
            w.writerow(
                {
                    "url": c.url,
                    "status_code": c.status_code,
                    "final_url": c.final_url,
                    "redirected": c.redirected,
                    "error": c.error,
                    "elapsed_ms": c.elapsed_ms,
                }
            )

    http_200_count = sum(1 for c in checks if c.status_code == 200)
    http_non_200_count = len(checks) - http_200_count
    redirected_count = sum(c.redirected for c in checks)

    # Sitemap-wide diagnostics.
    index_urls = extract_loc_urls(fetch_xml(SITEMAP_INDEX_URL))
    child_sitemaps = [u for u in index_urls if "sitemap" in u and u.endswith(".xml")]
    all_urls: list[str] = []
    for sm in child_sitemaps:
        all_urls.extend([u for u in extract_loc_urls(fetch_xml(sm)) if "/sitemap" not in u])

    raw_all = len(all_urls)
    unique_all = len(set(all_urls))

    cem_set = [u for u in all_urls if "/cemeteries/" in u]
    cem_duplicates = len(cem_set) - len(set(cem_set))

    paths = [urlparse(u).path for u in set(all_urls)]
    utility_paths = {"/cart/", "/checkout/", "/my-account/", "/refund_returns/", "/refund%5Freturns/", "/shop/"}
    utility_count = sum(1 for p in paths if p in utility_paths)
    legacy_count = sum(1 for u in set(all_urls) if "/poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/" in u)

    score, score_parts = score_audit(
        cem_total=len(cem_urls),
        http_200_count=http_200_count,
        http_non_200_count=http_non_200_count,
        cem_duplicates=cem_duplicates,
        unique_all=unique_all,
        raw_all=raw_all,
        utility_count=utility_count,
        legacy_count=legacy_count,
    )

    report = {
        "score_1_100": score,
        "score_parts": score_parts,
        "cemeteries_urls_total": len(cem_urls),
        "cemeteries_http_200": http_200_count,
        "cemeteries_http_non_200": http_non_200_count,
        "cemeteries_redirected": redirected_count,
        "sitemap_child_files": len(child_sitemaps),
        "sitemap_urls_raw_total": raw_all,
        "sitemap_urls_unique_total": unique_all,
        "sitemap_duplicates_total": raw_all - unique_all,
        "sitemap_cemeteries_duplicates": cem_duplicates,
        "sitemap_utility_urls": utility_count,
        "sitemap_legacy_mesto_urls": legacy_count,
        "outputs": {
            "http_csv": str(HTTP_CSV),
            "audit_json": str(AUDIT_JSON),
            "audit_md": str(AUDIT_MD),
        },
    }

    AUDIT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    md = []
    md.append("# Expert Sitemap Audit")
    md.append("")
    md.append(f"- Final score: **{score}/100**")
    md.append(f"- Cemeteries checked: **{len(cem_urls)}**")
    md.append(f"- HTTP 200: **{http_200_count}**")
    md.append(f"- HTTP non-200: **{http_non_200_count}**")
    md.append(f"- Redirected cemetery URLs: **{redirected_count}**")
    md.append("")
    md.append("## Score Breakdown")
    for k, v in score_parts.items():
        md.append(f"- {k}: `{v}`")
    md.append("")
    md.append("## Sitemap Health")
    md.append(f"- Child sitemap files: `{len(child_sitemaps)}`")
    md.append(f"- Raw URLs: `{raw_all}`")
    md.append(f"- Unique URLs: `{unique_all}`")
    md.append(f"- Duplicate URLs: `{raw_all - unique_all}`")
    md.append(f"- Cemetery duplicates: `{cem_duplicates}`")
    md.append(f"- Utility URLs in sitemap: `{utility_count}`")
    md.append(f"- Legacy `mesto` URLs in sitemap: `{legacy_count}`")
    md.append("")
    md.append("## Artifacts")
    md.append(f"- `{HTTP_CSV}`")
    md.append(f"- `{AUDIT_JSON}`")
    md.append(f"- `{AUDIT_MD}`")
    md.append("")
    AUDIT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
