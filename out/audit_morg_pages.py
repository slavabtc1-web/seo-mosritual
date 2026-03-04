import json
import re
from urllib import request
from urllib.parse import urlparse


PAGES = [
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
        resp = opener.open(req, timeout=60)
        return int(resp.getcode()), str(resp.headers.get("Location", "")).strip()
    except request.HTTPError as e:
        return int(e.code), str(e.headers.get("Location", "")).strip()


def visible_text(html: str) -> str:
    clean = re.sub(r"<script[^>]*>[\s\S]*?</script>", " ", html, flags=re.I)
    clean = re.sub(r"<style[^>]*>[\s\S]*?</style>", " ", clean, flags=re.I)
    clean = re.sub(r"<[^>]+>", " ", clean)
    return re.sub(r"\s+", " ", clean)


def audit_slug(slug: str) -> dict:
    clean = f"https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/"
    preview = clean + "?preview=true"
    html = get(clean)
    text = visible_text(html)
    status, location = head_no_follow(preview)
    canonical_match = re.search(r'<link rel="canonical" href="([^"]+)"', html, flags=re.I)
    canonical = canonical_match.group(1).strip() if canonical_match else ""
    checks = {
        "clean_200": True,
        "preview_301": status == 301,
        "preview_location_ok": urlparse(clean).path.rstrip("/") in location,
        "canonical_ok": canonical.rstrip("/") == clean.rstrip("/"),
        "faq_block_count_1": len(re.findall(r'class="seo-faq-bottom"', html)) == 1,
        "links_block_count_1": len(re.findall(r'class="seo-services-links"', html)) == 1,
        "products_marker_present": bool(re.search(r"/wp-json/mos/v1/random-products|seo-random-products", html)),
        "no_mojibake_visible": not bool(re.search(r"[ÐÑ�]", text)),
    }
    checks["all_ok"] = all(checks.values())
    return {
        "slug": slug,
        "url": clean,
        "preview_status": status,
        "preview_location": location,
        "canonical": canonical,
        "checks": checks,
    }


def main() -> None:
    report = [audit_slug(s) for s in PAGES]
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

