from pathlib import Path
import json
import re
from html import unescape

src = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\page_10277_cards_fix_source.html")
text = src.read_text(encoding="utf-8")
products = json.loads(Path(r"C:\SEO\out\picked_products.json").read_text(encoding="utf-8-sig"))

accent = "#8f3f3a"
cards = []
for p in products:
    title = unescape(p.get("title",""))
    cat = p.get("category_name","")
    url = p.get("url","#")
    img = p.get("image","")
    price_raw = (p.get("price") or "").strip()
    price = "Цена по запросу" if (not price_raw or price_raw == "0") else f"от {price_raw} руб."
    cards.append(
        f"<article style=\"flex:0 0 220px; background:#fff; border:1px solid #d9d9d9; border-radius:8px; overflow:hidden;\">"
        f"<a href=\"{url}\" style=\"display:block; text-decoration:none; color:#2f2f2f;\">"
        f"<div style=\"height:150px; display:flex; align-items:center; justify-content:center; background:#fff; border-bottom:1px solid #eee;\">"
        f"<img src=\"{img}\" alt=\"{title}\" style=\"max-width:100%; max-height:140px; object-fit:contain;\"/>"
        f"</div>"
        f"<div style=\"padding:10px 12px;\">"
        f"<div style=\"font-size:13px; line-height:1.35; color:#777; margin-bottom:4px;\">{cat}</div>"
        f"<div style=\"font-size:18px; line-height:1.3; color:{accent}; font-weight:700; margin-bottom:6px;\">{title}</div>"
        f"<div style=\"font-size:16px; line-height:1.35; color:{accent}; text-decoration:underline;\">{price}</div>"
        f"</div></a>"
        f"<a href=\"{url}\" style=\"display:block; text-align:center; padding:10px 12px; background:#b9544e; color:#fff; text-decoration:none; font-size:16px; font-weight:700;\">Заказать</a>"
        f"</article>"
    )

block = (
    "<!-- wp:html -->\n"
    f"<section class=\"seo-random-products\" style=\"margin:20px 0 10px;\">"
    f"<h2 style=\"margin:0 0 12px; font-size:52px; line-height:1.15; color:#2b2b2b;\">ВЫЗОВ РИТУАЛЬНОГО АГЕНТА</h2>"
    f"<div style=\"display:flex; gap:14px; overflow-x:auto; overflow-y:hidden; padding:4px 2px 10px;\">"
    + "".join(cards)
    + "</div></section>\n"
    "<!-- /wp:html -->"
)

new_text, cnt = re.subn(r"<!-- wp:acf/block-any-items \{[\s\S]*?\} /-->", block, text, count=1, flags=re.S)
if cnt != 1:
    raise SystemExit(f"replace failed: {cnt}")

out = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\page_10277_cards_scroll_final.html")
out.write_text(new_text, encoding="utf-8")
print("OK")
