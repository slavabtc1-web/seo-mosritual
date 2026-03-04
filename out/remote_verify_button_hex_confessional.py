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
        print("HAS_NEW_HEX=" + str("#B3504B" in h))
        print("HAS_OLD_HEX=" + str("#6b4a36" in h))
        print("---")
