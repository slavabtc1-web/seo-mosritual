from pathlib import Path
import re

cur = Path(r"C:\SEO\out\page_10277_current_revert.html").read_text(encoding="utf-8")
bak = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\page_10277_cards_expanded.html").read_text(encoding="utf-8")

m = re.search(r'<!-- wp:acf/block-any-items \{[\s\S]*?\} /-->', bak, re.S)
if not m:
    raise SystemExit('backup acf block not found')
acf_cards = m.group(0)

# Replace custom scroll cards with original ACF cards
cur, c1 = re.subn(r'<!-- wp:html -->\s*<section class="seo-random-products"[\s\S]*?<!-- /wp:html -->', acf_cards, cur, count=1, flags=re.S)
# Remove extra heading we inserted above cards
cur, c2 = re.subn(r'\n*<!-- wp:heading \{"level":3\} -->\s*<h3 class="wp-block-heading">Вызов ритуального агента</h3>\s*<!-- /wp:heading -->\n*', '\n', cur, count=1, flags=re.S)

out = Path(r"C:\SEO\out\page_10277_products_restored.html")
out.write_text(cur, encoding="utf-8")
print('OK', c1, c2)
