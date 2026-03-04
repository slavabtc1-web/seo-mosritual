import re
import subprocess
import tempfile
from pathlib import Path

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

PAGES = [
    (2165, "morg-pri-gkb-83", "Морг при ГКБ №83"),
    (2168, "morg-pri-gkb-71-im-m-e-zhadkevicha", "Морг при ГКБ №71 им. М. Е. Жадкевича"),
    (2172, "morg-pri-gkb-79-im-s-s-yudina", "Морг при ГКБ №79 им. С. С. Юдина"),
    (2175, "morg-pri-gkb-81-im-v-v-veresaeva", "Морг при ГКБ №81 им. В. В. Вересаева"),
    (1833, "rossijjskijj-onkologicheskijj-centr-im-n-n-blokhina", "Морг Российского онкологического центра им. Н. Н. Блохина"),
]


def run(cmd: list[str], timeout: int = 180) -> str:
    p = subprocess.run(
        cmd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return (p.stdout or "").strip()


def ssh(remote_cmd: str, timeout: int = 180) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd], timeout=timeout)


def scp_upload(local: Path, remote: str, timeout: int = 180) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"], timeout=timeout)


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
            for attempt in range(1, 4):
                try:
                    src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content", timeout=180)
                    fixed = fix_faq_heading(src, title_base)
                    local = tdp / f"post_{post_id}_fix_faq.html"
                    local.write_text(fixed, encoding="utf-8")
                    remote = f"/home/s/slavab1j/post_{post_id}_fix_faq.html"
                    scp_upload(local, remote, timeout=180)
                    ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}", timeout=180)
                    ssh(
                        f"cd {WP_ROOT} && rm -rf "
                        f"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}*",
                        timeout=120,
                    )
                    print(f"content fixed {slug}", flush=True)
                    break
                except Exception as e:
                    if attempt == 3:
                        raise RuntimeError(f"{slug}: failed after retries: {e}") from e
                    print(f"retry {slug} attempt {attempt}: {e}", flush=True)

        php_local = tdp / "fix_batch_2165_2175_1833_titles_utf8.php"
        php_local.write_text(build_php_updates(), encoding="utf-8")
        php_remote = "/home/s/slavab1j/fix_batch_2165_2175_1833_titles_utf8.php"
        scp_upload(php_local, php_remote, timeout=180)
        print(ssh(f"cd {WP_ROOT} && wp eval-file {php_remote}", timeout=180), flush=True)
        ssh(f"cd {WP_ROOT} && wp cache flush", timeout=120)
        print("done", flush=True)


if __name__ == "__main__":
    main()
