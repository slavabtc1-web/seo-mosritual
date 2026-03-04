from pathlib import Path
import re

src = Path(r"C:\SEO\out\page_10277_fix2_src.html").read_text(encoding='utf-8')

# 1) Insert a WP heading before the gallery block
# Find first gallery block marker
m = re.search(r'\n\s*<!-- wp:acf/block-gallery \{[^\n]*?\} /-->\s*\n', src)
if not m:
    raise SystemExit('gallery block not found')

heading_block = '\n<!-- wp:heading {"level":2} -->\n<h2 class="wp-block-heading">Фотографии кладбища</h2>\n<!-- /wp:heading -->\n'

# Avoid double insert
if 'Фотографии кладбища' not in src[:m.start()+2000]:
    src = src[:m.start()] + heading_block + src[m.start():]

# 2) Strengthen CSS: target real theme wrappers (ACF blocks render without wp-block-* wrappers)
# Locate our <style>...</style> block and inject extra rules near the end.
style_match = re.search(r'<style>\s*[\s\S]*?</style>', src)
if not style_match:
    raise SystemExit('style block not found')

style = style_match.group(0)

# Add rules only once
if 'block-infoV2' not in style:
    inject = "\n".join([
        '',
        '/* Stronger spacing + headings for theme blocks (ACF renders as custom divs) */',
        'body.postid-10277 .entry-content > .block-infoV2,',
        'body.postid-10277 .entry-content > .block-onlyMap,',
        'body.postid-10277 .entry-content > .block-regions,',
        'body.postid-10277 .entry-content > .block-form,',
        'body.postid-10277 .entry-content > .block-packages,',
        'body.postid-10277 .entry-content > .block-gallery {',
        '  margin-top: 20px !important;',
        '  margin-bottom: 20px !important;',
        '}',
        'body.postid-10277 .entry-content .block-infoV2__title,',
        'body.postid-10277 .entry-content .block-onlyMap__text h3,',
        'body.postid-10277 .entry-content .block-regions__title,',
        'body.postid-10277 .entry-content .block-packages__title,',
        'body.postid-10277 .entry-content .block-gallery__title {',
        '  font-size: 38px !important;',
        '  line-height: 1.15 !important;',
        '  font-weight: 700 !important;',
        '}',
        'body.postid-10277 .entry-content .block-onlyMap__text,',
        'body.postid-10277 .entry-content .block-infoV2__body {',
        '  margin-bottom: 0 !important;',
        '}',
    ])
    style = style[:-8] + inject + '\n</style>'

src = src[:style_match.start()] + style + src[style_match.end():]

Path(r"C:\SEO\out\page_10277_fix2_final.html").write_text(src, encoding='utf-8')
print('OK')
