import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib import request
from urllib.parse import urlparse


SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"
MODEL = "openai/gpt-4o"
DEFAULT_TOP_IMAGE_ID = 1661

PAGES = [
    {
        "id": 1738,
        "slug": "morg-goroda-dubna",
        "title": "ÐœÐ¾Ñ€Ð³ Ð³Ð¾Ñ€Ð¾Ð´Ð° Ð”ÑƒÐ±Ð½Ð°",
        "url": "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-dubna/",
    },
    {
        "id": 1741,
        "slug": "morg-goroda-zvenigorod",
        "title": "ÐœÐ¾Ñ€Ð³ Ð³Ð¾Ñ€Ð¾Ð´Ð° Ð—Ð²ÐµÐ½Ð¸Ð³Ð¾Ñ€Ð¾Ð´",
        "url": "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-zvenigorod/",
    },
    {
        "id": 1744,
        "slug": "morg-goroda-klin",
        "title": "ÐœÐ¾Ñ€Ð³ Ð³Ð¾Ñ€Ð¾Ð´Ð° ÐšÐ»Ð¸Ð½",
        "url": "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-klin/",
    },
    {
        "id": 1751,
        "slug": "morg-goroda-kubinka",
        "title": "ÐœÐ¾Ñ€Ð³ Ð³Ð¾Ñ€Ð¾Ð´Ð° ÐšÑƒÐ±Ð¸Ð½ÐºÐ°",
        "url": "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-kubinka/",
    },
    {
        "id": 1754,
        "slug": "morg-goroda-protvino",
        "title": "ÐœÐ¾Ñ€Ð³ Ð³Ð¾Ñ€Ð¾Ð´Ð° ÐŸÑ€Ð¾Ñ‚Ð²Ð¸Ð½Ð¾",
        "url": "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-protvino/",
    },
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local_path: Path, remote_path: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local_path), f"{SSH_HOST}:{remote_path}"])


def api_chat(api_key: str, system: str, user: str) -> str:
    payload = {
        "model": MODEL,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        "https://neuroapi.host/v1/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def extract_json(text: str) -> dict:
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[-1]
        if s.endswith("```"):
            s = s[:-3]
    start = s.find("{")
    end = s.rfind("}")
    return json.loads(s[start : end + 1])


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_url(url: str) -> str:
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "ignore")


def fetch_headers_no_follow(url: str) -> tuple[int, str]:
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    opener = request.build_opener(NoRedirect, request.HTTPHandler(), request.HTTPSHandler())
    try:
        resp = opener.open(req, timeout=60)
        code = getattr(resp, "status", 0) or resp.getcode()
        location = str(resp.headers.get("Location", "")).strip()
        return int(code), location
    except request.HTTPError as e:
        return int(e.code), str(e.headers.get("Location", "")).strip()


def strip_scripts_styles(html: str) -> str:
    clean = re.sub(r"<script[^>]*>[\s\S]*?</script>", " ", html, flags=re.I)
    clean = re.sub(r"<style[^>]*>[\s\S]*?</style>", " ", clean, flags=re.I)
    clean = re.sub(r"<[^>]+>", " ", clean)
    clean = re.sub(r"\s+", " ", clean)
    return clean


def assert_no_mojibake(html: str, label: str) -> None:
    text = strip_scripts_styles(html)
    if re.search(r"[Ã‘ï¿½]", text):
        raise RuntimeError(f"Mojibake detected on {label}")


