import re
import subprocess
from pathlib import Path


RESULTS = Path(r"C:\SEO\out\cemeteries_creation_results_01032026.txt")
SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"


def main() -> int:
    ids = []
    for line in RESULTS.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^CREATED\t(\d+)\t", line)
        if m:
            ids.append(int(m.group(1)))
    if not ids:
        print("NO_IDS")
        return 0

    ids_php = ",".join(str(i) for i in ids)
    php = (
        f"$ids=array({ids_php}); "
        'foreach($ids as $id){ update_post_meta($id,"rank_math_robots", array("index")); '
        'update_post_meta($id,"rank_math_news_sitemap_robots","index"); } '
        'echo "UPDATED=".count($ids);'
    )
    remote = f'cd {WP_ROOT} && wp eval \'{php}\''
    proc = subprocess.run(
        ["ssh", "-i", SSH_KEY, SSH_HOST, remote],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    print((proc.stdout or "").strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
