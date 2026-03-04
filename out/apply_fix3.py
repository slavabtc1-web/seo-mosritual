from pathlib import Path
import re

p = Path(r"C:\SEO\out\page_10277_verify_after_content.html")
s = p.read_text(encoding='utf-8')

m = re.search(r'<style>\s*[\s\S]*?</style>', s)
if not m:
    raise SystemExit('style not found')

style = m.group(0)
if 'Absolute fallback selectors' not in style:
    inject = "\n".join([
        '',
        '/* Absolute fallback selectors: theme renders ACF as .block-* (not wp-block-*) */',
        'body.postid-10277 .block-infoV2,',
        'body.postid-10277 .block-onlyMap,',
        'body.postid-10277 .block-regions,',
        'body.postid-10277 .block-form,',
        'body.postid-10277 .block-packages,',
        'body.postid-10277 .block-gallery,',
        'body.postid-10277 .seo-random-products,',
        'body.postid-10277 .seo-services-links,',
        'body.postid-10277 .seo-cemetery-links,',
        'body.postid-10277 .seo-faq-bottom {',
        '  margin-top: 20px !important;',
        '  margin-bottom: 20px !important;',
        '}',
        'body.postid-10277 .block-title,',
        'body.postid-10277 h1,',
        'body.postid-10277 h2,',
        'body.postid-10277 h3,',
        'body.postid-10277 .wp-block-heading,',
        'body.postid-10277 .block-onlyMap__text h3 {',
        '  font-size: 38px !important;',
        '  line-height: 1.15 !important;',
        '  font-weight: 700 !important;',
        '}',
        '/* Keep small UI headings intact */',
        'body.postid-10277 h6 {',
        '  font-size: inherit !important;',
        '  line-height: inherit !important;',
        '  font-weight: inherit !important;',
        '}',
    ])
    style = style[:-8] + inject + '\n</style>'

s = s[:m.start()] + style + s[m.end():]

out = Path(r"C:\SEO\out\page_10277_fix3_final.html")
out.write_text(s, encoding='utf-8')
print('OK')
