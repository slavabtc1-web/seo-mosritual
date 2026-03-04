#!/usr/bin/env python3
import json
import re
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen


SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

POST_ID = 3909
SLUG = "ritualnoe-moshennichestvo"
URL = "https://mosritual.net/poleznaya-informaciya/dopolnitelnaya-informaciya/ritualnoe-moshennichestvo/"

LOCAL_WP_CONTENT = Path(r"C:\SEO\out\post_3909_ritualnoe_moshennichestvo_seo100.html")
REMOTE_WP_CONTENT = f"/home/s/slavab1j/post_{POST_ID}_seo100.html"

SEO_TITLE = "Ритуальное мошенничество: как не стать жертвой в Москве | Мосритуал"
SEO_DESC = (
    "Как распознать ритуальных мошенников, проверить службу и договор перед оплатой. "
    "Признаки обмана, чек-лист безопасности и пошаговые действия в Москве."
)
H1_TITLE = "Ритуальное мошенничество: как защитить себя и близких"


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return p.stdout.strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local_path: Path, remote_path: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local_path), f"{SSH_HOST}:{remote_path}"])


def ensure_local_files() -> None:
    if not LOCAL_WP_CONTENT.exists():
        raise FileNotFoundError(f"Missing file: {LOCAL_WP_CONTENT}")


def apply() -> None:
    ensure_local_files()
    scp_upload(LOCAL_WP_CONTENT, REMOTE_WP_CONTENT)

    ssh(f'cd "{WP_ROOT}" && wp eval-file "{REMOTE_APPLY}" {POST_ID} "{REMOTE_WP_CONTENT}"')
    ssh(f'cd "{WP_ROOT}" && wp post update {POST_ID} --post_title="{H1_TITLE}"')

    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_title "{SEO_TITLE}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_metadesc "{SEO_DESC}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_title "{SEO_TITLE}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_description "{SEO_DESC}"')
    ssh(
        f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_canonical_url '
        f'"https://mosritual.net/poleznaya-informaciya/dopolnitelnaya-informaciya/{SLUG}/"'
    )

    ssh(f'cd "{WP_ROOT}" && wp cache flush')
    ssh(
        "rm -rf "
        f'"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/dopolnitelnaya-informaciya/{SLUG}*" '
        f'"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/dopolnitelnaya-informaciya/{SLUG}/*"'
    )


def verify() -> dict:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    html = urlopen(req, timeout=40).read().decode("utf-8", "ignore")
    lower = html.lower()

    h1_count = len(re.findall(r"<h1\\b", html, flags=re.IGNORECASE))
    faq_heading_hits = lower.count("часто задаваемые вопросы")
    faq_schema_mentions = html.count("FAQPage")
    title_ok = SEO_TITLE.lower() in lower
    desc_ok = SEO_DESC[:80].lower() in lower
    canonical_ok = (
        '<link rel="canonical" href="https://mosritual.net/poleznaya-informaciya/dopolnitelnaya-informaciya/ritualnoe-moshennichestvo/"'
        in lower
    )

    return {
        "url": URL,
        "http_200": True,
        "no_mojibake": ("Ð" not in html and "Ñ" not in html),
        "h1_count": h1_count,
        "faq_heading_hits": faq_heading_hits,
        "faq_schema_mentions": faq_schema_mentions,
        "has_checklist_phrase": ("чек-лист" in lower),
        "title_updated": title_ok,
        "meta_description_updated": desc_ok,
        "canonical_ok": canonical_ok,
    }


def main() -> None:
    apply()
    report = verify()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
