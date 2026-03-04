from pathlib import Path
import re

src = Path(r"C:\SEO\out\page_10277_fix_width_button_source.html")
s = src.read_text(encoding="utf-8")

# 1) Remove custom width/layout wrappers and style we added earlier
s = re.sub(r'<!-- wp:html -->\s*<style>[\s\S]*?\.layout-half-right-wrap[\s\S]*?</style>\s*<!-- /wp:html -->\s*', '', s, count=1, flags=re.S)
s = s.replace('<!-- wp:html --><div class="layout-half-right-wrap"><!-- /wp:html -->', '')
s = s.replace('<!-- wp:html --></div><div style="clear:both;"></div><!-- /wp:html -->', '')
# remove className in place-layout block
s = s.replace(',"className":"layout-half-left"', '')

# 2) Insert CTA button after first infov2 block (intro)
cta_block = (
    '<!-- wp:buttons {"layout":{"type":"flex","justifyContent":"center"}} -->\n'
    '<div class="wp-block-buttons">\n'
    '<!-- wp:button {"style":{"border":{"radius":"6px"},"spacing":{"padding":{"top":"14px","right":"24px","bottom":"14px","left":"24px"}}},"backgroundColor":"vivid-red","textColor":"white"} -->\n'
    '<div class="wp-block-button"><a class="wp-block-button__link has-white-color has-vivid-red-background-color has-text-color has-background wp-element-button" href="tel:+74952913351" style="border-radius:6px;padding-top:14px;padding-right:24px;padding-bottom:14px;padding-left:24px">Организовать похороны на кладбище Губцево</a></div>\n'
    '<!-- /wp:button -->\n'
    '</div>\n'
    '<!-- /wp:buttons -->\n'
)

# only insert once
if 'Организовать похороны на кладбище Губцево' not in s:
    m = re.search(r'<!-- wp:acf/block-infov2 \{"name":"acf/block-infov2","data":\{"block-title":"Кладбище Губцево"[\s\S]*?\} /-->', s, flags=re.S)
    if not m:
        raise SystemExit('top infov2 block not found')
    s = s[:m.end()] + '\n\n' + cta_block + '\n' + s[m.end():]

out = Path(r"C:\SEO\out\page_10277_fix_width_button_final.html")
out.write_text(s, encoding="utf-8")
print('OK')
