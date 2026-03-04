#!/usr/bin/env python3
import re
import urllib.request


url = "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=60) as r:
    html = r.read().decode("utf-8", errors="replace")
    status = r.getcode()

title = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)
meta = re.search(r"<meta[^>]*name=[\"']description[\"'][^>]*content=[\"'](.*?)[\"']", html, re.I | re.S)

print("STATUS=" + str(status))
print("TITLE=" + (title.group(1).strip() if title else ""))
print("H1=" + (re.sub(r"<[^>]+>", "", h1.group(1)).strip() if h1 else ""))
print("META_LEN=" + str(len(meta.group(1).strip()) if meta else 0))
print("H2_COUNT=" + str(len(re.findall(r"<h2[^>]*>", html, re.I))))
print("H3_COUNT=" + str(len(re.findall(r"<h3[^>]*>", html, re.I))))
print("FAQ_SCHEMA=" + str(html.count("FAQPage")))
print("HAS_STEPS=" + str("Как оформить место при смерти родственника: пошагово" in html))
print("HAS_DOCS=" + str("Документы и проверки перед оформлением" in html))
print("HAS_DATE=" + str("Дата обновления:" in html))
print("DATE_AT_END=" + str("Дата обновления:" in html[-260:]))
print("HAS_OLD_TYPOS=" + str(("настурлении" in html) or ("получитьбесплатное" in html) or ("в течении" in html)))
