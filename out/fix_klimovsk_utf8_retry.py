import re
import subprocess
import tempfile
from pathlib import Path

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

POST_ID = 1929
SLUG = "morg-goroda-klimovsk"
TITLE_BASE = "Морг города Климовск"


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


def fix_faq_heading(content: str) -> str:
    return re.sub(r"FAQ по странице [^<\r\n]+", f"FAQ по странице {TITLE_BASE}", content)


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for attempt in range(1, 4):
            try:
                src = ssh(f"cd {WP_ROOT} && wp post get {POST_ID} --field=post_content", timeout=180)
                fixed = fix_faq_heading(src)
                local = tdp / "post_1929_fix_faq.html"
                local.write_text(fixed, encoding="utf-8")
                remote = "/home/s/slavab1j/post_1929_fix_faq.html"
                scp_upload(local, remote, timeout=180)
                ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {POST_ID} {remote}", timeout=180)
                ssh(
                    f"cd {WP_ROOT} && rm -rf "
                    f"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{SLUG}*",
                    timeout=120,
                )
                break
            except Exception as e:
                if attempt == 3:
                    raise RuntimeError(f"klimovsk failed after retries: {e}") from e

        seo_title = f"{TITLE_BASE}: адрес и порядок действий"
        seo_desc = f"{TITLE_BASE}: адрес, телефоны, порядок действий для родственников, документы и FAQ."
        php = (
            "<?php\n"
            f"$id = {POST_ID};\n"
            f"$title = '{seo_title}';\n"
            f"$desc = '{seo_desc}';\n"
            f"wp_update_post(['ID'=>$id,'post_title'=>$title]);\n"
            "update_post_meta($id,'rank_math_title',$title);\n"
            "update_post_meta($id,'rank_math_description',$desc);\n"
            "update_post_meta($id,'_yoast_wpseo_title',$title);\n"
            "update_post_meta($id,'_yoast_wpseo_metadesc',$desc);\n"
            f"update_post_meta($id,'rank_math_canonical_url','https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{SLUG}/');\n"
            "echo \"fixed\\n\";\n"
        )
        php_local = tdp / "fix_1929_title.php"
        php_local.write_text(php, encoding="utf-8")
        php_remote = "/home/s/slavab1j/fix_1929_title.php"
        scp_upload(php_local, php_remote, timeout=180)
        print(ssh(f"cd {WP_ROOT} && wp eval-file {php_remote}", timeout=180), flush=True)
        ssh(f"cd {WP_ROOT} && wp cache flush", timeout=120)
        print("done", flush=True)


if __name__ == "__main__":
    main()
