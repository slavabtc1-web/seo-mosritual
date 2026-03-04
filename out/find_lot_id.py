import json
import re
import urllib.parse
import urllib.request

target = "СП/001/34.1/4901"
headers = {
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://mosritual.net/cemeteries/alabushevskoe-kladbishhe/",
    "Origin": "https://mosritual.net",
}
data_base = {"priceTo": "50000000", "priceFrom": "", "cemetery[]": "1", "forAuction[]": "1"}

found = None
for page in range(1, 120):
    url = f"https://mosritual.net/cemetery_data/ajax.php?page={page}"
    data = urllib.parse.urlencode(data_base).encode()
    req = urllib.request.Request(url, data=data, headers=headers)
    txt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    obj = json.loads(txt)
    html = obj.get("html_data", "")
    m = re.search(r"OpenMe\('([0-9]+)'\);\">"+re.escape(target), html)
    if m:
        found = int(m.group(1))
        print("found", found, "page", page)
        break

if not found:
    print("not_found")
