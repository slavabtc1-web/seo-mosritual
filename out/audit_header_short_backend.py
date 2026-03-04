import json
import re
import sys

sys.path.append(r"c:\SEO\out")
import fix_morg_header_short as m


IDS = [
    (1708, "morg-goroda-golicyno"),
    (1710, "morg-goroda-dedovsk"),
    (1714, "morg-goroda-zarajjsk"),
    (1719, "morg-goroda-egorevsk"),
    (1721, "morg-goroda-kashira"),
]

report = []
for post_id, slug in IDS:
    content = m.ssh(f"cd {m.WP_ROOT} && wp post get {post_id} --field=post_content")
    about = re.search(r"<!-- wp:acf/block-about[\s\S]*?/-->", content)
    block = about.group(0) if about else ""
    report.append(
        {
            "slug": slug,
            "has_block_about": bool(about),
            "has_originalHightlight": "originalHightlight" in block,
            "has_mission": "Миссия" in block,
            "has_h2_in_desc": "\\u003ch2" in block or "<h2" in block,
            "desc_contains_how_to_get": "Как добраться" in block,
        }
    )

print(json.dumps(report, ensure_ascii=False, indent=2))

