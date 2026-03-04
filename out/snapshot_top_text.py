import re
import urllib.request

slug = "morg-goroda-golicyno"
url = f"https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")

start = html.find("<h1")
end = html.find("Схема проезда")
chunk = html[start:end + 40] if start != -1 and end != -1 else html[:4000]

text = re.sub(r"<script[^>]*>[\s\S]*?</script>", " ", chunk, flags=re.I)
text = re.sub(r"<style[^>]*>[\s\S]*?</style>", " ", text, flags=re.I)
text = re.sub(r"<[^>]+>", "\n", text)
text = re.sub(r"\n+", "\n", text)
print(text.encode("unicode_escape").decode("ascii")[:12000])

