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

out = []
for post_id, slug in PAGES:
    c = m.ssh(f"cd {m.WP_ROOT} && wp post get {post_id} --field=post_content")
    first_8 = "\n".join(c.splitlines()[:8])
    out.append(
        {
            "post_id": post_id,
            "slug": slug,
            "has_about": bool(re.search(r"<!-- wp:acf/block-about", c)),
            "has_infov2": bool(re.search(r"<!-- wp:acf/block-infov2", c)),
            "has_map": bool(re.search(r"<!-- wp:acf/block-only-map", c)),
            "has_old_promo_markers": any(x in c for x in ["originalHightlight", "Миссия", "Получайте гарантированные скидки"]),
            "head_preview": first_8,
        }
    )

print(json.dumps(out, ensure_ascii=True, indent=2))

