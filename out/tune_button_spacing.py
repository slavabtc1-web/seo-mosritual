from pathlib import Path
import re

p = Path(r"C:\SEO\out\page_10277_spacing_source.html")
s = p.read_text(encoding="utf-8")

# 1) Make CTA button same red tone as other site buttons
s = s.replace(
    'style="border-radius:6px;padding-top:14px;padding-right:24px;padding-bottom:14px;padding-left:24px"',
    'style="border-radius:6px;padding-top:14px;padding-right:24px;padding-bottom:14px;padding-left:24px;background-color:#b9544e;border-color:#b9544e;color:#ffffff"',
    1,
)

# 2) Add uniform vertical spacing style (scoped to this test post)
spacing_style = (
    '<!-- wp:html -->\n'
    '<style>\n'
    'body.postid-10277 .entry-content > .wp-block,\n'
    'body.page-id-10277 .entry-content > .wp-block,\n'
    'body.postid-10277 .entry-content > .wp-block-acf-block-infov2,\n'
    'body.postid-10277 .entry-content > .wp-block-acf-block-only-map,\n'
    'body.postid-10277 .entry-content > .wp-block-acf-block-place-layout-2,\n'
    'body.postid-10277 .entry-content > .wp-block-acf-block-form,\n'
    'body.postid-10277 .entry-content > .wp-block-acf-block-gallery,\n'
    'body.postid-10277 .entry-content > .wp-block-acf-block-packages,\n'
    'body.postid-10277 .entry-content > .wp-block-buttons,\n'
    'body.postid-10277 .entry-content > .wp-block-html {\n'
    '  margin-top: 18px !important;\n'
    '  margin-bottom: 18px !important;\n'
    '}\n'
    'body.postid-10277 .entry-content > :first-child { margin-top: 0 !important; }\n'
    '</style>\n'
    '<!-- /wp:html -->\n'
)

if 'body.postid-10277 .entry-content > .wp-block' not in s:
    # insert after first top infov2 block
    m = re.search(r'<!-- wp:acf/block-infov2 \{"name":"acf/block-infov2","data":\{"block-title":"Кладбище Губцево"[\s\S]*?\} /-->', s, flags=re.S)
    if not m:
        raise SystemExit('top block not found')
    s = s[:m.end()] + '\n\n' + spacing_style + '\n' + s[m.end():]

out = Path(r"C:\SEO\out\page_10277_spacing_final.html")
out.write_text(s, encoding='utf-8')
print('OK')
