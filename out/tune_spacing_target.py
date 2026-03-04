from pathlib import Path

p = Path(r"C:\SEO\out\page_10277_spacing_target_fix.html")
s = p.read_text(encoding='utf-8')

s = s.replace(
    'body.postid-10277 .entry-content .wp-block-heading {\n  margin-top: 0 !important;\n  margin-bottom: 0 !important;\n}',
    'body.postid-10277 .entry-content .wp-block-heading {\n  margin-top: 0 !important;\n  margin-bottom: 0 !important;\n}\nbody.postid-10277 .entry-content > .wp-block-heading {\n  margin-top: 14px !important;\n  margin-bottom: 14px !important;\n}\nbody.postid-10277 .entry-content > .wp-block-acf-block-place-layout-2 + .wp-block-html {\n  margin-top: 14px !important;\n}\nbody.postid-10277 .entry-content > .wp-block-html + .wp-block-heading {\n  margin-top: 14px !important;\n}'
)

s = s.replace(
    '<section class="seo-random-products" style="margin:20px 0;"><h2 style="margin:0 0 10px; font-size:38px; line-height:1.15; color:#2b2b2b;">Наши товары</h2><div style="display:flex; gap:10px; overflow-x:auto; overflow-y:hidden; padding:3px 2px 8px; scroll-behavior:smooth;">',
    '<section class="seo-random-products" style="margin:14px 0;"><h2 style="margin:0 0 8px; font-size:38px; line-height:1.15; color:#2b2b2b;">Наши товары</h2><div style="display:flex; gap:10px; overflow-x:auto; overflow-y:hidden; padding:2px 2px 2px; scroll-behavior:smooth;">'
)

out = Path(r"C:\SEO\out\page_10277_spacing_target_fix_final.html")
out.write_text(s, encoding='utf-8')
print('OK')
