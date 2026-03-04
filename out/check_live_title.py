import re
import urllib.request

url = "https://mosritual.net/cemeteries/akulovskoe-kladbishhe/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")

title = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
meta_desc = re.search(r'<meta[^>]+name="description"[^>]+content="(.*?)"', html, re.I | re.S)
h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)

print("TITLE:", title.group(1).strip() if title else "NONE")
print("H1_COUNT:", len(h1s))
print("H1_1:", re.sub(r"<[^>]+>", "", h1s[0]).strip() if h1s else "NONE")
print("META_DESC:", meta_desc.group(1).strip() if meta_desc else "NONE")

