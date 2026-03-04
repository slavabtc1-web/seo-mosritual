import re
import urllib.request


url = "https://mosritual.net/cemeteries/akulovskoe-kladbishhe/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")

h1 = re.findall(r"<h1\b[^>]*>(.*?)</h1>", html, flags=re.I | re.S)
print("H1_COUNT:", len(h1))
print("HAS_LD_JSON:", "application/ld+json" in html)
print("HAS_FAQPAGE:", "FAQPage" in html)
print("HAS_BREADCRUMB:", "BreadcrumbList" in html)
print(
    "HAS_CEMETERY_OR_PLACE:",
    ("Cemetery" in html) or ("additionalType" in html) or ('"@type":"Place' in html),
)

