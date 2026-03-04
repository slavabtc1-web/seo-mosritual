import re
import subprocess
import tempfile
from pathlib import Path

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

PAGES = [
    (1774, "morg-goroda-shatura", "Морг города Шатура"),
    (1782, "morg-goroda-kolomna", "Морг города Коломна"),
    (1785, "morg-goroda-naro-fominsk", "Морг города Наро-Фоминск"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def fix_faq_heading(content: str, city_title: str) -> str:
    target = f"FAQ по странице {city_title}"
    # Replace malformed FAQ heading content in h2 only
    fixed = re.sub(
        r"(FAQ по странице )[^<\n\r]+",
        target,
        content,
        count=1,
        flags=re.S,
    )
    return fixed


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for post_id, slug, city_title in PAGES:
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = fix_faq_heading(src, city_title)
            local = tdp / f"post_{post_id}_faqfix.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_faqfix.html"
            scp_upload(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")
            ssh(f"cd {WP_ROOT} && rm -rf {WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}*")
            print(f"fixed {slug}", flush=True)
        ssh(f"cd {WP_ROOT} && wp cache flush")
        print("done", flush=True)


if __name__ == "__main__":
    main()
