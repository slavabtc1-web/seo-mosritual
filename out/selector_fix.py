from pathlib import Path
import re

p = Path(r"C:\SEO\out\page_10277_latest.html")
s = p.read_text(encoding='utf-8')

# Expand selectors from body.postid-10277 to body.postid-10277, body.page-id-10277
# Do it inside <style> only.

def expand(sel: str) -> str:
    return sel.replace('body.postid-10277', 'body.postid-10277,\nbody.page-id-10277')

m = re.search(r'<style>\s*[\s\S]*?</style>', s)
if not m:
    raise SystemExit('style block not found')

style = m.group(0)
# Replace every 'body.postid-10277' occurrence with both selectors
style2 = style.replace('body.postid-10277', 'body.postid-10277')
# manual: prefix each rule start with both selectors by duplication isn't trivial.
# Instead, simply add an equivalent block by replacing 'postid' to 'page-id' as a second copy.
if 'body.page-id-10277' not in style:
    style_page = style.replace('body.postid-10277', 'body.page-id-10277')
    style = style[:-8] + "\n\n" + style_page[7:-8] + "\n</style>"

s = s[:m.start()] + style + s[m.end():]

out = Path(r"C:\SEO\out\page_10277_selector_fix.html")
out.write_text(s, encoding='utf-8')
print('OK')
