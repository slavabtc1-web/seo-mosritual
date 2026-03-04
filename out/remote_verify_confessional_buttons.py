#!/usr/bin/env python3
import urllib.request


urls = [
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/",
]


for u in urls:
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=50) as r:
        h = r.read().decode("utf-8", errors="replace")
        print("URL=" + u)
        print("STATUS=" + str(r.getcode()))
        print("HAS_SERVICES_TITLE=" + str("Полезные разделы сервиса" in h))
        print("HAS_THEME_TITLE=" + str("Рекомендуем по теме" in h))
        print("HAS_GRID_3=" + str("grid-template-columns:repeat(3" in h))
        print("HAS_BROWN_BTN=" + str("background:#6b4a36" in h))
        print("HAS_AGENT_BTN=" + str("Ритуальный агент" in h))
        print("---")
