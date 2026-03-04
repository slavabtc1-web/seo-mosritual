import re
import subprocess
from pathlib import Path


RESULTS = Path(r"C:\SEO\out\cemeteries_creation_results_01032026.txt")
SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
TERM_SLUG = "kladbishha-moskvy"


def created_ids() -> list[int]:
    ids: list[int] = []
    for line in RESULTS.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^CREATED\t(\d+)\t", line)
        if m:
            ids.append(int(m.group(1)))
    return ids


def run_remote(cmd: str) -> None:
    subprocess.run(
        ["ssh", "-i", SSH_KEY, SSH_HOST, cmd],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def main() -> int:
    ids = created_ids()
    if not ids:
        print("NO_CREATED_IDS_FOUND")
        return 0
    for pid in ids:
        run_remote(f"cd {WP_ROOT} && wp post term set {pid} cemeteries-category {TERM_SLUG} >/dev/null")
    print(f"TERMS_ASSIGNED={len(ids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
