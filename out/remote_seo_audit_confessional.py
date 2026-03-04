#!/usr/bin/env python3
import re
import urllib.request


URLS = [
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/",
    "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/",
]


def one(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.I | re.S)
    return m.group(1).strip() if m else ""


for url in URLS:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        html = r.read().decode("utf-8", errors="replace")
        status = r.getcode()

    title = one(r"<title>(.*?)</title>", html)
    h1 = re.sub(r"<[^>]+>", "", one(r"<h1[^>]*>(.*?)</h1>", html))
    meta = one(r"<meta[^>]*name=[\"']description[\"'][^>]*content=[\"'](.*?)[\"']", html)
    canonical = one(r"<link[^>]*rel=[\"']canonical[\"'][^>]*href=[\"'](.*?)[\"']", html)
    robots = one(r"<meta[^>]*name=[\"']robots[\"'][^>]*content=[\"'](.*?)[\"']", html)

    h2_count = len(re.findall(r"<h2[^>]*>", html, re.I))
    h3_count = len(re.findall(r"<h3[^>]*>", html, re.I))
    faq_schema_count = html.count("FAQPage")
    internal_links = len(re.findall(r'href=["\']https://mosritual.net/', html, re.I))
    word_count_approx = len(re.findall(r"[A-Za-zА-Яа-яЁё]{3,}", re.sub(r"<[^>]+>", " ", html)))

    print("URL=" + url)
    print("STATUS=" + str(status))
    print("TITLE_LEN=" + str(len(title)))
    print("H1_LEN=" + str(len(h1)))
    print("META_LEN=" + str(len(meta)))
    print("HAS_CANONICAL=" + str(bool(canonical)))
    print("ROBOTS=" + (robots if robots else "none"))
    print("H2=" + str(h2_count) + " H3=" + str(h3_count))
    print("FAQ_SCHEMA=" + str(faq_schema_count))
    print("INTERNAL_LINKS=" + str(internal_links))
    print("WORD_COUNT_APPROX=" + str(word_count_approx))
    print("HAS_UPDATED_DATE=" + str("Дата обновления:" in html))
    print("HAS_AGENT_CTA=" + str("Вызвать ритуального агента" in html))
    print("HAS_U_ESCAPES=" + str(("u003c" in html) or ("u0022" in html)))
    print("---")
