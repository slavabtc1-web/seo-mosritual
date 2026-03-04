import json
import re
import subprocess
from urllib import request
from urllib.parse import urlparse


SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"

PAGES = [
    (1660, "mo-moniki-im-m-f-vladimirskogo"),
    (1697, "morg-goroda-volokolamsk"),
    (1708, "morg-goroda-golicyno"),
    (1710, "morg-goroda-dedovsk"),
    (1714, "morg-goroda-zarajjsk"),
    (1719, "morg-goroda-egorevsk"),
    (1721, "morg-goroda-kashira"),
]


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def wp_post_content(post_id: int) -> str:
    remote = f"cd {WP_ROOT} && wp post get {post_id} --field=post_content"
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote])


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


def audit(post_id: int, slug: str) -> dict:
    url = f"https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/"
    html = get(url)
    content = wp_post_content(post_id)
    status, loc = head_no_follow(url + "?preview=true")
    canonical = ""
    m = re.search(r'<link rel="canonical" href="([^"]+)"', html, flags=re.I)
    if m:
        canonical = m.group(1).strip()
    text = visible_text(html)
    checks = {
        "content_has_block_about": bool(re.search(r"^<!-- wp:acf/block-about", content)),
        "content_about_has_image_id": bool(re.search(r'^<!-- wp:acf/block-about[\s\S]*?"image":\d+', content)),
        "content_map_has_route_heading": bool(re.search(r'<!-- wp:acf/block-only-map[\s\S]*?Схема проезда', content)),
        "frontend_has_img": "<img" in html,
        "frontend_has_route_heading": "Схема проезда" in html,
        "preview_301": status == 301,
        "preview_location_ok": urlparse(url).path.rstrip("/") in loc,
        "canonical_ok": canonical.rstrip("/") == url.rstrip("/"),
        "faq_block_count_1": len(re.findall(r'class="seo-faq-bottom"', html)) == 1,
        "links_block_count_1": len(re.findall(r'class="seo-services-links"', html)) == 1,
        "products_marker_present": bool(re.search(r"/wp-json/mos/v1/random-products|seo-random-products", html)),
        "no_mojibake_visible": not bool(re.search(r"[ÐÑ�]", text)),
    }
    checks["all_ok"] = all(checks.values())
    return {"post_id": post_id, "slug": slug, "url": url, "checks": checks}


def main():
    report = [audit(pid, slug) for pid, slug in PAGES]
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

