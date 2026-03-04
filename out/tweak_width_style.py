from pathlib import Path
import re

p = Path(r"C:\SEO\out\page_10277_width_try_source.html")
s = p.read_text(encoding="utf-8")

new_style = (
    "<!-- wp:html -->\n"
    "<style>\n"
    "@media (min-width: 768px) {\n"
    "  .wp-block-acf-block-place-layout-2.layout-half-left {\n"
    "    width:58% !important;\n"
    "    max-width:58% !important;\n"
    "    float:left !important;\n"
    "    margin-right:2% !important;\n"
    "  }\n"
    "  .layout-half-right-wrap {\n"
    "    width:40% !important;\n"
    "    max-width:40% !important;\n"
    "    float:right !important;\n"
    "  }\n"
    "}\n"
    "@media (max-width: 767px) {\n"
    "  .wp-block-acf-block-place-layout-2.layout-half-left, .layout-half-right-wrap {\n"
    "    width:100% !important;\n"
    "    max-width:100% !important;\n"
    "    float:none !important;\n"
    "  }\n"
    "}\n"
    "</style>\n"
    "<!-- /wp:html -->"
)

s2, cnt = re.subn(r'<!-- wp:html -->\s*<style>[\s\S]*?</style>\s*<!-- /wp:html -->', new_style, s, count=1)
if cnt != 1:
    # prepend if not found
    s2 = new_style + "\n\n" + s

out = Path(r"C:\SEO\out\page_10277_width_try_final.html")
out.write_text(s2, encoding='utf-8')
print('OK')
