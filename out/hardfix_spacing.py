from pathlib import Path
import re

p = Path(r"C:\SEO\out\page_10277_spacing_hardfix_source.html")
s = p.read_text(encoding="utf-8")

# Normalize custom sections inline margins to the same value
s = re.sub(r'<section class="seo-random-products" style="[^"]*"', '<section class="seo-random-products" style="margin:20px 0;"', s)
s = re.sub(r'<section class="seo-services-links" style="[^"]*"', '<section class="seo-services-links" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;"', s)
s = re.sub(r'<section class="seo-cemetery-links" style="[^"]*"', '<section class="seo-cemetery-links" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;"', s)
s = re.sub(r'<section class="seo-faq-bottom" style="[^"]*"', '<section class="seo-faq-bottom" style="margin:20px 0; padding:24px 26px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;"', s)

# Remove previous spacing style blocks injected by us (if multiple)
s = re.sub(r'<!-- wp:html -->\s*<style>[\s\S]*?body\.postid-10277[\s\S]*?</style>\s*<!-- /wp:html -->\s*', '', s, flags=re.S)

# Add one strict, unified spacing style block
strict_style = (
    '<!-- wp:html -->\n'
    '<style>\n'
    'body.postid-10277 .entry-content > *,\n'
    'body.postid-10277 .post-content > *,\n'
    'body.postid-10277 article > * {\n'
    '  margin-top: 20px !important;\n'
    '  margin-bottom: 20px !important;\n'
    '}\n'
    'body.postid-10277 .entry-content > :first-child,\n'
    'body.postid-10277 .post-content > :first-child,\n'
    'body.postid-10277 article > :first-child {\n'
    '  margin-top: 0 !important;\n'
    '}\n'
    'body.postid-10277 .entry-content > :last-child,\n'
    'body.postid-10277 .post-content > :last-child,\n'
    'body.postid-10277 article > :last-child {\n'
    '  margin-bottom: 0 !important;\n'
    '}\n'
    '/* Keep internal card/grid spacing untouched */\n'
    'body.postid-10277 .seo-random-products * { box-sizing: border-box; }\n'
    '</style>\n'
    '<!-- /wp:html -->\n'
)

# insert after top block
m = re.search(r'<!-- wp:acf/block-infov2 \{"name":"acf/block-infov2","data":\{"block-title":"Кладбище Губцево"[\s\S]*?\} /-->', s, flags=re.S)
if not m:
    raise SystemExit('top block not found for style insert')
s = s[:m.end()] + '\n\n' + strict_style + '\n' + s[m.end():]

out = Path(r"C:\SEO\out\page_10277_spacing_hardfix_final.html")
out.write_text(s, encoding='utf-8')
print('OK')
