import re
from urllib.request import Request, urlopen


URL = "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/zagsy-moskvy/"


def main() -> None:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        status = getattr(resp, "status", 200)
        html = resp.read().decode("utf-8", "replace")

    checks = {
        "status_200": status == 200,
        "has_intro": "ЗАГСы Москвы и Московской области" in html,
        "has_list_item_1": "1. ЗАГС Таганский отдел" in html,
        "has_list_item_66_phrase": "Главное управление ЗАГС Московской области" in html,
        "has_help_block": "seo-help-specialist" in html,
        "has_services_links": "seo-services-links" in html,
        "has_faq": 'class="seo-faq-bottom"' in html,
        "faq_questions_4plus": len(re.findall(r"schema.org/Question", html)) >= 4,
        "has_tel": "tel:+74952913351" in html,
        "meta_desc_updated": "ЗАГСы Москвы и Московской области: адреса и телефоны отделений." in html,
        "has_canonical": '<link rel="canonical" href="https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/zagsy-moskvy/"' in html,
        "no_mojibake": not any(b in html for b in ("Ð", "Ñ", "\uFFFD")),
    }

    print(f"URL={URL}")
    print(f"HTTP={status}")
    for k, v in checks.items():
        print(f"{k}={v}")


if __name__ == "__main__":
    main()

