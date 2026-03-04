import pathlib
import re
import sys
import urllib.request


LOCAL_MOCK = pathlib.Path(r"C:\SEO\out\mecheti_catalog_mock.html")
LIVE_URL = "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/mecheti-moskvy/"


def check_html(label: str, html: str) -> None:
    print(f"--- {label} ---")
    print("script_src:", "https://api-maps.yandex.ru/2.1/?lang=ru_RU" in html)
    print("cards_id:", 'id="cards"' in html)
    print("has_data_url_marker:", "const DATA_URL" in html and "mecheti_dataset.json" in html)
    print("has_faq_schema:", '"@type":"FAQPage"' in html)
    print("has_collection_schema:", '"@type":"CollectionPage"' in html)
    print("has_itemlist_schema:", '"@type":"ItemList"' in html)
    print("has_useful_muslim_block:", "Полезно для мусульманских клиентов" in html)
    print("count_seoFaq_id:", html.count('id="seoFaq"'))
    print("count_muslimClientBlock_id:", html.count('id="muslimClientBlock"'))
    print("count_faq_heading:", html.count("Часто задаваемые вопросы"))
    print("no_mojibake:", ("Ð" not in html and "Ñ" not in html))


def main() -> None:
    local_html = LOCAL_MOCK.read_text(encoding="utf-8")
    check_html("LOCAL_MOCK", local_html)

    if "--live" in sys.argv:
        req = urllib.request.Request(LIVE_URL, headers={"User-Agent": "Mozilla/5.0"})
        live_html = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")
        check_html("LIVE_URL", live_html)


if __name__ == "__main__":
    main()
