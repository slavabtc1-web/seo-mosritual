from pathlib import Path
import re

p = Path(r"C:\SEO\out\page_10277_titles_source.html")
s = p.read_text(encoding="utf-8")

# 1) Rename products block title to "Наши товары"
s, c1 = re.subn(r'(<section class="seo-random-products"[^>]*>\s*<h2[^>]*>)([^<]*)(</h2>)', r'\1Наши товары\3', s, count=1, flags=re.S)

# 2) Insert heading above ACF order form block
heading_block = '<!-- wp:heading {"level":3} --><h3 class="wp-block-heading">Вызов ритуального агента</h3><!-- /wp:heading -->\n'
if 'Вызов ритуального агента</h3>' not in s:
    s, c2 = re.subn(r'(<!-- wp:acf/block-form \{[\s\S]*?\} /-->)', heading_block + r'\1', s, count=1, flags=re.S)
else:
    c2 = 1

if c1 != 1:
    raise SystemExit(f'products heading replacement failed: {c1}')
if c2 != 1:
    raise SystemExit(f'form heading insertion failed: {c2}')

out = Path(r"C:\SEO\out\page_10277_titles_final.html")
out.write_text(s, encoding="utf-8")
print('OK')
