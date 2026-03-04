import json, re
from pathlib import Path
post = Path(r"c:\SEO\out\post_11523_src_fix.html").read_text(encoding="utf-8")
html = Path(r"c:\SEO\out\pass2_cemeteries_html\feninskoe-kladbishhe.html").read_text(encoding="utf-8")
m = re.search(r"<main>([\s\S]*?)</main>", html, flags=re.I)
fragment = (m.group(1).strip() if m else html.strip())
escaped = json.dumps(fragment, ensure_ascii=False)[1:-1]
first_title_pos = post.find('"block-title":"')
block_start = post.rfind('<!-- wp:acf/block-infov2', 0, first_title_pos)
block_end = post.find('/-->', first_title_pos) + 4
block = post[block_start:block_end]
block = re.sub(r'"desc":"(?:\\.|[^"])*","_desc"', lambda _: f'"desc":"{escaped}","_desc"', block, count=1)
updated = post[:block_start] + block + post[block_end:]
blank = re.compile(r'<!-- wp:acf/block-infov2 (?:(?!-->).)*"block-title":""(?:(?!-->).)*/-->\s*', flags=re.S)
updated = re.sub(blank, '', updated)
Path(r"c:\SEO\out\post_11523_fixed.html").write_text(updated, encoding="utf-8")
print('LEN', len(updated))
