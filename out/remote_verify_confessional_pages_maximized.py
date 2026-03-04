#!/usr/bin/env python3
import re
import urllib.request


PAGES = [
    {
        "url": "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/",
        "title_contains": "Мусульманские похороны: обряд и порядок проведения",
    },
    {
        "url": "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/",
        "title_contains": "Православные похороны: порядок и традиции",
    },
    {
        "url": "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/",
        "title_contains": "Иудейские похороны: традиции и порядок обряда",
    },
    {
        "url": "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/",
        "title_contains": "Конфессиональные обряды: православие, ислам, иудаизм",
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
    print(f"HAS_HELP={'Помощь специалиста' in html}")
    print(f"HAS_SERVICES_BLOCK={'Полезные разделы' in html}")
    print(f"META_DESC_COUNT={meta_desc_count}")
    print(f"CANONICAL_COUNT={canonical_count}")
    print(f"FAQ_SCHEMA_COUNT={html.count('FAQPage')}")
    print(f"HAS_U003C={('u003c' in html) or ('u0022' in html)}")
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
