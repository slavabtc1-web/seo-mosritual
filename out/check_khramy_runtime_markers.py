import re
import urllib.request

URL = "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/khramy/"

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")

print("script_src:", bool(re.search(r'<script src="https://api-maps\.yandex\.ru/2\.1/\?lang=ru_RU"></script>', html)))
print("bootstrap_call:", bool(re.search(r"bootstrap\(\);", html)))
print("cards_id:", 'id="cards"' in html)
print("inline_script_count:", len(re.findall(r"<script", html, flags=re.I)))
print("has_data_url_marker:", "const DATA_URL" in html and "khramy_dataset.json" in html)

i = html.find("const DATA_URL")
if i != -1:
    print("--- DATA SNIPPET START ---")
    print(html[max(0, i - 180): i + 300])
    print("--- DATA SNIPPET END ---")