def assert_content_blocks_order(post_content: str, slug: str) -> None:
    required = [
        ("info", r"<!-- wp:acf/block-about[\s\S]*?/-->"),
        ("map", r"<!-- wp:acf/block-only-map[\s\S]*?/-->"),
        ("main_html", r"<!-- wp:html -->\s*<section style=\"margin:24px 0 6px;\">[\s\S]*?</section>\s*<!-- /wp:html -->"),
        ("products", r"<!-- wp:shortcode -->\s*\[seo_random_products_dynamic count=\"20\"\]\s*<!-- /wp:shortcode -->"),
        ("packages", r"<!-- wp:acf/block-packages[\s\S]*?/-->"),
        ("links", r"<!-- wp:html -->\s*<section class=\"seo-services-links\"[\s\S]*?</section>\s*<!-- /wp:html -->"),
        ("faq", r"<!-- wp:html -->\s*<section class=\"seo-faq-bottom\"[\s\S]*?</section>\s*<!-- /wp:html -->"),
    ]
    positions = []
    for name, pattern in required:
        m = re.search(pattern, post_content, flags=re.S)
        if not m:
            raise RuntimeError(f"{slug}: missing block {name}")
        positions.append((name, m.start()))
    if [n for n, _ in sorted(positions, key=lambda x: x[1])] != [n for n, _ in positions]:
        raise RuntimeError(f"{slug}: invalid block order")
    top = re.search(r"<!-- wp:acf/block-about[\s\S]*?/-->", post_content, flags=re.S)
    if not top or not re.search(r'"image":\d+', top.group(0)):
        raise RuntimeError(f"{slug}: top block-about image missing")
    map_block = re.search(r"<!-- wp:acf/block-only-map[\s\S]*?/-->", post_content, flags=re.S)
    if not map_block or "Ð¡Ñ…ÐµÐ¼Ð° Ð¿Ñ€Ð¾ÐµÐ·Ð´Ð°" not in map_block.group(0):
        raise RuntimeError(f"{slug}: map block route heading missing")


def pick_block(content: str, pattern: str) -> str:
    m = re.search(pattern, content, flags=re.S)
    return m.group(0).strip() if m else ""


def extract_escaped_field(block: str, field: str) -> str:
    m = re.search(rf'"{re.escape(field)}":"((?:\\\\.|[^"])*)"', block, flags=re.S)
    return m.group(1) if m else ""


def extract_wp_block_json(block: str) -> dict:
    start = block.find("{")
    end = block.rfind("}")
    if start < 0 or end <= start:
        return {}
    try:
        return json.loads(block[start : end + 1])
    except Exception:
        return {}


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s or "").replace("&nbsp;", " ").strip()


def compact_about_block(block_about: str) -> str:
    payload = extract_wp_block_json(block_about)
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
    short_parts = [f"<strong>Адрес:</strong> {address}" if address else "<strong>Адрес:</strong> Информация уточняется."]
    if spravka:
        short_parts.append(f"<strong>Справочная:</strong> {spravka}.")
    # Rule: +7 (495) 291-33-51 must be only in map block (single top occurrence).
    short_parts.append(
        f"Как добраться: ориентируйтесь по адресу {address if address else 'уточните адрес в справочной.'} "
        "Перед выездом проверьте маршрут в навигаторе с учетом дорожной ситуации. "
        "Если нужно уточнить вход или порядок посещения, заранее позвоните в справочную."
    )
    data["description"] = "\r\n\r\n".join(short_parts)
    data["switch"] = str(data.get("switch", "0"))
    if not data.get("image"):
        data["image"] = DEFAULT_TOP_IMAGE_ID
    payload["data"] = data
    payload.setdefault("name", "acf/block-about")
    payload.setdefault("align", "wide")
    payload.setdefault("mode", "edit")
    return f'<!-- wp:acf/block-about {json.dumps(payload, ensure_ascii=False, separators=(",", ":"))} /-->'

def has_top_region_markers(html: str) -> bool:
    h1 = html.find("<h1")
    map_h = html.find("Ð¡Ñ…ÐµÐ¼Ð° Ð¿Ñ€Ð¾ÐµÐ·Ð´Ð°")
    if h1 < 0 or map_h <= h1:
        return False
    chunk = html[h1:map_h]
    return ("<img" in chunk) and ("ÐšÐ°Ðº Ð´Ð¾Ð±Ñ€Ð°Ñ‚ÑŒÑÑ:" in chunk) and ("ÐÐ´Ñ€ÐµÑ:" in chunk)


