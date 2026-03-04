#!/usr/bin/env python3
import re
import urllib.request


URLS = [
    "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/adresa-pfr-moskvy/",
    "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/ovd-moskvy/",
    "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/polikliniki-moskvy/",
]


def check(url: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        code = resp.getcode()
    title = ""
    m = re.search(r"<title>(.*?)</title>", body, re.I | re.S)
    if m:
        title = re.sub(r"\s+", " ", m.group(1)).strip()
    meta_count = len(re.findall(r'<meta[^>]*name=["\']description["\']', body, re.I))
    canon_count = len(re.findall(r'<link[^>]*rel=["\']canonical["\']', body, re.I))
    faq_schema = body.count("FAQPage")
    has_help = "Помощь специалиста" in body
    has_links = ("Юридическое сопровождение" in body) and ("Пакеты услуг" in body)
    has_mojibake = ("Ð" in body) or ("Ñ" in body)

    print(f"URL={url}")
    print(f"STATUS={code}")
    print(f"TITLE={title}")
    print(f"META_DESC_COUNT={meta_count}")
    print(f"CANONICAL_COUNT={canon_count}")
    print(f"FAQ_SCHEMA_COUNT={faq_schema}")
    print(f"HAS_HELP={has_help}")
    print(f"HAS_LINKS={has_links}")
    print(f"HAS_MOJIBAKE={has_mojibake}")
    print("---")


if __name__ == "__main__":
    for u in URLS:
        try:
            check(u)
        except Exception as e:
            print(f"URL={u}")
            print(f"ERROR={e}")
            print("---")
