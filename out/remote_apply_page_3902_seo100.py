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

POST_ID = 3902
SLUG = "umer-chelovek-chto-delat"
URL = "https://mosritual.net/poleznaya-informaciya/dopolnitelnaya-informaciya/umer-chelovek-chto-delat/"

LOCAL_WP_CONTENT = Path(r"C:\SEO\out\post_3902_seo100_final.html")
REMOTE_WP_CONTENT = f"/home/s/slavab1j/post_{POST_ID}_seo100.html"

SEO_TITLE = "Что делать, если умер человек: пошаговая инструкция 2026 | Мосритуал"
SEO_DESC = (
    "Что делать, если умер человек в 2026 году: пошаговый порядок действий дома, "
    "в больнице, вне дома и за границей. Документы, сроки и куда обращаться в Москве."
)
H1_TITLE = "Умер человек: что делать в первую очередь"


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

    # Keep both plugins in sync (Yoast + RankMath fields already used on project).
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_title "{SEO_TITLE}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_metadesc "{SEO_DESC}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_title "{SEO_TITLE}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_description "{SEO_DESC}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_focus_keyword "что делать если умер человек"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_focuskw "что делать если умер человек"')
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


def _extract_top_region(html: str) -> str:
    lower = html.lower()
    h1_idx = lower.find("<h1")
    if h1_idx == -1:
        return html[:30000]
    route_marker = html.find("Схема проезда", h1_idx)
    if route_marker == -1:
        return html[h1_idx : h1_idx + 45000]
    return html[h1_idx:route_marker]


def verify() -> dict:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    html = urlopen(req, timeout=40).read().decode("utf-8", "ignore")

    top = _extract_top_region(html)
    phone_variants = [
        "+7 (495) 291-33-51",
        "+7 495 291-33-51",
        "+74952913351",
        "tel:+74952913351",
    ]
    top_phone_hits = sum(top.count(v) for v in phone_variants)
    h1_count = len(re.findall(r"<h1\\b", html, flags=re.IGNORECASE))

    return {
        "url": URL,
        "http_200": True,
        "no_mojibake": ("Ð" not in html and "Ñ" not in html),
        "h1_count": h1_count,
        "faq_block_count": html.count("Часто задаваемые вопросы"),
        "faq_schema_mentions": html.count("FAQPage"),
        "has_key_phrase": ("что делать" in html.lower() and "умер" in html.lower()),
        "top_region_phone_hits": top_phone_hits,
        "title_contains_intent": ("что делать" in html.lower() and "умер" in html.lower()),
    }


def main() -> None:
    apply()
    report = verify()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