def top_phone_count_in_region(html: str) -> int:
    h1 = html.find("<h1")
    map_h = html.find("Ð¡Ñ…ÐµÐ¼Ð° Ð¿Ñ€Ð¾ÐµÐ·Ð´Ð°")
    if h1 < 0 or map_h <= h1:
        return -1
    chunk = html[h1:map_h]
    return len(re.findall(r"\+7\s*\(495\)\s*291-33-51", chunk))


def build_block_about_from_infov2(infov2_block: str) -> str:
    desc = extract_escaped_field(infov2_block, "desc")
    if not desc:
        desc = "Ð˜Ð½Ñ„Ð¾Ñ€Ð¼Ð°Ñ†Ð¸Ñ ÑƒÑ‚Ð¾Ñ‡Ð½ÑÐµÑ‚ÑÑ Ð¿Ð¾ Ñ‚ÐµÐ»ÐµÑ„Ð¾Ð½Ñƒ +7 (495) 291-33-51."
    return (
        '<!-- wp:acf/block-about {"name":"acf/block-about","data":{"block-title":"","_block-title":"field_64633c762fff1",'
        f'"image":{DEFAULT_TOP_IMAGE_ID},"_image":"field_64633c812fff2","description":"{desc}","_description":"field_64633c8f2fff3",'
        '"switch":"0","_switch":"field_64633c9f2fff4"},"align":"wide","mode":"edit"} /-->'
    )


def normalize_map_block(map_block: str) -> str:
    if not map_block:
        return map_block
    normalized_text = (
        "\\u003cdiv\\u003eÐ°Ñˆ Ð¾Ñ‚Ñ€ÑƒÐ´Ð½Ð¸Ðº Ð¿Ñ€Ð¸ÐµÐ´ÐµÑ‚ Ðº Ð’Ð°Ð¼ Ð² Ñ‚ÐµÑ‡ÐµÐ½Ð¸Ðµ 45 Ð¼Ð¸Ð½ÑƒÑ‚.\\u003c/div\\u003e\\r\\n"
        "\\u003cdiv\\u003eÐ’Ñ‹Ð·Ð¾Ð² Ð°Ð³ÐµÐ½Ñ‚Ð° \\u003cspan style=\\u0022font-size: 10pt;\\u0022\\u003e\\u003cbig\\u003e\\u003cstrong\\u003e"
        "\\u003ca href=\\u0022tel:+74952913351\\u0022\\u003e+7 (495) 291-33-51\\u003c/a\\u003e\\u003c/strong\\u003e\\u003c/big\\u003e"
        "\\u003c/span\\u003e\\u003cstrong class=\\u0022red\\u0022\\u003e.\\u003c/strong\\u003e\\u003c/div\\u003e\\r\\n"
        "\\u003ch2 style=\\u0022text-align: left;\\u0022\\u003e\\u003cstrong\\u003eÐ¡Ñ…ÐµÐ¼Ð° Ð¿Ñ€Ð¾ÐµÐ·Ð´Ð°\\u003c/strong\\u003e\\u003c/h2\\u003e"
    )
    return re.sub(
        r'"block-text":"((?:\\\\.|[^"])*)"',
        lambda _: f'"block-text":"{normalized_text}"',
        map_block,
        count=1,
    )


