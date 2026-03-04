import re
import urllib.request
import json

SLUGS = [
    "mo-moniki-im-m-f-vladimirskogo",
    "morg-goroda-volokolamsk",
    "morg-goroda-golicyno",
    "morg-goroda-dedovsk",
    "morg-goroda-zarajjsk",
    "morg-goroda-egorevsk",
    "morg-goroda-kashira",
]

out = []
for slug in SLUGS:
    url = f"https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    h1 = html.find("<h1")
    map_head = html.find("Схема проезда")
    chunk = html[h1:map_head] if h1 != -1 and map_head != -1 and map_head > h1 else html[:10000]
    out.append(
        {
            "slug": slug,
            "has_top_img_tag": "<img" in chunk,
            "has_address": "Адрес:" in chunk,
            "has_howto": "Как добраться:" in chunk,
        }
    )

print(json.dumps(out, ensure_ascii=False, indent=2))

