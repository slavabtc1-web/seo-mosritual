import re
import subprocess
import tempfile
import json
from pathlib import Path


SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

PAGES = [
    {
        "id": 1660,
        "slug": "mo-moniki-im-m-f-vladimirskogo",
        "address": "ÐœÐ¾ÑÐºÐ²Ð°, ÑƒÐ». Ð©ÐµÐ¿ÐºÐ¸Ð½Ð°, 61/2, ÐºÐ¾Ñ€Ð¿ÑƒÑ 1.",
        "spravka": "+7 (495) 681-35-09",
        "medspravka": "+7 (495) 149-73-18",
    },
    {
        "id": 1697,
        "slug": "morg-goroda-volokolamsk",
        "address": "ÐœÐ¾ÑÐºÐ¾Ð²ÑÐºÐ°Ñ Ð¾Ð±Ð»Ð°ÑÑ‚ÑŒ, Ð³. Ð’Ð¾Ð»Ð¾ÐºÐ¾Ð»Ð°Ð¼ÑÐº, Ð Ð¸Ð¶ÑÐºÐ¾Ðµ Ñˆ., 41.",
        "spravka": "+7 (496) 362-70-65",
        "medspravka": "+7 (495) 291-33-51",
    },
    {
        "id": 1708,
        "slug": "morg-goroda-golicyno",
        "address": "ÐœÐ¾ÑÐºÐ¾Ð²ÑÐºÐ°Ñ Ð¾Ð±Ð»Ð°ÑÑ‚ÑŒ, Ð³. ÐžÐ´Ð¸Ð½Ñ†Ð¾Ð²Ð¾, ÑƒÐ». ÐœÐ°Ñ€ÑˆÐ°Ð»Ð° Ð‘Ð¸Ñ€ÑŽÐ·Ð¾Ð²Ð°, Ð´. 5.",
        "spravka": "",
        "medspravka": "+7 (495) 291-33-51",
    },
    {
        "id": 1710,
        "slug": "morg-goroda-dedovsk",
        "address": "ÐœÐ¾ÑÐºÐ¾Ð²ÑÐºÐ°Ñ Ð¾Ð±Ð»Ð°ÑÑ‚ÑŒ, Ð³. Ð”ÐµÐ´Ð¾Ð²ÑÐº, Ð‘Ð¾Ð»ÑŒÐ½Ð¸Ñ‡Ð½Ð°Ñ ÑƒÐ»., 5.",
        "spravka": "",
        "medspravka": "+7 (495) 291-33-51",
    },
    {
        "id": 1714,
        "slug": "morg-goroda-zarajjsk",
        "address": "ÐœÐ¾ÑÐºÐ¾Ð²ÑÐºÐ°Ñ Ð¾Ð±Ð»Ð°ÑÑ‚ÑŒ, Ð³. Ð—Ð°Ñ€Ð°Ð¹ÑÐº, ÑƒÐ». ÐžÐºÑ‚ÑÐ±Ñ€ÑŒÑÐºÐ°Ñ, Ð´. 5.",
        "spravka": "+7 (49666) 2-43-32",
        "medspravka": "+7 (495) 291-33-51",
    },
    {
        "id": 1719,
        "slug": "morg-goroda-egorevsk",
        "address": "ÐœÐ¾ÑÐºÐ¾Ð²ÑÐºÐ°Ñ Ð¾Ð±Ð»Ð°ÑÑ‚ÑŒ, Ð³. Ð•Ð³Ð¾Ñ€ÑŒÐµÐ²ÑÐº, ÑƒÐ». Ð–ÑƒÐºÐ¾Ð²Ð° Ð“Ð¾Ñ€Ð°, 19.",
        "spravka": "+7 (49640) 3-47-61, +7 (49640) 3-07-31",
        "medspravka": "+7 (495) 291-33-51",
    },
    {
        "id": 1721,
        "slug": "morg-goroda-kashira",
        "address": "ÐœÐ¾ÑÐºÐ¾Ð²ÑÐºÐ°Ñ Ð¾Ð±Ð»Ð°ÑÑ‚ÑŒ, Ð³. ÐšÐ°ÑˆÐ¸Ñ€Ð°, Ð‘Ð¾Ð»ÑŒÐ½Ð¸Ñ‡Ð½Ñ‹Ð¹ Ð¿ÐµÑ€ÐµÑƒÐ»Ð¾Ðº, 2.",
        "spravka": "+7 (49669) 3-80-26",
        "medspravka": "+7 (495) 291-33-51",
    },
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\r\\n")


def build_about_block(desc_html: str, image_id: int = 1661) -> str:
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


def short_description(address: str, spravka: str, medspravka: str) -> str:
    parts = [f"<strong>ÐÐ´Ñ€ÐµÑ:</strong> {address}"]
    if spravka:
        parts.append(f"<strong>Ð¡Ð¿Ñ€Ð°Ð²Ð¾Ñ‡Ð½Ð°Ñ:</strong> {spravka}")
    # Only show medspravka if it differs from main line â€” to avoid duplicate +7(495)291-33-51
    # The map block already shows 291-33-51 as "Ð’Ñ‹Ð·Ð¾Ð² Ð°Ð³ÐµÐ½Ñ‚Ð°", so we skip repeating it here
    main_number = "291-33-51"
    if medspravka and main_number not in medspravka and medspravka != spravka:
        tel = medspravka.replace(" ", "").replace("(", "").replace(")", "").replace("-", "")
        parts.append(f'<strong>Ð“Ð¾Ñ‚Ð¾Ð²Ð½Ð¾ÑÑ‚ÑŒ Ð¼ÐµÐ´Ð¸Ñ†Ð¸Ð½ÑÐºÐ¾Ð¹ ÑÐ¿Ñ€Ð°Ð²ÐºÐ¸:</strong> <a href="tel:{tel}">{medspravka}</a>.')
    parts.append(
        f"ÐšÐ°Ðº Ð´Ð¾Ð±Ñ€Ð°Ñ‚ÑŒÑÑ: Ð¾Ñ€Ð¸ÐµÐ½Ñ‚Ð¸Ñ€ÑƒÐ¹Ñ‚ÐµÑÑŒ Ð¿Ð¾ Ð°Ð´Ñ€ÐµÑÑƒ {address} ÐŸÐµÑ€ÐµÐ´ Ð²Ñ‹ÐµÐ·Ð´Ð¾Ð¼ Ð¿Ñ€Ð¾Ð²ÐµÑ€ÑŒÑ‚Ðµ Ð¼Ð°Ñ€ÑˆÑ€ÑƒÑ‚ Ð² Ð½Ð°Ð²Ð¸Ð³Ð°Ñ‚Ð¾Ñ€Ðµ Ñ ÑƒÑ‡ÐµÑ‚Ð¾Ð¼ Ð´Ð¾Ñ€Ð¾Ð¶Ð½Ð¾Ð¹ ÑÐ¸Ñ‚ÑƒÐ°Ñ†Ð¸Ð¸. "
        "Ð•ÑÐ»Ð¸ Ð½ÑƒÐ¶Ð½Ð¾ ÑƒÑ‚Ð¾Ñ‡Ð½Ð¸Ñ‚ÑŒ Ð²Ñ…Ð¾Ð´ Ð¸Ð»Ð¸ Ð¿Ð¾Ñ€ÑÐ´Ð¾Ðº Ð¿Ð¾ÑÐµÑ‰ÐµÐ½Ð¸Ñ, Ð·Ð°Ñ€Ð°Ð½ÐµÐµ Ð¿Ð¾Ð·Ð²Ð¾Ð½Ð¸Ñ‚Ðµ Ð² ÑÐ¿Ñ€Ð°Ð²Ð¾Ñ‡Ð½ÑƒÑŽ."
    )
    return "\r\n\r\n".join(parts)


def replace_about_desc(content: str, new_desc_html: str) -> str:
    block_start = content.find("<!-- wp:acf/block-about ")
    if block_start < 0:
        raise RuntimeError("block-about not found")
    block_end = content.find("/-->", block_start)
    if block_end < 0:
        raise RuntimeError("block-about end not found")
    block_end += 4
    new_block = build_about_block(new_desc_html)
    return content[:block_start] + new_block + content[block_end:]


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for page in PAGES:
            post_id = page["id"]
            slug = page["slug"]
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = replace_about_desc(src, short_description(page["address"], page["spravka"], page["medspravka"]))
            if "ÐœÐ¸ÑÑÐ¸Ñ" in fixed:
                fixed = fixed.replace("ÐœÐ¸ÑÑÐ¸Ñ", "Ð£Ð´Ð°Ð»ÐµÐ½Ð¾")
            local = tdp / f"post_{post_id}_header_fixed.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_header_fixed.html"
            scp_upload(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")
            ssh(
                f"cd {WP_ROOT} && rm -rf {WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}*"
            )
            print(f"fixed {slug}", flush=True)
        ssh(f"cd {WP_ROOT} && wp cache flush")
        print("done", flush=True)


if __name__ == "__main__":
    main()