def gen_sections(api_key: str, page: dict) -> dict:
    system = (
        "Ð¢Ñ‹ SEO-Ñ€ÐµÐ´Ð°ÐºÑ‚Ð¾Ñ€ Ñ€Ð¸Ñ‚ÑƒÐ°Ð»ÑŒÐ½Ð¾Ð³Ð¾ Ð°Ð¹Ñ‚Ð°. Ð’ÐµÑ€Ð½Ð¸ Ñ‚Ð¾Ð»ÑŒÐºÐ¾ JSON. "
        "Ð‘ÐµÐ· Ð²Ñ‹Ð´ÑƒÐ¼Ñ‹Ð²Ð°Ð½Ð¸ Ñ„Ð°ÐºÑ‚Ð¾Ð²: ÐµÐ»Ð¸ Ð½ÐµÑ‚ Ñ‚Ð¾Ñ‡Ð½Ñ‹Ñ… Ð´Ð°Ð½Ð½Ñ‹Ñ…, Ð¸Ð¿Ð¾Ð»ÑŒÐ·ÑƒÐ¹ Ð½ÐµÐ¹Ñ‚Ñ€Ð°Ð»ÑŒÐ½Ñ‹Ðµ Ñ„Ð¾Ñ€Ð¼ÑƒÐ»Ð¸Ñ€Ð¾Ð²ÐºÐ¸."
    )
    user = (
        f"Ð¡Ð´ÐµÐ»Ð°Ð¹ ÐºÐ¾Ð½Ñ‚ÐµÐ½Ñ‚ Ð´Ð» Ñ‚Ñ€Ð°Ð½Ð¸Ñ†Ñ‹ {page['url']} ({page['title']}). Ð’ÐµÑ€Ð½Ð¸ JSON Ð¾ Ñ‚Ñ€ÑƒÐºÑ‚ÑƒÑ€Ð¾Ð¹:\n"
        "{"
        "\"intro\":\"...\","
        "\"steps\":[\"...\"],"
        "\"docs\":[\"...\"],"
        "\"scenario_home\":\"...\","
        "\"scenario_hospital\":\"...\","
        "\"scenario_sme\":\"...\","
        "\"scenario_gruz200\":\"...\","
        "\"timing\":[\"...\"],"
        "\"mistakes\":[\"...\"],"
        "\"faq\":[{\"q\":\"...\",\"a\":\"...\"}]"
        "}\n"
        "Ð¢Ñ€ÐµÐ±Ð¾Ð²Ð°Ð½Ð¸: steps 5 Ð¿ÑƒÐ½ÐºÑ‚Ð¾Ð², docs 4 Ð¿ÑƒÐ½ÐºÑ‚Ð°, timing 4 Ð¿ÑƒÐ½ÐºÑ‚Ð°, mistakes 4 Ð¿ÑƒÐ½ÐºÑ‚Ð°, faq 7 Ð²Ð¾Ð¿Ñ€Ð¾Ð¾Ð². "
        "Ð¡Ñ‚Ð¸Ð»ÑŒ Ð¿Ð¾ÐºÐ¾Ð¹Ð½Ñ‹Ð¹, Ð¿Ñ€Ð°ÐºÑ‚Ð¸Ñ‡Ð½Ñ‹Ð¹."
    )
    return extract_json(api_chat(api_key, system, user))


def li_list(items: list[str]) -> str:
    return "\n".join([f"  <li>{x}</li>" for x in items])


def faq_section(page_title: str, faq_items: list[dict]) -> str:
    cards = []
    schema_items = []
    for qa in faq_items:
        q = qa.get("q", "").strip()
        a = qa.get("a", "").strip()
        if not q or not a:
            continue
        cards.append(
            f'<div style="margin:0 0 12px; padding:12px 14px; background:#fff; border:1px solid #dfdfdf; border-radius:8px;">'
            f'<h4 style="margin:0 0 6px; font-size:25px; line-height:1.25; color:#8f3f3a; font-weight:700;">{q}</h4>'
            f'<p style="margin:0; font-size:20px; line-height:1.6; color:#2f2f2f;">{a}</p></div>'
        )
        schema_items.append(
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
        )
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "FAQPage", "mainEntity": schema_items},
        ],
    }
    return (
        '<!-- wp:html -->\n'
        '<section class="seo-faq-bottom" style="margin:34px 0 0; padding:24px 26px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">\n'
        f'  <h2 style="margin:0 0 16px; font-size:34px; line-height:1.2; color:#2b2b2b;">FAQ Ð¿Ð¾ Ñ‚Ñ€Ð°Ð½Ð¸Ñ†Ðµ {page_title}</h2>\n'
        + "\n".join(cards)
        + '\n  <p style="margin:12px 0 0; font-size:16px; line-height:1.45; color:#6b6b6b;"><strong>Ð”Ð°Ñ‚Ð° Ð¾Ð±Ð½Ð¾Ð²Ð»ÐµÐ½Ð¸:</strong> 27.02.2026. Ð˜Ð½Ñ„Ð¾Ñ€Ð¼Ð°Ñ†Ð¸ Ð½Ð¾Ð¸Ñ‚ Ð¿Ñ€Ð°Ð²Ð¾Ñ‡Ð½Ñ‹Ð¹ Ñ…Ð°Ñ€Ð°ÐºÑ‚ÐµÑ€ Ð¸ Ð¼Ð¾Ð¶ÐµÑ‚ ÑƒÑ‚Ð¾Ñ‡Ð½Ñ‚ÑŒ Ð¿Ð¾ Ñ‚ÐµÐ»ÐµÑ„Ð¾Ð½Ñƒ ÑƒÑ‡Ñ€ÐµÐ¶Ð´ÐµÐ½Ð¸.</p>\n'
        + f'  <script type="application/ld+json">{json.dumps(graph, ensure_ascii=False)}</script>\n'
        + '</section>\n<!-- /wp:html -->'
    )


