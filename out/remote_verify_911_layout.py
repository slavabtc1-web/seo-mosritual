#!/usr/bin/env python3
import urllib.request


url = "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=50) as resp:
    html = resp.read().decode("utf-8", errors="replace")
    print("STATUS=" + str(resp.getcode()))

checks = [
    "Поддержка специалиста 24/7",
    "Полезные разделы сервиса",
    "Рекомендуем по теме",
    "Дата обновления:",
    "Похороны в Православии",
]
for c in checks:
    print(c + "=" + str(c in html))

idx_cards = html.find("Похороны в Православии")
idx_help = html.find("Поддержка специалиста 24/7")
print("CARDS_BEFORE_HELP=" + str(idx_cards != -1 and idx_cards < idx_help))
print("POS_CARDS=" + str(idx_cards))
print("POS_HELP=" + str(idx_help))
print("FAQ_SCHEMA_COUNT=" + str(html.count("FAQPage")))
