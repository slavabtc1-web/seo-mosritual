from pathlib import Path
import re

p = Path(r"C:\SEO\out\post_8635_src.html")
s = p.read_text(encoding='utf-8')

# Insert heading before gallery
m = re.search(r'\n\s*<!-- wp:acf/block-gallery \{[^\n]*?\} /-->\s*\n', s)
if not m:
    raise SystemExit('gallery block not found')

heading_block = '\n<!-- wp:heading {"level":2} -->\n<h2 class="wp-block-heading">Фотографии кладбища</h2>\n<!-- /wp:heading -->\n'

# Avoid duplicates
if 'Фотографии кладбища' not in s:
    s = s[:m.start()] + heading_block + s[m.start():]

out = Path(r"C:\SEO\out\post_8635_with_photos_heading.html")
out.write_text(s, encoding='utf-8')
print('OK')
