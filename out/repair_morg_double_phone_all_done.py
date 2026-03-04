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
    (1660, "mo-moniki-im-m-f-vladimirskogo"),
    (1697, "morg-goroda-volokolamsk"),
    (1708, "morg-goroda-golicyno"),
    (1710, "morg-goroda-dedovsk"),
    (1714, "morg-goroda-zarajjsk"),
    (1719, "morg-goroda-egorevsk"),
    (1721, "morg-goroda-kashira"),
    (1725, "morg-goroda-kotelniki"),
    (1728, "morg-goroda-khotkovo"),
    (1730, "morg-goroda-ehlektrougli"),
    (1734, "morg-goroda-voskresensk"),
    (1736, "morg-goroda-mozhajjsk"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s or "").replace("&nbsp;", " ")


def build_about_block(desc_html: str, image_id: int) -> str:
    payload = {
        "name": "acf/block-about",
        "data": {
            "block-title": "",
            "_block-title": "field_64633c762fff1",
            "image": image_id,
            "_image": "field_64633c812fff2",
            "description": desc_html,
            "_description": "field_64633c8f2fff3",
            "switch": "0",
            "_switch": "field_64633c9f2fff4",
        },
        "align": "wide",
        "mode": "edit",
    }
    return f"<!-- wp:acf/block-about {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))} /-->"


def compact_about_block(block_about: str) -> str:
    start = block_about.find("{")
    end = block_about.rfind("}")
    payload = {}
    if start >= 0 and end > start:
        try:
            payload = json.loads(block_about[start : end + 1])
        except Exception:
            payload = {}
    data = payload.get("data", {}) if isinstance(payload, dict) else {}
    desc = str(data.get("description", "")).strip()
    text = strip_tags(desc)
    lines = [x.strip(" .,\t") for x in re.split(r"[\r\n]+", text) if x.strip()]

    address = ""
    spravka = ""
    for line in lines:
        if not address and ("ул." in line or "область" in line or "Москва" in line or "пер." in line or "ш." in line):
            address = line if line.endswith(".") else line + "."
        if "Справочная" in line and not spravka:
            spravka = line.split(":", 1)[-1].strip(" .")
    if not address and lines:
        address = lines[0] if lines[0].endswith(".") else lines[0] + "."

    parts = [f"<strong>Адрес:</strong> {address}" if address else "<strong>Адрес:</strong> Информация уточняется."]
    if spravka:
        parts.append(f"<strong>Справочная:</strong> {spravka}.")
    parts.append(
        f"Как добраться: ориентируйтесь по адресу {address if address else 'уточните адрес в справочной.'} "
        "Перед выездом проверьте маршрут в навигаторе с учетом дорожной ситуации. "
        "Если нужно уточнить вход или порядок посещения, заранее позвоните в справочную."
    )
    image_id = int(data.get("image") or 1661)
    return build_about_block("\r\n\r\n".join(parts), image_id)


def replace_about(content: str) -> str:
    m = re.search(r"<!-- wp:acf/block-about[\s\S]*?/-->", content)
    if not m:
        return content
    new_block = compact_about_block(m.group(0))
    return content[: m.start()] + new_block + content[m.end() :]


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for post_id, slug in PAGES:
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = replace_about(src)
            local = tdp / f"post_{post_id}_topfix.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_topfix.html"
            scp_upload(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")
            print(f"fixed {slug}", flush=True)
        ssh(f"cd {WP_ROOT} && wp cache flush")
        print("done", flush=True)


if __name__ == "__main__":
    main()
