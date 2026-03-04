import json
import re
import subprocess
import tempfile
from pathlib import Path

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

PAGES = [
    (1923, "morg-goroda-losino-petrovskijj", "Морг города Лосино-Петровский"),
    (1926, "morg-goroda-aprelevka", "Морг города Апрелевка"),
    (1929, "morg-goroda-klimovsk", "Морг города Климовск"),
    (1932, "morg-goroda-domodedovo", "Морг города Домодедово"),
    (1936, "morg-goroda-zhukovskijj", "Морг города Жуковский"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s or "").replace("&nbsp;", " ").strip()


def extract_wp_block_json(block: str) -> dict:
    start = block.find("{")
    end = block.rfind("}")
    if start < 0 or end <= start:
        return {}
    try:
        return json.loads(block[start : end + 1])
    except Exception:
        return {}


def rebuild_about(block_about: str) -> str:
    payload = extract_wp_block_json(block_about)
    data = payload.get("data", {}) if isinstance(payload, dict) else {}
    desc = str(data.get("description", "")).strip()
    text = strip_tags(desc)
    lines = [x.strip(" .,\t") for x in re.split(r"[\r\n]+", text) if x.strip()]

    address = ""
    spravka = ""
    for line in lines:
        if not address and ("ул." in line or "область" in line or "Москва" in line or "пер." in line or "ш." in line or "мкр" in line):
            address = line if line.endswith(".") else line + "."
        if "Справочная" in line and not spravka:
            spravka = line.split(":", 1)[-1].strip(" .")
    if not address and lines:
        address = lines[0] if lines[0].endswith(".") else lines[0] + "."

    parts = [f"<strong>Адрес:</strong> {address}" if address else "<strong>Адрес:</strong> Информация уточняется."]
    if spravka and "291-33-51" not in spravka:
        parts.append(f"<strong>Справочная:</strong> {spravka}.")
    parts.append(
        f"Как добраться: ориентируйтесь по адресу {address if address else 'уточните адрес в справочной.'} "
        "Перед выездом проверьте маршрут в навигаторе с учетом дорожной ситуации. "
        "Если нужно уточнить вход или порядок посещения, заранее позвоните в справочную."
    )

    data["description"] = "\r\n\r\n".join(parts)
    if not data.get("image"):
        data["image"] = 1661
    data["switch"] = str(data.get("switch", "0"))
    payload["data"] = data
    payload.setdefault("name", "acf/block-about")
    payload.setdefault("align", "wide")
    payload.setdefault("mode", "edit")
    return f'<!-- wp:acf/block-about {json.dumps(payload, ensure_ascii=False, separators=(",", ":"))} /-->'


def fix_content(content: str, title_base: str) -> str:
    content = re.sub(r"FAQ по странице [^<\r\n]+", f"FAQ по странице {title_base}", content)
    m = re.search(r"<!-- wp:acf/block-about[\s\S]*?/-->", content)
    if m:
        content = content[:m.start()] + rebuild_about(m.group(0)) + content[m.end():]
    return content


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for post_id, slug, title_base in PAGES:
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = fix_content(src, title_base)
            local = tdp / f"post_{post_id}_fix_all.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_fix_all.html"
            scp_upload(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")

            seo_title = f"{title_base}: адрес и порядок действий"
            seo_desc = f"{title_base}: адрес, телефоны, порядок действий для родственников, документы и FAQ."
            ssh(f"cd {WP_ROOT} && wp post update {post_id} --post_title='{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} rank_math_title '{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} rank_math_description '{seo_desc}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} _yoast_wpseo_title '{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} _yoast_wpseo_metadesc '{seo_desc}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} rank_math_canonical_url 'https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/'")
            ssh(f"cd {WP_ROOT} && rm -rf {WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}*")
            print(f"fixed {slug}", flush=True)

        ssh(f"cd {WP_ROOT} && wp cache flush")
        print("done", flush=True)


if __name__ == "__main__":
    main()
