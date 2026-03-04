#!/usr/bin/env python3
import json
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen


SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"
POST_ID = 3819
SLUG = "khramy"
URL = "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/khramy/"

LOCAL_WP_CONTENT = Path(r"C:\SEO\out\post_3819_wp_content.html")
LOCAL_DATASET = Path(r"C:\SEO\out\khramy_dataset.json")
REMOTE_WP_CONTENT = f"/home/s/slavab1j/post_{POST_ID}_khramy_catalog.html"
REMOTE_DATASET = f"{WP_ROOT}/out/khramy_dataset.json"
SSR_COUNT = 24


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
    if not LOCAL_DATASET.exists():
        raise FileNotFoundError(f"Missing file: {LOCAL_DATASET}")


def normalize_name(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower().replace("ё", "е"))


def load_dataset() -> list[dict]:
    raw = json.loads(LOCAL_DATASET.read_text(encoding="utf-8"))
    data = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        if not item.get("name"):
            continue
        lat = item.get("lat")
        lon = item.get("lon")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            continue
        data.append(item)
    data.sort(key=lambda x: normalize_name(str(x.get("name", ""))))
    return data


def route_url(item: dict) -> str:
    return f"https://yandex.ru/maps/?rtext=~{item['lat']},{item['lon']}&rtt=auto&z=16"


def render_ssr_card(item: dict) -> str:
    region = escape(str(item.get("region", "") or "—"))
    item_type = escape(str(item.get("type", "") or "Храм"))
    name = escape(str(item.get("name", "")))
    address = escape(str(item.get("address", "") or "—"))
    metro = escape(str(item.get("metro", "") or "—"))
    contacts = str(item.get("contacts", "") or "").strip()
    work_time = str(item.get("workTime", "") or "").strip()
    item_id = item.get("id")
    safe_id = int(item_id) if isinstance(item_id, int) else 0
    contacts_html = f"<p><strong>Телефон:</strong> {escape(contacts)}</p>" if contacts else ""
    work_html = f"<p><strong>Время работы:</strong> {escape(work_time)}</p>" if work_time else ""
    return (
        '<article class="card">'
        f'<span class="tag">{region}</span>'
        f"<p><strong>Тип:</strong> {item_type}</p>"
        f'<h3 class="card-title">{name}</h3>'
        f"<p><strong>Адрес:</strong> {address}</p>"
        f"<p><strong>Метро/остановка:</strong> {metro}</p>"
        f"{contacts_html}"
        f"{work_html}"
        '<div class="card-actions">'
        f'<button type="button" data-focus-map="{safe_id}" class="primary">Показать на карте</button>'
        f'<a class="btn" target="_blank" rel="noopener noreferrer" href="{escape(route_url(item))}">Маршрут в Яндекс Картах</a>'
        "</div>"
        "</article>"
    )


def prepare_wp_content() -> None:
    items = load_dataset()
    shown = min(SSR_COUNT, len(items))
    cards_html = "\n".join(render_ssr_card(x) for x in items[:shown])
    html = LOCAL_WP_CONTENT.read_text(encoding="utf-8")
    html = re.sub(
        r'(id="resultMeta">).*?(</p>)',
        rf"\1Показано: {shown} из {len(items)}\2",
        html,
        flags=re.S,
    )
    html = re.sub(
        r'(<section[^>]+id="cards"[^>]*>).*?(</section>)',
        rf"\1\n{cards_html}\n\2",
        html,
        flags=re.S,
    )
    LOCAL_WP_CONTENT.write_text(html, encoding="utf-8")


def apply() -> None:
    ensure_local_files()
    prepare_wp_content()
    scp_upload(LOCAL_WP_CONTENT, REMOTE_WP_CONTENT)
    scp_upload(LOCAL_DATASET, REMOTE_DATASET)

    ssh(f'cd "{WP_ROOT}" && wp eval-file "{REMOTE_APPLY}" {POST_ID} "{REMOTE_WP_CONTENT}"')
    ssh(f'cd "{WP_ROOT}" && wp cache flush')
    ssh(
        "rm -rf "
        f'"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/{SLUG}*" '
        f'"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/{SLUG}/*"'
    )


def verify() -> dict:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    html = urlopen(req, timeout=40).read().decode("utf-8", "ignore")
    return {
        "http_200": True,
        "no_mojibake": ("Ð" not in html and "Ñ" not in html),
        "has_cards": 'id="cards"' in html,
        "has_found_zero_marker": bool(re.search(r"Найдено\s*[:：]?\s*0", html, re.IGNORECASE)),
        "shown_marker_count": len(re.findall(r"Показано\s*[:：]?\s*\d+\s*из\s*\d+", html, re.IGNORECASE)),
        "cards_count": html.count('class="card"'),
        "has_data_url": ("const DATA_URL" in html and "khramy_dataset.json" in html),
        "has_stress_button": 'id="stressToggleBtn"' in html,
        "has_stress_block": 'id="stressScenario"' in html,
    }


def main() -> None:
    apply()
    report = verify()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
