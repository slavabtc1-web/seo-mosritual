import json
import re
from urllib import request
from urllib.parse import urlparse


SLUGS = [
    "mo-moniki-im-m-f-vladimirskogo",
    "morg-goroda-volokolamsk",
    "morg-goroda-golicyno",
    "morg-goroda-dedovsk",
    "morg-goroda-zarajjsk",
    "morg-goroda-egorevsk",
    "morg-goroda-kashira",
]


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get(url: str) -> str:
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "ignore")


def head_no_follow(url: str) -> tuple[int, str]:
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    opener = request.build_opener(NoRedirect, request.HTTPHandler(), request.HTTPSHandler())
    try:
        r = opener.open(req, timeout=60)
        return int(r.getcode()), str(r.headers.get("Location", "")).strip()
    except request.HTTPError as e:
        return int(e.code), str(e.headers.get("Location", "")).strip()


def visible_text(html: str) -> str:
    x = re.sub(r"<script[^>]*>[\s\S]*?</script>", " ", html, flags=re.I)
    x = re.sub(r"<style[^>]*>[\s\S]*?</style>", " ", x, flags=re.I)
    x = re.sub(r"<[^>]+>", " ", x)
    return re.sub(r"\s+", " ", x)


def count(html: str, pat: str) -> int:
    return len(re.findall(pat, html, flags=re.I))


def audit_slug(slug: str) -> dict:
    clean = f"https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/"
    preview = clean + "?preview=true"
    html = get(clean)
    text = visible_text(html)
    status, loc = head_no_follow(preview)
    canonical = ""
    m = re.search(r'<link rel="canonical" href="([^"]+)"', html, flags=re.I)
    if m:
        canonical = m.group(1).strip()
    checks = {
        "clean_200": True,
        "preview_301": status == 301,
        "preview_location_ok": urlparse(clean).path.rstrip("/") in loc,
        "canonical_ok": canonical.rstrip("/") == clean.rstrip("/"),
        "about_block_present": "wp-block-acf-block-about" in html,
        "photo_present": "<img" in html,
        "route_heading_present": "Схема проезда" in html,
        "faq_block_count_1": count(html, r'class="seo-faq-bottom"') == 1,
        "links_block_count_1": count(html, r'class="seo-services-links"') == 1,
        "products_marker_present": bool(re.search(r"/wp-json/mos/v1/random-products|seo-random-products", html)),
        "no_mojibake_visible": not bool(re.search(r"[ÐÑ�]", text)),
    }
    checks["all_ok"] = all(checks.values())
    return {"slug": slug, "url": clean, "checks": checks}


def main():
    report = [audit_slug(s) for s in SLUGS]
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

