from pathlib import Path
import re

p = Path(r"C:\SEO\out\page_10277_width_try_source.html")
s = p.read_text(encoding="utf-8")

style_block = (
    "<!-- wp:html -->\n"
    "<style>\n"
    "@media (min-width: 1100px) {\n"
    "  body.postid-10277 .wp-block-acf-block-place-layout-2,\n"
    "  body.page-id-10277 .wp-block-acf-block-place-layout-2 {\n"
    "    max-width: 58% !important;\n"
    "    width: 58% !important;\n"
    "    float: left;\n"
    "    margin-right: 2%;\n"
    "  }\n"
    "  body.postid-10277 .layout-half-right-wrap,\n"
    "  body.page-id-10277 .layout-half-right-wrap {\n"
    "    max-width: 40% !important;\n"
    "    width: 40% !important;\n"
    "    float: right;\n"
    "  }\n"
    "}\n"
    "</style>\n"
    "<!-- /wp:html -->"
)

if 'body.postid-10277 .wp-block-acf-block-place-layout-2' in s:
    s2 = s
else:
    # insert near existing layout style block if present, else before first place-layout block
    m = re.search(r'<!-- wp:acf/block-place-layout-2 [\\s\\S]*? /-->', s)
    if not m:
        raise SystemExit('place-layout block not found')
    s2 = s[:m.start()] + style_block + "\n\n" + s[m.start():]

out = Path(r"C:\SEO\out\page_10277_width_try_final.html")
out.write_text(s2, encoding="utf-8")
print("OK")
