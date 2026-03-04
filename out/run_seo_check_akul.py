from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import urllib.request


URL = "https://mosritual.net/cemeteries/akulovskoe-kladbishhe/"
ROOT = pathlib.Path(r"c:\SEO")
CHECK_DIR = ROOT / "docs" / "_seo_checks"
ART_DIR = CHECK_DIR / "artifacts"
DATE = dt.date.today().isoformat()
OUT = CHECK_DIR / f"akulovskoe-kladbishhe_{DATE}.md"
HTML_PATH = ART_DIR / "akulovskoe.html"


def one(html: str, pat: str) -> str:
    m = re.search(pat, html, flags=re.I | re.S)
    return (m.group(1).strip() if m else "")


def clean_html_text(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def main() -> None:
    CHECK_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    req = urllib.request.Request(
        URL,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        },
    )
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    HTML_PATH.write_text(html, encoding="utf-8")

    lines: list[str] = []
    lines.append(f"# SEO Check — akulovskoe-kladbishhe ({DATE})")
    lines.append("")

    lines.append("## 1) Fetch")
    lines.append("")
    lines.append(f"- URL: {URL}")
    lines.append(f"- Saved: {HTML_PATH.as_posix()}")
    lines.append("")

    title = one(html, r"<title[^>]*>(.*?)</title>")
    desc = one(html, r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']')
    canon = one(html, r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\'](.*?)["\']')
    robots = one(html, r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'](.*?)["\']')

    lines.append("## 2) Meta")
    lines.append("")
    lines.append(f"- title: {title}")
    lines.append(f"- description: {desc}")
    lines.append(f"- canonical: {canon}")
    lines.append(f"- robots: {robots if robots else '(not set)'}")
    lines.append("")

    h1 = re.findall(r"<h1\b[^>]*>(.*?)</h1>", html, flags=re.I | re.S)
    h2 = re.findall(r"<h2\b[^>]*>(.*?)</h2>", html, flags=re.I | re.S)
    lines.append("## 3) Headings")
    lines.append("")
    lines.append(f"H1_COUNT: {len(h1)}")
    for i, x in enumerate(h1, 1):
        lines.append(f"- H1 {i}: {clean_html_text(x)[:180]}")
    lines.append("")
    lines.append("H2_TOP10:")
    for i, x in enumerate(h2[:10], 1):
        lines.append(f"- H2 {i}: {clean_html_text(x)[:180]}")
    lines.append("")

    scripts = re.findall(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        flags=re.I | re.S,
    )
    types: list[str] = []
    bad_jsonld: list[str] = []
    for s in scripts:
        s = s.strip()
        if not s:
            continue
        try:
            data = json.loads(s)

            def collect(obj: object) -> None:
                if isinstance(obj, dict):
                    t = obj.get("@type")
                    if isinstance(t, str):
                        types.append(t)
                    for v in obj.values():
                        collect(v)
                elif isinstance(obj, list):
                    for v in obj:
                        collect(v)

            collect(data)
        except Exception as e:  # noqa: BLE001
            bad_jsonld.append(str(e))

    lines.append("## 4) Structured data (JSON-LD)")
    lines.append("")
    lines.append(f"LD_JSON_SCRIPTS: {len(scripts)}")
    lines.append(f"TYPES_FOUND: {sorted(set(types))}")
    lines.append(f"HAS_FAQPage: {'FAQPage' in types}")
    lines.append(f"HAS_BreadcrumbList: {'BreadcrumbList' in types}")
    lines.append(f"HAS_Place_or_Cemetery: {('Place' in types) or ('Cemetery' in types)}")
    if bad_jsonld:
        lines.append("")
        lines.append("JSON_LD_PARSE_ERRORS:")
        for e in bad_jsonld[:5]:
            lines.append(f"- {e}")
    lines.append("")

    imgs = re.findall(r"<img\b[^>]*>", html, flags=re.I)
    alt_present = 0
    alt_missing = 0
    lazy_count = 0
    webp_ref = 0
    for tag in imgs:
        if re.search(r'\balt=["\']', tag, flags=re.I):
            alt_present += 1
        else:
            alt_missing += 1
        if re.search(r'\bloading=["\']lazy["\']', tag, flags=re.I):
            lazy_count += 1
        if re.search(r"\.webp\b", tag, flags=re.I):
            webp_ref += 1

    lines.append("## 5) Images")
    lines.append("")
    lines.append(f"IMG_COUNT: {len(imgs)}")
    lines.append(f"ALT_PRESENT: {alt_present}")
    lines.append(f"ALT_MISSING: {alt_missing}")
    lines.append(f"LAZY_LOADING: {lazy_count}")
    lines.append(f"WEBP_REF: {webp_ref}")
    lines.append("")

    hrefs = re.findall(r'href=["\'](.*?)["\']', html, flags=re.I)
    internal = []
    bad_hrefs = []
    for h in hrefs:
        hh = h.strip()
        if hh.startswith("https://mosritual.net/") or hh.startswith("/"):
            internal.append(hh)
        if hh in ("#", "") or hh.lower().startswith("javascript:"):
            bad_hrefs.append(hh)

    lines.append("## 6) Links")
    lines.append("")
    lines.append(f"HREF_TOTAL: {len(hrefs)}")
    lines.append(f"INTERNAL_APPROX: {len(internal)}")
    lines.append(f"BAD_HREFS_COUNT: {len(bad_hrefs)}")
    if bad_hrefs:
        lines.append(f"BAD_EXAMPLES: {bad_hrefs[:10]}")
    lines.append("")

    # Scoring block requested by user.
    score = 50
    notes: list[tuple[str, str]] = []

    if len(h1) == 1:
        score += 15
        notes.append(("PASS", "H1 ровно один"))
    else:
        score -= 15
        notes.append(("FAIL", "H1 не равен 1"))

    if title and 30 <= len(title) <= 65:
        score += 10
        notes.append(("PASS", "Title длина OK"))
    else:
        notes.append(("WARN", f"Title длина неидеальна ({len(title) if title else 0})"))

    if desc and 120 <= len(desc) <= 170:
        score += 10
        notes.append(("PASS", "Description длина OK"))
    else:
        notes.append(("WARN", f"Description длина неидеальна ({len(desc) if desc else 0})"))

    if canon and "#" not in canon:
        score += 10
        notes.append(("PASS", "Canonical OK"))
    else:
        score -= 10
        notes.append(("FAIL", "Canonical отсутствует или содержит #"))

    has_faq = "FAQPage" in types
    has_bc = "BreadcrumbList" in types
    has_place = ("Place" in types) or ("Cemetery" in types)
    if has_faq:
        score += 10
        notes.append(("PASS", "FAQPage найден"))
    else:
        notes.append(("WARN", "FAQPage не найден"))
    if has_bc:
        score += 5
        notes.append(("PASS", "BreadcrumbList найден"))
    else:
        notes.append(("WARN", "BreadcrumbList не найден"))
    if has_place:
        score += 10
        notes.append(("PASS", "Place/Cemetery найден"))
    else:
        notes.append(("WARN", "Place/Cemetery не найден"))

    alt_missing_ratio = (alt_missing / len(imgs)) if imgs else 0.0
    if imgs and alt_missing_ratio < 0.10:
        score += 5
        notes.append(("PASS", "ALT пропуски <10%"))
    else:
        notes.append(("WARN", f"ALT пропуски: {alt_missing}/{len(imgs)} ({alt_missing_ratio:.0%})"))

    if len(bad_hrefs) == 0:
        score += 5
        notes.append(("PASS", "Плохих href нет"))
    else:
        score -= 5
        notes.append(("WARN", f"Плохие href есть: {len(bad_hrefs)}"))

    score = max(1, min(100, score))

    lines.append("## 7) Score")
    lines.append("")
    lines.append(f"**SCORE: {score}/100**")
    lines.append("")
    lines.append("### Checklist summary")
    for st, msg in notes:
        lines.append(f"- {st}: {msg}")
    lines.append("")

    fixes: list[str] = []
    if len(h1) != 1:
        fixes.append("Свести заголовки к 1×H1 (кандидат: `wp-content/themes/themename/page.php`).")
    if not has_faq:
        fixes.append("Добавить JSON-LD FAQPage (кандидат: `wp-content/themes/themename-child/functions.php`, хук `wp_head`).")
    if not has_bc:
        fixes.append("Добавить JSON-LD BreadcrumbList (кандидат: `wp_head` в child theme или существующий breadcrumbs plugin).")
    if not has_place:
        fixes.append("Добавить JSON-LD Place/Cemetery (name/address/geo/openingHours/telephone).")
    if not canon or "#" in canon:
        fixes.append("Починить canonical без `#` (SEO-плагин мета-настройки записи).")
    if imgs and alt_missing_ratio >= 0.10:
        fixes.append("Проставить alt у ключевых изображений/превью.")
    if bad_hrefs:
        fixes.append("Убрать `href=\"#\"` и `javascript:` ссылки.")
    if not fixes:
        fixes.append("Критичных технич. провалов нет; улучшать контентную уникальность и UX/performance.")

    lines.append("### Top fixes (если есть WARN/FAIL)")
    for i, f in enumerate(fixes[:5], 1):
        lines.append(f"{i}. {f}")
    lines.append("")

    lines.append("## 8) Where to fix (candidates)")
    lines.append("")
    lines.append("- Template H1 rendering: `wp-content/themes/themename/page.php`.")
    lines.append("- Page-level JSON-LD hook: `wp-content/themes/themename-child/functions.php` (`wp_head`).")
    lines.append("- Cemetery gallery render: `wp-content/themes/themename/inc/theme/blocks/block-gallery/render.php`.")
    lines.append("- Page content blocks source: `wp_posts.post_content` (ACF blocks `block-gallery`, `block-infov2`, `block-only-map`).")
    lines.append("")

    lines.append("## 9) Reproduction commands")
    lines.append("")
    lines.append("1. `curl -sS -L -H 'Cache-Control: no-cache' -H 'Pragma: no-cache' 'https://mosritual.net/cemeteries/akulovskoe-kladbishhe/' -o docs/_seo_checks/artifacts/akulovskoe.html`")
    lines.append("2. Python checks for meta/headings/schema/images/links (as in checklist prompt).")
    lines.append("3. Optional browser verification: view-source search `application/ld+json`, check console errors, validate in Rich Results Test.")
    lines.append("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"REPORT: {OUT.as_posix()}")
    report_lines = OUT.read_text(encoding="utf-8").splitlines()
    print("\n".join(report_lines[:200]))


if __name__ == "__main__":
    main()

