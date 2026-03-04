import re
import subprocess
import tempfile
from pathlib import Path

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

PAGES = [
    (2035, "sudebno-medicinskijj-morg-6-morg-pri-gkb-29", "Судебно-медицинский морг №6 (при ГКБ №29)"),
    (2039, "sudebno-medicinskijj-morg-7", "Судебно-медицинский морг №7"),
    (2042, "sudebno-medicinskijj-morg-8", "Судебно-медицинский морг №8"),
    (2045, "sudebno-medicinskijj-morg-9-morg-pri-gkb-70", "Судебно-медицинский морг №9 (при ГКБ №70)"),
    (2049, "sudebno-medicinskijj-morg-10-morg-pri-gkb-im-botkina", "Судебно-медицинский морг №10 (при ГКБ им. Боткина)"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def fix_faq_heading(content: str, title_base: str) -> str:
    return re.sub(r"FAQ по странице [^<\r\n]+", f"FAQ по странице {title_base}", content)


def build_php_updates() -> str:
    rows = []
    for post_id, slug, title_base in PAGES:
        seo_title = f"{title_base}: адрес и порядок действий"
        seo_desc = f"{title_base}: адрес, телефоны, порядок действий для родственников, документы и FAQ."
        rows.append(
            f"  {post_id} => ['slug' => '{slug}', 'title' => '{seo_title}', 'desc' => '{seo_desc}'],"
        )
    return (
        "<?php\n"
        "$updates = [\n"
        + "\n".join(rows)
        + "\n];\n"
        "foreach ($updates as $id => $row) {\n"
        "  wp_update_post(['ID' => $id, 'post_title' => $row['title']]);\n"
        "  update_post_meta($id, 'rank_math_title', $row['title']);\n"
        "  update_post_meta($id, 'rank_math_description', $row['desc']);\n"
        "  update_post_meta($id, '_yoast_wpseo_title', $row['title']);\n"
        "  update_post_meta($id, '_yoast_wpseo_metadesc', $row['desc']);\n"
        "  update_post_meta($id, 'rank_math_canonical_url', 'https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/' . $row['slug'] . '/');\n"
        "  echo \"fixed {$row['slug']}\\n\";\n"
        "}\n"
    )


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)

        for post_id, slug, title_base in PAGES:
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = fix_faq_heading(src, title_base)
            local = tdp / f"post_{post_id}_fix_faq.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_fix_faq.html"
            scp_upload(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")
            ssh(
                f"cd {WP_ROOT} && rm -rf "
                f"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}*"
            )
            print(f"content fixed {slug}", flush=True)

        php_local = tdp / "fix_batch_2035_2049_titles_utf8.php"
        php_local.write_text(build_php_updates(), encoding="utf-8")
        php_remote = "/home/s/slavab1j/fix_batch_2035_2049_titles_utf8.php"
        scp_upload(php_local, php_remote)
        print(ssh(f"cd {WP_ROOT} && wp eval-file {php_remote}"), flush=True)
        ssh(f"cd {WP_ROOT} && wp cache flush")
        print("done", flush=True)


if __name__ == "__main__":
    main()
