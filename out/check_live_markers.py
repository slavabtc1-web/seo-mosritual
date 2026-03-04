import re
import urllib.request

SLUGS = [
    "mo-moniki-im-m-f-vladimirskogo",
    "morg-goroda-golicyno",
    "morg-goroda-dedovsk",
    "morg-goroda-zarajjsk",
    "morg-goroda-egorevsk",
    "morg-goroda-kashira",
]

MARKERS = [
    "Получайте гарантированные скидки",
    "Миссия \"МОСРИТУАЛ\"",
    "Как добраться:",
    "Адрес:",
]

for slug in SLUGS:
    url = f"https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    print(f"=== {slug} ===")
    for m in MARKERS:
        label = m.encode("unicode_escape").decode("ascii")
        print(f"{label} => {bool(re.search(re.escape(m), html))}")

