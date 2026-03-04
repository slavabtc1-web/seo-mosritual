import re
import sys
import urllib.request


def audit(url: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    h = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    h1_start = h.find("<h1")
    map_start = h.find("\u0421\u0445\u0435\u043c\u0430 \u043f\u0440\u043e\u0435\u0437\u0434\u0430")  # Схема проезда
    top = h[h1_start:map_start] if h1_start != -1 and map_start > h1_start else h[:12000]
    phone_main = re.findall(r"\+7\s*\(495\)\s*291.33.51", h)
    phone_top = re.findall(r"\+7\s*\(495\)\s*291.33.51", top)
    canon = re.search(r'rel="canonical" href="([^"]+)"', h)
    meta_t = re.search(r'<title[^>]*>([^<]+)</title>', h, re.I)
    meta_d = re.search(r'name="description" content="([^"]+)"', h, re.I)
    robots = re.search(r'name="robots" content="([^"]+)"', h, re.I)

    issues = []
    if len(phone_top) > 1:
        issues.append(f"ISSUE: phone 291-33-51 appears {len(phone_top)}x in top block (above map) — should be 1x")
    if not re.search(r'<h2', h):
        issues.append("ISSUE: No H2 found")
    if not canon:
        issues.append("ISSUE: No canonical tag")
    if not meta_d:
        issues.append("ISSUE: No meta description")
    faq = len(re.findall(r'class="seo-faq-bottom"', h))
    if faq != 1:
        issues.append(f"ISSUE: FAQ blocks = {faq} (should be 1)")
    links = len(re.findall(r'class="seo-services-links"', h))
    if links != 1:
        issues.append(f"ISSUE: Links blocks = {links} (should be 1)")
    if not re.findall(r"/wp-json/mos/v1/random-products", h):
        issues.append("ISSUE: Products block missing")
    if "<img" not in top:
        issues.append("ISSUE: No photo in top block")

    print("=" * 60)
    print("SEO AUDIT:", url)
    print("=" * 60)
    print(f"H1: {len(re.findall(r'<h1', h))}  H2: {len(re.findall(r'<h2', h))}")
    print(f"Title:     {(meta_t.group(1).strip()[:100] if meta_t else 'MISSING')}")
    print(f"Meta desc: {(meta_d.group(1).strip()[:100] if meta_d else 'MISSING')}")
    print(f"Canonical: {canon.group(1) if canon else 'MISSING'}")
    print(f"Robots:    {robots.group(1) if robots else 'not set (indexable)'}")
    print(f"LD+JSON:   {len(re.findall(r'application/ld+json', h))} blocks")
    print(f"FAQ:       {faq}  Links: {links}  Products: {len(re.findall(r'/wp-json/mos/v1/random-products', h))}")
    print(f"Phone 291-33-51 on page: {len(phone_main)}x  |  in top block: {len(phone_top)}x")
    print(f"Top block: img={('<img' in top)} addr={'Адрес:' in top} howto={'Как добраться:' in top}")
    print()
    if issues:
        print("ISSUES FOUND:")
        for i in issues:
            print(" ", i)
    else:
        print("No critical issues found.")
    print("=" * 60)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    audit(sys.argv[1] if len(sys.argv) > 1 else
          "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-mozhajjsk/")
