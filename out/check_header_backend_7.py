import json
import re
import sys

sys.path.append(r"c:\SEO\out")
import fix_morg_header_short as m


PAGES = [
    (1660, "mo-moniki-im-m-f-vladimirskogo"),
    (1697, "morg-goroda-volokolamsk"),
    (1708, "morg-goroda-golicyno"),
    (1710, "morg-goroda-dedovsk"),
    (1714, "morg-goroda-zarajjsk"),
    (1719, "morg-goroda-egorevsk"),
    (1721, "morg-goroda-kashira"),
]

report = []
for pid, slug in PAGES:
    c = m.ssh(f"cd {m.WP_ROOT} && wp post get {pid} --field=post_content")
    about = re.search(r"<!-- wp:acf/block-about[\s\S]*?/-->", c)
    b = about.group(0) if about else ""
    report.append(
        {
            "slug": slug,
            "has_about": bool(about),
            "has_image": bool(re.search(r'"image":\d+', b)),
            "has_address_label": "Адрес:" in b,
            "has_howto": "Как добраться:" in b,
        }
    )

print(json.dumps(report, ensure_ascii=False, indent=2))

