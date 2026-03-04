import re
import urllib.request

url = "https://mosritual.net/cemeteries/akulovskoe-kladbishhe/?nocache=8"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")

scripts = re.findall(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, re.I | re.S)
print("LD_JSON_COUNT:", len(scripts))
print("FAQPAGE_COUNT:", html.count("FAQPage"))
print("BREADCRUMB_COUNT:", html.count("BreadcrumbList"))
print("PLACE_OR_CEM_COUNT:", html.count('"@type":"Place"') + html.count("Cemetery") + html.count("additionalType"))

