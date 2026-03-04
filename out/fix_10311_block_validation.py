from pathlib import Path
import re

p = Path(r"C:\SEO\out\post_10311_debug.html")
s = p.read_text(encoding='utf-8')

# Fix scoped selectors to this page id
s = s.replace('postid-8598', 'postid-10311').replace('page-id-8598', 'page-id-10311')

# Replace Gutenberg button block with safe HTML block to avoid block validation mismatch
button_pattern = re.compile(
    r'<!-- wp:buttons \{"layout":\{"type":"flex","justifyContent":"center"\}\} -->\s*'
    r'<div class="wp-block-buttons">\s*'
    r'<!-- wp:button \{[\s\S]*?\} -->\s*'
    r'<div class="wp-block-button"><a class="wp-block-button__link[\s\S]*?</a></div>\s*'
    r'<!-- /wp:button -->\s*'
    r'</div>\s*'
    r'<!-- /wp:buttons -->',
    re.S,
)

replacement = (
    '<!-- wp:html -->\n'
    '<div style="display:flex; justify-content:center; margin:14px 0;">'
    '<a href="tel:+74952913351" '
    'style="display:inline-block; border-radius:6px; padding:14px 24px; background-color:#b9544e; border:1px solid #b9544e; color:#ffffff; text-decoration:none; font-weight:700; font-size:36px; line-height:1.15;">'
    'Организовать похороны на кладбище Акуловское'
    '</a></div>\n'
    '<!-- /wp:html -->'
)

s, n = button_pattern.subn(replacement, s, count=1)
if n == 0:
    raise SystemExit('button block not found for replacement')

out = Path(r"C:\SEO\out\post_10311_fixed_blocks.html")
out.write_text(s, encoding='utf-8')
print('OK')
