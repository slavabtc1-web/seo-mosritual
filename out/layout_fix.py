from pathlib import Path
import re

src = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\page_10277_layout_fix_source.html")
text = src.read_text(encoding="utf-8")

cards_re = re.compile(r'<!-- wp:html -->\s*<section class="seo-random-products"[\s\S]*?<!-- /wp:html -->', re.S)
form_re = re.compile(r'<!-- wp:acf/block-form \{[\s\S]*?\} /-->', re.S)
place_re = re.compile(r'<!-- wp:acf/block-place-layout-2 \{[\s\S]*?\} /-->', re.S)

m_cards = cards_re.search(text)
m_form = form_re.search(text)
m_place = place_re.search(text)
if not (m_cards and m_form and m_place):
    raise SystemExit('required blocks not found')

cards_block = m_cards.group(0)
form_block = m_form.group(0)

# Normalize cards appearance
cards_block = cards_block.replace('font-size:52px;', 'font-size:44px;')
cards_block = re.sub(r'<article style="[^"]*">', '<article style="flex:0 0 220px; height:420px; background:#fff; border:1px solid #d9d9d9; border-radius:8px; overflow:hidden; display:flex; flex-direction:column;">', cards_block)
cards_block = cards_block.replace('style="display:block; text-decoration:none; color:#2f2f2f;"', 'style="display:flex; flex-direction:column; flex:1; text-decoration:none; color:#2f2f2f;"')
cards_block = re.sub(r'<div style="height:150px;[^"]*">', '<div style="height:140px; display:flex; align-items:center; justify-content:center; background:#fff; border-bottom:1px solid #eee; flex:0 0 auto;">', cards_block)
cards_block = cards_block.replace('style="padding:10px 12px;"', 'style="padding:10px 12px; display:flex; flex-direction:column; gap:4px; flex:1;"')
cards_block = cards_block.replace('font-size:18px; line-height:1.3; color:#8f3f3a; font-weight:700; margin-bottom:6px;', 'font-size:18px; line-height:1.25; color:#8f3f3a; font-weight:700; min-height:68px; max-height:68px; overflow:hidden;')
cards_block = cards_block.replace('font-size:16px; line-height:1.35; color:#8f3f3a; text-decoration:underline;', 'font-size:16px; line-height:1.35; color:#8f3f3a; text-decoration:underline; min-height:24px;')

# Remove original blocks
text = cards_re.sub('', text, count=1)
text = form_re.sub('', text, count=1)

layout_css = (
    '<!-- wp:html -->\n'
    '<style>\n'
    '@media (min-width: 1100px) {\n'
    '  .wp-block-acf-block-place-layout-2.layout-half-left {width:58%; float:left; margin-right:2%;}\n'
    '  .layout-half-right-wrap {width:40%; float:right;}\n'
    '}\n'
    '@media (max-width: 1099px) {\n'
    '  .wp-block-acf-block-place-layout-2.layout-half-left, .layout-half-right-wrap {width:100%; float:none;}\n'
    '}\n'
    '</style>\n'
    '<!-- /wp:html -->'
)

right_col_start = '<!-- wp:html --><div class="layout-half-right-wrap"><!-- /wp:html -->'
right_col_end = '<!-- wp:html --></div><div style="clear:both;"></div><!-- /wp:html -->'
form_heading = '<!-- wp:heading {"level":3} --><h3 class="wp-block-heading">Вызов ритуального агента</h3><!-- /wp:heading -->'

place_orig = m_place.group(0)
place_with_class = place_orig.replace('"mode":"edit"}', '"mode":"edit","className":"layout-half-left"}')
text = text.replace(place_orig, place_with_class, 1)

insertion = '\n\n' + layout_css + '\n' + right_col_start + '\n' + form_heading + '\n' + cards_block + '\n' + form_block + '\n' + right_col_end + '\n'
text = text.replace(place_with_class, place_with_class + insertion, 1)

out = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\page_10277_layout_fix_final.html")
out.write_text(text, encoding='utf-8')
print('OK')
