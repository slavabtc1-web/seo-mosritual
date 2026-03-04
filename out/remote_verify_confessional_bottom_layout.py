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
        print("HAS_RIGHT_PHONE_BLOCK=" + str("Введите номер телефона и мы Вам перезвоним" in h))
        print("HAS_RIGHT_CALC_BLOCK=" + str("Рассчитать стоимость похорон онлайн" in h))
        print("HAS_HELP_BLOCK=" + str("Помощь специалиста" in h))
        print("HAS_BIG_FORM=" + str("Вызвать ритуального агента" in h))
        core_marker = "Проводы у православных" if "pravoslavnye" in u else "Ритуальный иудейский похоронный обряд" if "iudejjskie" in u else "Порядок мусульманского обряда похорон" if "musulmanskie" in u else "Похороны в Православии"
        pos_core = h.find(core_marker)
        pos_help = h.find("Помощь специалиста")
        print("HELP_AFTER_CORE=" + str(pos_core != -1 and pos_help != -1 and pos_help > pos_core))
        print("---")
