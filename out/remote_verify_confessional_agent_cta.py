#!/usr/bin/env python3
import urllib.request


URLS = [
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/",
]


for u in URLS:
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=50) as r:
        h = r.read().decode("utf-8", errors="replace")
        print("URL=" + u)
        print("STATUS=" + str(r.getcode()))
        print("HAS_BIG_FORM=" + str("Вызвать ритуального агента" in h))
        print("HAS_RIGHT_PHONE_BLOCK=" + str("Введите номер телефона и мы Вам перезвоним" in h))
        print("HAS_RIGHT_CALC_BLOCK=" + str("Рассчитать стоимость похорон онлайн" in h))
        print("HAS_FORM_SEND_BTN=" + str("вызвать агента" in h))
        print("---")
