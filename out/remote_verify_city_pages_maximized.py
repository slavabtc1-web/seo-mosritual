#!/usr/bin/env python3
import re
import urllib.request


PAGES = [
    {
        "url": "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/adresa-pfr-moskvy/",
        "title_contains": "Адреса ПФР Москвы: отделения и телефоны",
    },
    {
        "url": "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/ovd-moskvy/",
        "title_contains": "ОВД Москвы: адреса и телефоны по округам",
    },
    {
        "url": "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/polikliniki-moskvy/",
        "title_contains": "Поликлиники Москвы: адреса и телефоны",
    },
]


def run(page: dict) -> None:
    req = urllib.request.Request(page["url"], headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=50) as resp:
        html = resp.read().decode("utf-8", errors="replace")
        code = resp.getcode()

    title = ""
    m = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
    if m:
        title = re.sub(r"\s+", " ", m.group(1)).strip()
    meta_desc_count = len(re.findall(r"<meta[^>]*name=['\"]description['\"]", html, re.I))
    canonical_count = len(re.findall(r"<link[^>]*rel=['\"]canonical['\"]", html, re.I))

    print(f"URL={page['url']}")
    print(f"STATUS={code}")
    print(f"TITLE={title}")
    print(f"TITLE_OK={page['title_contains'] in title}")
    print(f"HAS_UPDATED_DATE={'Дата обновления:' in html}")
    print(f"HAS_CROSSLINK_HEADING={'Смотрите также по теме' in html}")
    print(f"HAS_ZAGS_LINK={'zagsy-moskvy' in html}")
    print(f"HAS_MFC_LINK={'mfcmnogofunkcionalnye-centry' in html}")
    print(f"HAS_HELP={'Помощь специалиста' in html}")
    print(f"HAS_SERVICES_BLOCK={'Полезные разделы' in html}")
    print(f"META_DESC_COUNT={meta_desc_count}")
    print(f"CANONICAL_COUNT={canonical_count}")
    print(f"FAQ_SCHEMA_COUNT={html.count('FAQPage')}")
    print(f"MOJIBAKE={('Ð' in html) or ('Ñ' in html)}")
    print("---")


if __name__ == "__main__":
    for p in PAGES:
        try:
            run(p)
        except Exception as e:
            print(f"URL={p['url']}")
            print(f"ERROR={e}")
            print("---")
