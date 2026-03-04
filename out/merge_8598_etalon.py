from pathlib import Path
import re

etalon = Path(r"C:\SEO\out\post_10277_etalon_src.html").read_text(encoding='utf-8')
target = Path(r"C:\SEO\out\post_8598_current_src.html").read_text(encoding='utf-8')

m_top = re.search(r'^(<!-- wp:acf/block-infov2 \{[\s\S]*?\} /-->)', target)
m_map = re.search(r'(<!-- wp:acf/block-only-map \{[\s\S]*?\} /-->)', target)
m_place = re.search(r'(<!-- wp:acf/block-place-layout-2 \{[\s\S]*?\} /-->)', target)
if not (m_top and m_map and m_place):
    raise SystemExit('required target blocks not found')

top_block = m_top.group(1)
map_block = m_map.group(1)
place_block = m_place.group(1)

etalon = re.sub(r'^(<!-- wp:acf/block-infov2 \{[\s\S]*?\} /-->)', lambda _: top_block, etalon, count=1)
etalon = re.sub(r'<!-- wp:acf/block-only-map \{[\s\S]*?\} /-->', lambda _: map_block, etalon, count=1)
etalon = re.sub(r'<!-- wp:acf/block-place-layout-2 \{[\s\S]*?\} /-->', lambda _: place_block, etalon, count=1)

etalon = etalon.replace('postid-10277', 'postid-8598').replace('page-id-10277', 'page-id-8598')
etalon = etalon.replace('Организовать похороны на кладбище Губцево', 'Организовать похороны на кладбище Акуловское')

Path(r"C:\SEO\out\post_8598_etalon_merged.html").write_text(etalon, encoding='utf-8')
print('OK')
