#!/usr/bin/env python3
import re
import sys
import urllib.request

URL = "https://mosritual.net/poleznaya-informaciya/dopolnitelnaya-informaciya/ritualnoe-moshennichestvo/"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")

title = re.search(r"<title[^>]*>([^<]+)</title>", html, re.I)
desc = re.search(r'name="description" content="([^"]+)"', html, re.I)
canon = re.search(r'rel="canonical" href="([^"]+)"', html, re.I)
h1 = len(re.findall(r"<h1\\b", html, re.I))
h2 = len(re.findall(r"<h2\\b", html, re.I))

needles = [
    "/neobkhodimye-dokumenty-na-pogrebenie/",
    "/gorodskie-uchrezhdeniya/",
    "/morgi-moskvy/",
    "/krematorii-moskvy/",
    "/organizacija-pohoron/",
    "/ritualnyjj-agent/",
]
links_found = sum(1 for n in needles if n in html)

print("URL:", URL)
print("TITLE:", title.group(1).strip() if title else "")
print("DESC:", desc.group(1).strip() if desc else "")
print("CANON:", canon.group(1).strip() if canon else "")
print("H1:", h1)
print("H2:", h2)
print("FAQ_SCHEMA:", html.count("FAQPage"))
print("FAQ_HEADING:", html.lower().count("часто задаваемые вопросы"))
print("MOJIBAKE:", ("Ð" in html or "Ñ" in html))
print("INTERNAL_LINKS_FOUND:", links_found)