def build_content(page: dict, content: str, data: dict) -> str:
    info_about = pick_block(content, r'<!-- wp:acf/block-about[\s\S]*?/-->')
    info_infov2 = pick_block(content, r'<!-- wp:acf/block-infov2[\s\S]*?/-->')
    info = compact_about_block(info_about) if info_about else build_block_about_from_infov2(info_infov2)
    map_block = normalize_map_block(pick_block(content, r'<!-- wp:acf/block-only-map[\s\S]*?/-->'))
    packages = pick_block(content, r'<!-- wp:acf/block-packages[\s\S]*?/-->')

    main = (
        '<!-- wp:html -->\n<section style="margin:24px 0 6px;">\n'
        f'<p>{data["intro"]} Ð”Ð¾Ð¿Ð¾Ð»Ð½Ð¸Ñ‚ÐµÐ»ÑŒÐ½Ð¾ Ð¼Ð¾Ñ‚Ñ€Ð¸Ñ‚Ðµ Ñ€Ð°Ð·Ð´ÐµÐ» <a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/">Ð´Ð¾ÐºÑƒÐ¼ÐµÐ½Ñ‚Ñ‹ Ð½Ð° Ð¿Ð¾Ð³Ñ€ÐµÐ±ÐµÐ½Ð¸Ðµ</a>.</p>\n'
        '<h2>Ð§Ñ‚Ð¾ Ð´ÐµÐ»Ð°Ñ‚ÑŒ Ñ€Ð¾Ð´Ñ‚Ð²ÐµÐ½Ð½Ð¸ÐºÐ°Ð¼: Ð¿Ð¾ÑˆÐ°Ð³Ð¾Ð²Ð¾</h2>\n<ol>\n'
        + "\n".join([f"  <li>{x}</li>" for x in data["steps"][:5]])
        + '\n</ol>\n<h2>ÐšÐ°ÐºÐ¸Ðµ Ð´Ð¾ÐºÑƒÐ¼ÐµÐ½Ñ‚Ñ‹ Ð¾Ð±Ñ‹Ñ‡Ð½Ð¾ Ð½ÑƒÐ¶Ð½Ñ‹</h2>\n<ul>\n'
        + li_list(data["docs"][:4])
        + '\n</ul>\n'
        + '<p>Ð¢Ð¾Ñ‡Ð½Ñ‹Ð¹ Ð¿ÐµÑ€ÐµÑ‡ÐµÐ½ÑŒ Ð¼Ð¾Ð¶ÐµÑ‚ Ð¾Ñ‚Ð»Ð¸Ñ‡Ð°Ñ‚ÑŒ. ÐŸÐµÑ€ÐµÐ´ Ð²Ð¸Ð·Ð¸Ñ‚Ð¾Ð¼ Ð»ÑƒÑ‡ÑˆÐµ ÑƒÑ‚Ð¾Ñ‡Ð½Ð¸Ñ‚ÑŒ Ð¿Ð¸Ð¾Ðº Ð¿Ð¾ Ñ‚ÐµÐ»ÐµÑ„Ð¾Ð½Ñƒ Ð¿Ñ€Ð°Ð²Ð¾Ñ‡Ð½Ð¾Ð¹. Ð”Ð» Ð¿Ð»Ð°Ð½Ð¸Ñ€Ð¾Ð²Ð°Ð½Ð¸ Ð»ÐµÐ´ÑƒÑŽÑ‰ÐµÐ³Ð¾ ÑˆÐ°Ð³Ð° Ð¿Ð¾Ð»ÐµÐ·Ð½Ð¾ Ð·Ð°Ñ€Ð°Ð½ÐµÐµ Ð¿Ð¾Ð¼Ð¾Ñ‚Ñ€ÐµÑ‚ÑŒ <a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy/">ÐºÑ€ÐµÐ¼Ð°Ñ‚Ð¾Ñ€Ð¸Ð¸ ÐœÐ¾ÐºÐ²Ñ‹</a> Ð¸ <a href="https://mosritual.net/poleznaya-informaciya/kladbishha-moskvy/">ÐºÐ»Ð°Ð´Ð±Ð¸Ñ‰Ð° ÐœÐ¾ÐºÐ²Ñ‹</a>.</p>\n'
        + '<h2>Ð•Ð»Ð¸ Ð¸Ñ‚ÑƒÐ°Ñ†Ð¸ Ð¾Ñ‚Ð»Ð¸Ñ‡Ð°ÐµÑ‚</h2>\n'
        + f'<h3>Ð¡Ð¼ÐµÑ€Ñ‚ÑŒ Ð´Ð¾Ð¼Ð°</h3>\n<p>{data["scenario_home"]}</p>\n'
        + f'<h3>Ð¡Ð¼ÐµÑ€Ñ‚ÑŒ Ð² Ñ‚Ð°Ñ†Ð¸Ð¾Ð½Ð°Ñ€Ðµ</h3>\n<p>{data["scenario_hospital"]}</p>\n'
        + f'<h3>Ð¡ÑƒÐ´ÐµÐ±Ð½Ð¾-Ð¼ÐµÐ´Ð¸Ñ†Ð¸Ð½ÐºÐ¸Ð¹ Ð¿Ð¾Ñ€Ð´Ð¾Ðº</h3>\n<p>{data["scenario_sme"]}</p>\n'
        + f'<h3>ÐŸÐµÑ€ÐµÐ²Ð¾Ð·ÐºÐ° Ð¸Ð· Ð´Ñ€ÑƒÐ³Ð¾Ð³Ð¾ Ð³Ð¾Ñ€Ð¾Ð´Ð° (Ð“Ñ€ÑƒÐ· 200)</h3>\n<p>{data["scenario_gruz200"]}</p>\n'
        + '<h2>Ð¡Ñ€Ð¾ÐºÐ¸ Ð¸ Ñ‡Ñ‚Ð¾ Ð¼Ð¾Ð¶ÐµÑ‚ Ð¿Ð¾Ð²Ð»Ð¸Ñ‚ÑŒ Ð½Ð° Ð²Ñ‹Ð´Ð°Ñ‡Ñƒ Ð´Ð¾ÐºÑƒÐ¼ÐµÐ½Ñ‚Ð¾Ð²</h2>\n<ul>\n'
        + li_list(data["timing"][:4])
        + '\n</ul>\n'
        + '<p>Ð¡Ñ€Ð¾ÐºÐ¸ Ð²ÐµÐ³Ð´Ð° Ð¸Ð½Ð´Ð¸Ð²Ð¸Ð´ÑƒÐ°Ð»ÑŒÐ½Ñ‹, Ð¿Ð¾Ñ‚Ð¾Ð¼Ñƒ ÐºÐ»ÑŽÑ‡ÐµÐ²Ñ‹Ðµ Ñ‚Ð°Ñ‚ÑƒÑ‹ Ð»ÑƒÑ‡ÑˆÐµ ÑƒÑ‚Ð¾Ñ‡Ð½Ñ‚ÑŒ Ð¿Ð¾ Ñ‚ÐµÐ»ÐµÑ„Ð¾Ð½Ñƒ Ð¿ÐµÑ€ÐµÐ´ Ð²Ñ‹ÐµÐ·Ð´Ð¾Ð¼. ÐŸÐ¾Ð»Ð½Ñ‹Ð¹ Ð¿Ð¸Ð¾Ðº Ð¿Ñ€Ð¾Ñ„Ð¸Ð»ÑŒÐ½Ñ‹Ñ… ÑƒÑ‡Ñ€ÐµÐ¶Ð´ÐµÐ½Ð¸Ð¹ Ð´Ð¾Ñ‚ÑƒÐ¿ÐµÐ½ Ð½Ð° Ñ‚Ñ€Ð°Ð½Ð¸Ñ†Ðµ <a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/">Ð¼Ð¾Ñ€Ð³Ð¸ ÐœÐ¾ÐºÐ²Ñ‹</a>.</p>\n'
        + '<h2>Ð§Ð°Ñ‚Ñ‹Ðµ Ð¾ÑˆÐ¸Ð±ÐºÐ¸, Ð¸Ð·-Ð·Ð° ÐºÐ¾Ñ‚Ð¾Ñ€Ñ‹Ñ… Ñ‚ÐµÑ€ÐµÑ‚ Ð²Ñ€ÐµÐ¼</h2>\n<ul>\n'
        + li_list(data["mistakes"][:4])
        + '\n</ul>\n</section>\n<!-- /wp:html -->'
    )

    links = (
        '<!-- wp:html -->\n<section class="seo-services-links" style="margin:22px 0 10px; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">'
        '<h3 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">ÐŸÐ¾Ð»ÐµÐ·Ð½Ñ‹Ðµ Ñ‚Ñ€Ð°Ð½Ð¸Ñ†Ñ‹ Ð¸ ÑƒÐ»ÑƒÐ³Ð¸</h3>'
        '<p style="margin:0 0 12px; font-size:18px; line-height:1.5; color:#3f3f3f;">Ð‘Ñ‹Ñ‚Ñ€Ñ‹Ðµ Ð¿ÐµÑ€ÐµÑ…Ð¾Ð´Ñ‹ Ð¿Ð¾ ÐºÐ»ÑŽÑ‡ÐµÐ²Ñ‹Ð¼ Ñ€Ð°Ð·Ð´ÐµÐ»Ð°Ð¼:</p>'
        '<div style="display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;">'
        '<a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Ð’Ðµ Ð¼Ð¾Ñ€Ð³Ð¸ ÐœÐ¾ÐºÐ²Ñ‹</span><span style="font-weight:700; color:#8f3f3a;">â†’</span></a>'
        '<a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Ð”Ð¾ÐºÑƒÐ¼ÐµÐ½Ñ‚Ñ‹ Ð½Ð° Ð¿Ð¾Ð³Ñ€ÐµÐ±ÐµÐ½Ð¸Ðµ</span><span style="font-weight:700; color:#8f3f3a;">â†’</span></a>'
        '<a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>ÐšÑ€ÐµÐ¼Ð°Ñ‚Ð¾Ñ€Ð¸Ð¸ ÐœÐ¾ÐºÐ²Ñ‹</span><span style="font-weight:700; color:#8f3f3a;">â†’</span></a>'
        '<a href="https://mosritual.net/poleznaya-informaciya/kladbishha-moskvy/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>ÐšÐ»Ð°Ð´Ð±Ð¸Ñ‰Ð° ÐœÐ¾ÐºÐ²Ñ‹</span><span style="font-weight:700; color:#8f3f3a;">â†’</span></a>'
        '<a href="https://mosritual.net/services/vyzov-ritualnogo-agenta/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Ð’Ñ‹Ð·Ð¾Ð² Ñ€Ð¸Ñ‚ÑƒÐ°Ð»ÑŒÐ½Ð¾Ð³Ð¾ Ð°Ð³ÐµÐ½Ñ‚Ð°</span><span style="font-weight:700; color:#8f3f3a;">â†’</span></a>'
        '<a href="https://mosritual.net/services/ritual-transport/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Ð Ð¸Ñ‚ÑƒÐ°Ð»ÑŒÐ½Ñ‹Ð¹ Ñ‚Ñ€Ð°Ð½Ð¿Ð¾Ñ€Ñ‚</span><span style="font-weight:700; color:#8f3f3a;">â†’</span></a>'
        "</div></section>\n<!-- /wp:html -->"
    )

    faq = faq_section(page["title"], data["faq"])
    body = "\n\n".join(
        [
            info,
            map_block,
            main,
            '<!-- wp:shortcode -->\n[seo_random_products_dynamic count="20"]\n<!-- /wp:shortcode -->',
            packages,
            links,
            faq,
        ]
    )
    final_body = body.strip() + "\n"
    assert_content_blocks_order(final_body, page["slug"])
    assert_no_mojibake(final_body, f"local content {page['slug']}")
    return final_body


