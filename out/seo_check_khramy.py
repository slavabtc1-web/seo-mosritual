import re
import urllib.request


URL = "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/khramy/"


def get(pattern: str, html: str) -> str:
    m = re.search(pattern, html, flags=re.I | re.S)
    return m.group(1).strip() if m else ""


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")

print("title=", get(r"<title>(.*?)</title>", html))
print("description=", get(r"<meta\s+name=\"description\"\s+content=\"(.*?)\"", html))
print("robots=", get(r"<meta\s+name=\"robots\"\s+content=\"(.*?)\"", html))
print("canonical=", get(r"<link\s+rel=\"canonical\"\s+href=\"(.*?)\"", html))

h1 = [clean(x) for x in re.findall(r"<h1[^>]*>(.*?)</h1>", html, flags=re.I | re.S)]
h2 = [clean(x) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", html, flags=re.I | re.S)]
print("h1_count=", len(h1))
print("h1=", h1[:6])
print("h2_count=", len(h2))
print("h2=", h2[:10])

print("jsonld=", len(re.findall(r"application/ld\+json", html, flags=re.I)))
print("faq_markers=", bool(re.search(r"FAQPage|acceptedAnswer|mainEntity", html, flags=re.I)))
