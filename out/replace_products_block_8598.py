from pathlib import Path
import re


src_path = Path(r"c:\SEO\out\akulovskoe_live_infoformat.html")
dst_path = Path(r"c:\SEO\out\post_8598_final_generated.html")

src = src_path.read_text(encoding="utf-8", errors="ignore")
dst = dst_path.read_text(encoding="utf-8")

start = src.find('<section class="seo-random-products"')
if start == -1:
    raise RuntimeError("seo-random-products section not found in source")
end = src.find("</section>", start)
if end == -1:
    raise RuntimeError("seo-random-products section end not found")
section = src[start : end + len("</section>")]

# Keep only slider/cards markup, remove embedded section title from donor block
section = re.sub(r"<h2[^>]*>.*?Наши товары.*?</h2>", "", section, count=1, flags=re.S)

replacement = (
    '  <div class="mb-16">\n'
    '    <h3 class="text-2xl font-black mb-8">Наши товары</h3>\n'
    f"    {section}\n"
    "  </div>\n\n"
    '  <div class="mb-16">\n'
    '    <h3 class="text-2xl font-black mb-8">Частые вопросы</h3>'
)

pattern = (
    r"\s*<div class=\"mb-16\">\s*"
    r"<h3 class=\"text-2xl font-black mb-8\">Памятники и аксессуары</h3>"
    r"[\s\S]*?"
    r"<div class=\"mb-16\">\s*"
    r"<h3 class=\"text-2xl font-black mb-8\">Частые вопросы</h3>"
)

updated, count = re.subn(pattern, replacement, dst, count=1)
if count != 1:
    raise RuntimeError("Target products block pattern not matched")

dst_path.write_text(updated, encoding="utf-8")
print("ok")

