from pathlib import Path
import re

p = Path(r"C:\SEO\out\post_10311_current_for_gallery_fix.html")
s = p.read_text(encoding='utf-8')

new_block = '<!-- wp:acf/block-gallery {"name":"acf/block-gallery","data":{"gallery":["8599"],"_gallery":"field_64663079f848a"},"align":"wide","mode":"edit"} /-->'

s2, n = re.subn(r'<!-- wp:acf/block-gallery \{[\s\S]*?\} /-->', new_block, s, count=1)
if n == 0:
    raise SystemExit('gallery block not found')

Path(r"C:\SEO\out\post_10311_gallery_fixed.html").write_text(s2, encoding='utf-8')
print('OK')
