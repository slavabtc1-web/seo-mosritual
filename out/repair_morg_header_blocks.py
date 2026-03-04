import re
import subprocess
import tempfile
from pathlib import Path


SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"
DEFAULT_TOP_IMAGE_ID = 1661

PAGES = [
    (1697, "morg-goroda-volokolamsk"),
    (1708, "morg-goroda-golicyno"),
    (1710, "morg-goroda-dedovsk"),
    (1714, "morg-goroda-zarajjsk"),
    (1719, "morg-goroda-egorevsk"),
    (1721, "morg-goroda-kashira"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, cmd])


def scp_up(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def pick(content: str, pattern: str) -> str:
    m = re.search(pattern, content, flags=re.S)
    return m.group(0).strip() if m else ""


def esc_field(block: str, field: str) -> str:
    m = re.search(rf'"{re.escape(field)}":"((?:\\\\.|[^"])*)"', block, flags=re.S)
    return m.group(1) if m else ""


def block_about_from_infov2(infov2_block: str) -> str:
    desc = esc_field(infov2_block, "desc")
    if not desc:
        desc = "Информация уточняется по телефону +7 (495) 291-33-51."
    return (
        '<!-- wp:acf/block-about {"name":"acf/block-about","data":{"block-title":"","_block-title":"field_64633c762fff1",'
        f'"image":{DEFAULT_TOP_IMAGE_ID},"_image":"field_64633c812fff2","description":"{desc}","_description":"field_64633c8f2fff3",'
        '"switch":"0","_switch":"field_64633c9f2fff4"},"align":"wide","mode":"edit"} /-->'
    )


def normalize_map(block: str) -> str:
    normalized = (
        "\\u003cdiv\\u003eНаш сотрудник приедет к Вам в течение 45 минут.\\u003c/div\\u003e\\r\\n"
        "\\u003cdiv\\u003eВызов агента \\u003cspan style=\\u0022font-size: 10pt;\\u0022\\u003e\\u003cbig\\u003e\\u003cstrong\\u003e"
        "\\u003ca href=\\u0022tel:+74952913351\\u0022\\u003e+7 (495) 291-33-51\\u003c/a\\u003e\\u003c/strong\\u003e\\u003c/big\\u003e"
        "\\u003c/span\\u003e\\u003cstrong class=\\u0022red\\u0022\\u003e.\\u003c/strong\\u003e\\u003c/div\\u003e\\r\\n"
        "\\u003ch2 style=\\u0022text-align: left;\\u0022\\u003e\\u003cstrong\\u003eСхема проезда\\u003c/strong\\u003e\\u003c/h2\\u003e"
    )
    return re.sub(
        r'"block-text":"((?:\\\\.|[^"])*)"',
        lambda _: f'"block-text":"{normalized}"',
        block,
        count=1,
    )


def ensure_no_mojibake(text: str, slug: str) -> None:
    if re.search(r"[ÐÑ�]", text):
        raise RuntimeError(f"{slug}: mojibake detected")


def rebuild(content: str, slug: str) -> str:
    info_about = pick(content, r'<!-- wp:acf/block-about[\s\S]*?/-->')
    info_infov2 = pick(content, r'<!-- wp:acf/block-infov2[\s\S]*?/-->')
    map_block = pick(content, r'<!-- wp:acf/block-only-map[\s\S]*?/-->')
    main = pick(content, r'<!-- wp:html -->\s*<section style="margin:24px 0 6px;">[\s\S]*?</section>\s*<!-- /wp:html -->')
    products = pick(content, r'<!-- wp:shortcode -->\s*\[seo_random_products_dynamic[^\]]*\]\s*<!-- /wp:shortcode -->')
    packages = pick(content, r'<!-- wp:acf/block-packages[\s\S]*?/-->')
    links = pick(content, r'<!-- wp:html -->\s*<section class="seo-services-links"[\s\S]*?</section>\s*<!-- /wp:html -->')
    faq = pick(content, r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->')
    info = info_about if info_about else block_about_from_infov2(info_infov2)
    if not info or not map_block or not main or not products or not packages or not links or not faq:
        raise RuntimeError(f"{slug}: required block missing during repair")
    fixed = "\n\n".join([info, normalize_map(map_block), main, products, packages, links, faq]) + "\n"
    if '"image":' not in info:
        raise RuntimeError(f"{slug}: photo field missing")
    if "Схема проезда" not in fixed:
        raise RuntimeError(f"{slug}: map heading missing")
    ensure_no_mojibake(fixed, slug)
    return fixed


def main():
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for post_id, slug in PAGES:
            print(f"repair {slug}")
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = rebuild(src, slug)
            local = tdp / f"post_{post_id}_repair.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_repair_header.html"
            scp_up(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")
            ssh(f"cd {WP_ROOT} && rm -rf {WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}*")
        ssh(f"cd {WP_ROOT} && wp cache flush")
    print("repair done")


if __name__ == "__main__":
    main()

