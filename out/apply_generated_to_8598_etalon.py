from pathlib import Path
import re

content_path = Path(r"C:\SEO\out\post_8598_etalon_merged.html")
content = content_path.read_text(encoding='utf-8')

main_html_path = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\pass2_cemeteries_html\akulovskoe_kladbishhe.html")
faq_html_path = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\pass2_cemeteries_faq\akulovskoe_kladbishhe.html")

if main_html_path.exists():
    main_html = main_html_path.read_text(encoding='utf-8')
    esc = main_html.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    # Replace first blank-title infov2 desc (content block)
    content = re.sub(
        r'("block-title":"","_block-title":"field_64672495910e1","image":"","_image":"field_6466f837084d0","desc":")(?:\\.|[^"])*("\s*,"_desc")',
        lambda m: m.group(1) + esc + m.group(2),
        content,
        count=1,
    )

if faq_html_path.exists():
    faq_html = faq_html_path.read_text(encoding='utf-8').strip()
    faq_block = f'<!-- wp:html -->\n{faq_html}\n<!-- /wp:html -->'
    patt = r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->'
    if re.search(patt, content, flags=re.S):
        content = re.sub(patt, faq_block, content, count=1, flags=re.S)

Path(r"C:\SEO\out\post_8598_etalon_final.html").write_text(content, encoding='utf-8')
print('OK')
