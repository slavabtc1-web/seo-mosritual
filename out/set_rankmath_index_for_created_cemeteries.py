import re
import subprocess
from pathlib import Path


RESULTS = Path(r"C:\SEO\out\cemeteries_creation_results_01032026.txt")
SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"


def created_ids() -> list[int]:
    out: list[int] = []
    for line in RESULTS.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^CREATED\t(\d+)\t", line)
        if m:
            out.append(int(m.group(1)))
    return out


def run_remote(cmd: str) -> str:
    proc = subprocess.run(
        ["ssh", "-i", SSH_KEY, SSH_HOST, cmd],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return (proc.stdout or "").strip()


def main() -> int:
    ids = created_ids()
    if not ids:
        print("NO_CREATED_IDS_FOUND")
        return 0

    for pid in ids:
        run_remote(
            f"cd {WP_ROOT} && "
            f"wp post meta update {pid} rank_math_robots 'a:1:{{i:0;s:5:\"index\";}}' >/dev/null && "
            f"wp post meta update {pid} rank_math_news_sitemap_robots index >/dev/null"
        )
    print(f"UPDATED_IDS={len(ids)}")
    print("DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
