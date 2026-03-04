import re
import sys
from urllib.request import Request, urlopen


URL = "https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/"


def fetch(url: str) -> tuple[int, str]:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        status = getattr(resp, "status", 200)
        body = resp.read()
    # WP pages should be UTF-8; keep errors visible if any
    html = body.decode("utf-8", errors="replace")
    return status, html


def has(hay: str, needle: str) -> bool:
    return needle in hay


def match(hay: str, pattern: str) -> bool:
    return re.search(pattern, hay) is not None


def main() -> None:
    status, html = fetch(URL)

    checks = {
        "status_200": status == 200,
        "has_tel_link": has(html, 'tel:+74952913351'),
        "has_help_cta_style": match(html, r"display:flex;\s*flex-wrap:wrap;\s*gap:10px"),
        "has_services_grid_style": match(html, r"grid-template-columns:repeat\(2"),
        "has_faq_block": has(html, 'class="seo-faq-bottom"') and has(html, "Часто задаваемые вопросы"),
        "link_legal": has(html, "https://mosritual.net/services/yuridicheskoe-obsluzhivanie/"),
        "link_services": has(html, "https://mosritual.net/services/"),
        "link_packages": has(html, "https://mosritual.net/services/pakety-uslug/"),
        "link_agent": has(html, "https://mosritual.net/services/ritualnyjj-agent/"),
        "no_mojibake": not any(bad in html for bad in ("Ð", "Ñ", "\uFFFD")),
    }

    ok = all(checks.values())
    print(f"URL={URL}")
    print(f"HTTP={status}")
    for k, v in checks.items():
        print(f"{k}={v}")
    if not ok:
        sys.exit(2)


if __name__ == "__main__":
    main()