def main():
    api_key = os.environ.get("NEUROAPI_KEY", "").strip()
    if not api_key:
        raise RuntimeError("NEUROAPI_KEY environment variable is required")
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for page in PAGES:
            print(f"=== {page['slug']} ===")
            src = ssh(f"cd {WP_ROOT} && wp post get {page['id']} --field=post_content")
            data = gen_sections(api_key, page)
            final_html = build_content(page, src, data)
            local = td_path / f"post_{page['id']}_final.html"
            local.write_text(final_html, encoding="utf-8")
            remote_tmp = f"/home/s/slavab1j/post_{page['id']}_morg_final.html"
            scp_upload(local, remote_tmp)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {page['id']} {remote_tmp}")
            seo_title = f"{page['title']}: адрес и порядок действий"
            seo_desc = f"{page['title']}: адрес, телефоны, порядок действий для родственников, документы и FAQ."
            ssh(f"cd {WP_ROOT} && wp post update {page['id']} --post_title='{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {page['id']} rank_math_title '{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {page['id']} rank_math_description '{seo_desc}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {page['id']} _yoast_wpseo_title '{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {page['id']} _yoast_wpseo_metadesc '{seo_desc}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {page['id']} rank_math_canonical_url '{page['url']}'")
            ssh(f"cd {WP_ROOT} && rm -rf {WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{page['slug']}*")
            clean_html = fetch_url(page["url"])
            assert_no_mojibake(clean_html, f"published page {page['slug']}")
            if not has_top_region_markers(clean_html):
                print(f"WARN {page['slug']}: top region markers incomplete")
            top_phone_count = top_phone_count_in_region(clean_html)
            if top_phone_count != 1:
                raise RuntimeError(f"{page['slug']}: top region +7 (495) 291-33-51 count = {top_phone_count} (expected 1)")
            if len(re.findall(r'class=\"seo-services-links\"', clean_html)) != 1:
                raise RuntimeError(f"{page['slug']}: seo-services-links block count != 1")
            if len(re.findall(r'class=\"seo-faq-bottom\"', clean_html)) != 1:
                raise RuntimeError(f"{page['slug']}: seo-faq-bottom block count != 1")
            if not re.search(r"/wp-json/mos/v1/random-products|seo-random-products", clean_html):
                raise RuntimeError(f"{page['slug']}: products block marker missing")
            code, location = fetch_headers_no_follow(page["url"] + "?preview=true")
            expected_path = urlparse(page["url"]).path
            if code != 301:
                raise RuntimeError(f"{page['slug']}: preview status {code} (expected 301)")
            if expected_path.rstrip("/") not in location:
                raise RuntimeError(f"{page['slug']}: preview redirect location mismatch")
        ssh(f"cd {WP_ROOT} && wp cache flush")
    print("DONE 5 pages")


if __name__ == "__main__":
    main()



