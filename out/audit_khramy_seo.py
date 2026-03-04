import json
import re
import urllib.request


URL = "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/khramy/"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")


def get(pattern: str, html: str) -> str:
    m = re.search(pattern, html, flags=re.I | re.S)
    return m.group(1).strip() if m else ""


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    h = fetch(URL)
    title = get(r"<title>(.*?)</title>", h)
    desc = get(r"<meta\s+name=\"description\"\s+content=\"(.*?)\"", h)
    robots = get(r"<meta\s+name=\"robots\"\s+content=\"(.*?)\"", h)
    canonical = get(r"<link\s+rel=\"canonical\"\s+href=\"(.*?)\"", h)
    h1 = [clean(x) for x in re.findall(r"<h1[^>]*>(.*?)</h1>", h, flags=re.I | re.S)]
    h2 = [clean(x) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", h, flags=re.I | re.S)]
    jsonld_count = len(re.findall(r"application/ld\+json", h, flags=re.I))
    faq_markers = bool(re.search(r"FAQPage|acceptedAnswer|mainEntity", h, flags=re.I))
    itemlist_markers = bool(re.search(r"ItemList|ListItem", h, flags=re.I))
    has_data_url = "khramy_dataset.json" in h
    has_type_filter = "typeSelect" in h
    html_bytes = len(h.encode("utf-8"))
    text_words = len(re.findall(r"\w+", clean(h), flags=re.U))
    has_helpful_links = all(
        x in h
        for x in (
            "morgi-moskvy",
            "krematorii-moskvy",
            "kladbishha-moskvy",
        )
    )

    print(json.dumps({
        "title": title,
        "title_len": len(title),
        "description_len": len(desc),
        "robots": robots,
        "canonical": canonical,
        "h1_count": len(h1),
        "h1": h1[:3],
        "h2_count": len(h2),
        "h2_top": h2[:10],
        "jsonld_count": jsonld_count,
        "faq_markers": faq_markers,
        "itemlist_markers": itemlist_markers,
        "has_data_url": has_data_url,
        "has_type_filter": has_type_filter,
        "html_bytes": html_bytes,
        "text_words": text_words,
        "has_helpful_links": has_helpful_links,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

