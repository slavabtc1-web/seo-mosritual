import json
import pathlib
import re

path = pathlib.Path(r"C:\SEO\out\_mos_place_5321037.html")
s = path.read_text(encoding="utf-8", errors="ignore")
m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', s, re.S)
print("has_next", bool(m))
if m:
    d = json.loads(m.group(1))
    p = d.get("props", {}).get("pageProps", {}).get("initialState", {}).get("Place", {})
    print("keys", sorted(p.keys()))
    photos = p.get("photos") or []
    print("photos", photos)
    print("photo_ids", [x.get("id") for x in photos])
    print("photo_types", [x.get("typeId") for x in photos])
    print("has_urls", any("url" in x for x in photos))
