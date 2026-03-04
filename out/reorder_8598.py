from pathlib import Path
import re

p = Path(r"C:\SEO\out\post_8598_reorder_src.html")
s = p.read_text(encoding='utf-8')

# SEO description block = infov2 with empty title
m_info = re.search(r'\n?<!-- wp:acf/block-infov2 \{"name":"acf/block-infov2","data":\{"block-title":"","_block-title":"field_64672495910e1","image":"","_image":"field_6466f837084d0","desc":"(?:\\.|[^"])*","_desc":"field_6466f846084d1"\},"align":"wide","mode":"edit"\} /-->\n?', s)
if not m_info:
    raise SystemExit('seo infov2 block not found')
info_block = m_info.group(0)

# Remove from current place
s_without = s[:m_info.start()] + s[m_info.end():]

# Insert before "Наши товары" section (wp:html containing seo-random-products)
m_products = re.search(r'<!-- wp:html -->\s*<section class="seo-random-products"', s_without)
if not m_products:
    raise SystemExit('products section not found')

s_new = s_without[:m_products.start()] + info_block + "\n" + s_without[m_products.start():]

out = Path(r"C:\SEO\out\post_8598_reorder_final.html")
out.write_text(s_new, encoding='utf-8')
print('OK')
