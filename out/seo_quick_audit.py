import re
import urllib.request

url = "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/cherkizovskoe-kladbishhe/"
html = urllib.request.urlopen(
    urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
    timeout=25,
).read().decode("utf-8", "ignore")


def first(pattern: str) -> str:
    m = re.search(pattern, html, flags=re.I | re.S)
    return m.group(1).strip() if m else ""


title = first(r"<title>(.*?)</title>")
desc = first(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']')
canon = first(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\'](.*?)["\']')
h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", html, flags=re.I | re.S)
h2s = re.findall(r"<h2[^>]*>(.*?)</h2>", html, flags=re.I | re.S)
faq_markers = len(re.findall(r"seo-faq-bottom|FAQPage|application/ld\+json", html, flags=re.I))
internal_links = len(re.findall(r'href=["\']https://mosritual.net/', html, flags=re.I))
word_count = len(re.sub(r"<[^>]+>", " ", html).split())

def text(x: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()

print("URL=", url)
print("TITLE_LEN=", len(title))
print("DESC_LEN=", len(desc))
print("CANONICAL=", canon)
print("H1_COUNT=", len(h1s))
print("H2_COUNT=", len(h2s))
print("FAQ_MARKERS=", faq_markers)
print("INTERNAL_LINKS=", internal_links)
print("WORD_COUNT_APPROX=", word_count)
safe_h1 = (text(h1s[0]) if h1s else "").encode("unicode_escape").decode()
safe_h2 = (" | ".join(text(x) for x in h2s[:8])).encode("unicode_escape").decode()
print("H1=", safe_h1)
print("H2_SAMPLE=", safe_h2)
