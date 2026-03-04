import re
import subprocess
import tempfile
from pathlib import Path

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

PAGES = [
    (1804, "morg-goroda-chekhov", "Морг города Чехов"),
    (1807, "nii-nejjrokhirurgii-imeni-n-n-burdenko-ramn", "Морг НИИ нейрохирургии имени Н. Н. Бурденко РАМН"),
    (1811, "nauchnyjj-centr-serdechno-sosudistojj-khirurgii-im-a-n-bakuleva", "Морг НЦ сердечно-сосудистой хирургии им. А. Н. Бакулева"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def fix_content(content: str, city_title: str) -> str:
    return re.sub(r"FAQ по странице [^<\r\n]+", f"FAQ по странице {city_title}", content)


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for post_id, slug, city_title in PAGES:
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = fix_content(src, city_title)
            local = tdp / f"post_{post_id}_faqfix2.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_faqfix2.html"
            scp_upload(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")
            print(f"fixed content {slug}", flush=True)

        ssh(f"cd {WP_ROOT} && wp cache flush")
        print("done", flush=True)


if __name__ == "__main__":
    main()
