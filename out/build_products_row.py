from pathlib import Path
import json, re
from html import unescape

src = Path(r"C:\SEO\out\page_10277_products_row_source.html")
text = src.read_text(encoding="utf-8")
products = json.loads(Path(r"C:\SEO\out\picked_products_row.json").read_text(encoding="utf-8-sig"))
accent = "#8f3f3a"

cards = []
for p in products:
    title = unescape(p.get('title','')).strip()
    cat = p.get('category_name','').strip()
    url = p.get('url','#').strip()
    img = p.get('image','').strip()
    price_raw = (p.get('price') or '').strip()
    price = "Цена по запросу" if (not price_raw or price_raw == '0') else f"от {price_raw} руб."

    card = (
        f"<article style=\"flex:0 0 185px; background:#fff; border:1px solid #d9d9d9; border-radius:8px; overflow:hidden; display:flex; flex-direction:column;\">"
        f"<a href=\"{url}\" style=\"display:flex; flex-direction:column; text-decoration:none; color:#2f2f2f; flex:1;\">"
        f"<div style=\"height:120px; display:flex; align-items:center; justify-content:center; background:#fff; border-bottom:1px solid #eee;\">"
        f"<img src=\"{img}\" alt=\"{title}\" loading=\"lazy\" style=\"max-width:100%; max-height:110px; object-fit:contain;\"/>"
        f"</div>"
        f"<div style=\"padding:8px 10px; display:flex; flex-direction:column; gap:4px;\">"
        f"<div style=\"font-size:12px; line-height:1.3; color:#777;\">{cat}</div>"
        f"<div style=\"font-size:14px; line-height:1.25; color:{accent}; font-weight:700; min-height:54px; max-height:54px; overflow:hidden;\">{title}</div>"
        f"<div style=\"font-size:13px; line-height:1.3; color:{accent}; text-decoration:underline; min-height:18px;\">{price}</div>"
        f"</div></a>"
        f"<a href=\"{url}\" style=\"display:block; text-align:center; padding:9px 10px; background:#b9544e; color:#fff; text-decoration:none; font-size:14px; font-weight:700;\">Заказать</a>"
        f"</article>"
    )
    cards.append(card)

block = (
    "<!-- wp:html -->\n"
    "<section class=\"seo-random-products\" style=\"margin:18px 0 10px;\">"
    "<h2 style=\"margin:0 0 10px; font-size:38px; line-height:1.15; color:#2b2b2b;\">ВЫЗОВ РИТУАЛЬНОГО АГЕНТА</h2>"
    "<div style=\"display:flex; gap:10px; overflow-x:auto; overflow-y:hidden; padding:3px 2px 8px; scroll-behavior:smooth;\">"
    + "".join(cards)
    + "</div>"
    "</section>\n"
    "<!-- /wp:html -->"
)

# replace existing ACF product block OR existing seo-random-products block
new_text, c1 = re.subn(r'<!-- wp:acf/block-any-items \{[\s\S]*?\} /-->', block, text, count=1, flags=re.S)
if c1 == 0:
    new_text, c2 = re.subn(r'<!-- wp:html -->\s*<section class="seo-random-products"[\s\S]*?<!-- /wp:html -->', block, text, count=1, flags=re.S)
    if c2 == 0:
        raise SystemExit('no product block found')

out = Path(r"C:\SEO\out\page_10277_products_row_final.html")
out.write_text(new_text, encoding='utf-8')
print('OK')
