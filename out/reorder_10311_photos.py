from pathlib import Path
import re

p = Path(r"C:\SEO\out\post_10311_reorder_src.html")
s = p.read_text(encoding='utf-8')

# Capture photos heading + gallery block as one chunk
pat_photos = re.compile(
    r'\n?<!-- wp:heading \{"level":2\} -->\s*<h2 class="wp-block-heading">Фотографии кладбища</h2>\s*<!-- /wp:heading -->\s*\n\s*<!-- wp:acf/block-gallery \{[\s\S]*?\} /-->\n?',
    re.S,
)
m = pat_photos.search(s)
if not m:
    raise SystemExit('photos chunk not found')
photos_chunk = m.group(0)

# Remove chunk from current location
s2 = s[:m.start()] + s[m.end():]

# Insert before seo description infov2 (blank title block)
pat_desc = re.compile(r'<!-- wp:acf/block-infov2 \{"name":"acf/block-infov2","data":\{"block-title":"","_block-title":"field_64672495910e1"')
md = pat_desc.search(s2)
if not md:
    raise SystemExit('description infov2 block not found')

s3 = s2[:md.start()] + photos_chunk + "\n" + s2[md.start():]

Path(r"C:\SEO\out\post_10311_reorder_final.html").write_text(s3, encoding='utf-8')
print('OK')
