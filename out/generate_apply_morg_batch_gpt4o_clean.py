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
        "id": 1791,
        "slug": "morg-goroda-orekhovo-zuevo",
        "title": "???? ?????? ???????-?????",
        "url": "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-orekhovo-zuevo/",
    },
    {
        "id": 1794,
        "slug": "morg-goroda-pavlovskijj-posad",
        "title": "???? ?????? ?????????? ?????",
        "url": "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/morg-goroda-pavlovskijj-posad/",
    },
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def api_chat(api_key: str, system: str, user: str) -> str:
    body = {
        "model": MODEL,
        "temperature": 0.4,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    req = request.Request(
        "https://neuroapi.host/v1/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with request.urlopen(req, timeout=180) as resp:
        raw = resp.read().decode("utf-8", "replace")
    obj = json.loads(raw)
    return obj["choices"][0]["message"]["content"]


def extract_json(s: str) -> dict:
    s = s.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.S)
    start = s.find("{")
    end = s.rfind("}")
    if start < 0 or end <= start:
        raise RuntimeError("Model did not return JSON")
    return json.loads(s[start : end + 1])


def fetch_url(url: str) -> str:
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


class NoRedirect(request.HTTPErrorProcessor):
    def http_response(self, req, resp):
        return resp
    https_response = http_response


def fetch_headers_no_follow(url: str) -> tuple[int, str]:
    opener = request.build_opener(NoRedirect)
    req = request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
    with opener.open(req, timeout=60) as resp:
        return resp.getcode(), resp.headers.get("Location", "")


def assert_no_mojibake(text: str, where: str):
    if re.search(r"[ÐÑ]", text):
        raise RuntimeError(f"{where}: mojibake detected")


def pick_block(content: str, pattern: str) -> str:
    m = re.search(pattern, content, flags=re.S)
    return m.group(0).strip() if m else ""


def assert_content_blocks_order(post_content: str, slug: str):
    patterns = [
        ("about", r"<!-- wp:acf/block-about[\s\S]*?/-->"),
        ("map", r"<!-- wp:acf/block-only-map[\s\S]*?/-->"),
        ("products", r"\[seo_random_products_dynamic"),
        ("packages", r"<!-- wp:acf/block-packages[\s\S]*?/-->"),
        ("links", r'class=\"seo-services-links\"'),
        ("faq", r'class=\"seo-faq-bottom\"'),
    ]
    positions = []
    for name, p in patterns:
        m = re.search(p, post_content, flags=re.S)
        if not m:
            raise RuntimeError(f"{slug}: missing block {name}")
        positions.append((name, m.start()))
    if [n for n, _ in sorted(positions, key=lambda x: x[1])] != [n for n, _ in positions]:
        raise RuntimeError(f"{slug}: invalid block order")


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


def extract_escaped_field(block: str, field: str) -> str:
    m = re.search(rf'"{re.escape(field)}":"((?:\\\\.|[^"])*)"', block, flags=re.S)
    return m.group(1) if m else ""


def build_block_about_from_infov2(infov2_block: str) -> str:
    desc = extract_escaped_field(infov2_block, "desc")
    if not desc:
        desc = "Информация уточняется по телефону +7 (495) 291-33-51."
    return (
        '<!-- wp:acf/block-about {"name":"acf/block-about","data":{"block-title":"","_block-title":"field_64633c762fff1",'
        f'"image":{DEFAULT_TOP_IMAGE_ID},"_image":"field_64633c812fff2","description":"{desc}","_description":"field_64633c8f2fff3",'
        '"switch":"0","_switch":"field_64633c9f2fff4"},"align":"wide","mode":"edit"} /-->'
    )


def normalize_map_block(map_block: str) -> str:
    if not map_block:
        return map_block
    normalized_text = (
        "\\u003cdiv\\u003eНаш сотрудник приедет к Вам в течение 45 минут.\\u003c/div\\u003e\\r\\n"
        "\\u003cdiv\\u003eВызов агента \\u003cspan style=\\u0022font-size: 10pt;\\u0022\\u003e\\u003cbig\\u003e\\u003cstrong\\u003e"
        "\\u003ca href=\\u0022tel:+74952913351\\u0022\\u003e+7 (495) 291-33-51\\u003c/a\\u003e\\u003c/strong\\u003e\\u003c/big\\u003e"
        "\\u003c/span\\u003e\\u003cstrong class=\\u0022red\\u0022\\u003e.\\u003c/strong\\u003e\\u003c/div\\u003e\\r\\n"
        "\\u003ch2 style=\\u0022text-align: left;\\u0022\\u003e\\u003cstrong\\u003eСхема проезда\\u003c/strong\\u003e\\u003c/h2\\u003e"
    )
    return re.sub(r'"block-text":"((?:\\\\.|[^"])*)"', lambda _: f'"block-text":"{normalized_text}"', map_block, count=1)


def has_top_region_markers(html: str) -> bool:
    h1 = html.find("<h1")
    map_h = html.find("Схема проезда")
    if h1 < 0 or map_h <= h1:
        return False
    chunk = html[h1:map_h]
    return ("<img" in chunk) and ("Как добраться:" in chunk) and ("Адрес:" in chunk)


def top_phone_count_in_region(html: str) -> int:
    h1 = html.find("<h1")
    map_h = html.find("Схема проезда")
    if h1 < 0 or map_h <= h1:
        return -1
    chunk = html[h1:map_h]
    return len(re.findall(r"\+7\s*\(495\)\s*291-33-51", chunk))


def gen_sections(api_key: str, page: dict) -> dict:
    system = (
        "?? SEO-???????? ??????????? ?????. ????? ?????? JSON. "
        "??? ??????????? ??????: ???? ??? ?????? ??????, ????????? ??????????? ????????????."
    )
    user = (
        f"?????? ??????? ??? ???????? {page['url']} ({page['title']}). ????? JSON ?? ??????????:
"
        "{"intro":"...","steps":["..."],"docs":["..."],"scenario_home":"...","scenario_hospital":"...","scenario_sme":"...","scenario_gruz200":"...","timing":["..."],"mistakes":["..."],"faq":[{"q":"...","a":"..."}]}
"
        "??????????: steps 5 ???????, docs 4 ??????, timing 4 ??????, mistakes 4 ??????, faq 7 ????????. ????? ?????????, ??????????."
    )
    last_err = None
    for _ in range(3):
        try:
            return extract_json(api_chat(api_key, system, user))
        except Exception as e:
            last_err = e
    raise RuntimeError(f"{page['slug']}: model JSON parse failed after retries: {last_err}")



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
        schema_items.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}})
    graph = {"@context": "https://schema.org", "@graph": [{"@type": "FAQPage", "mainEntity": schema_items}]}
    return (
        '<!-- wp:html -->\n'
        '<section class="seo-faq-bottom" style="margin:34px 0 0; padding:24px 26px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">\n'
        f'  <h2 style="margin:0 0 16px; font-size:34px; line-height:1.2; color:#2b2b2b;">FAQ по странице {page_title}</h2>\n'
        + "\n".join(cards)
        + '\n  <p style="margin:12px 0 0; font-size:16px; line-height:1.45; color:#6b6b6b;"><strong>Дата обновления:</strong> 27.02.2026. Информация носит справочный характер и может уточняться по телефону учреждения.</p>\n'
        + f'  <script type="application/ld+json">{json.dumps(graph, ensure_ascii=False)}</script>\n'
        + '</section>\n<!-- /wp:html -->'
    )


def build_content(page: dict, content: str, data: dict) -> str:
    info_about = pick_block(content, r'<!-- wp:acf/block-about[\s\S]*?/-->')
    info_infov2 = pick_block(content, r'<!-- wp:acf/block-infov2[\s\S]*?/-->')
    info_source = info_about if info_about else build_block_about_from_infov2(info_infov2)
    info = compact_about_block(info_source)
    map_block = normalize_map_block(pick_block(content, r'<!-- wp:acf/block-only-map[\s\S]*?/-->'))
    packages = pick_block(content, r'<!-- wp:acf/block-packages[\s\S]*?/-->')

    main = (
        '<!-- wp:html -->\n<section style="margin:24px 0 6px;">\n'
        f'<p>{data["intro"]} Дополнительно смотрите раздел <a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/">документы на погребение</a>.</p>\n'
        '<h2>Что делать родственникам: пошагово</h2>\n<ol>\n'
        + "\n".join([f"  <li>{x}</li>" for x in data["steps"][:5]])
        + '\n</ol>\n<h2>Какие документы обычно нужны</h2>\n<ul>\n'
        + li_list(data["docs"][:4])
        + '\n</ul>\n'
        + '<p>Точный перечень может отличаться. Перед визитом лучше уточнить список по телефону справочной. Для планирования следующего шага полезно заранее посмотреть <a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy/">крематории Москвы</a> и <a href="https://mosritual.net/poleznaya-informaciya/kladbishha-moskvy/">кладбища Москвы</a>.</p>\n'
        + '<h2>Если ситуация отличается</h2>\n'
        + f'<h3>Смерть дома</h3>\n<p>{data["scenario_home"]}</p>\n'
        + f'<h3>Смерть в стационаре</h3>\n<p>{data["scenario_hospital"]}</p>\n'
        + f'<h3>Судебно-медицинский порядок</h3>\n<p>{data["scenario_sme"]}</p>\n'
        + f'<h3>Перевозка из другого города (Груз 200)</h3>\n<p>{data["scenario_gruz200"]}</p>\n'
        + '<h2>Сроки и что может повлиять на выдачу документов</h2>\n<ul>\n'
        + li_list(data["timing"][:4])
        + '\n</ul>\n'
        + '<p>Сроки всегда индивидуальны, поэтому ключевые статусы лучше уточнять по телефону перед выездом. Полный список профильных учреждений доступен на странице <a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/">морги Москвы</a>.</p>\n'
        + '<h2>Частые ошибки, из-за которых теряется время</h2>\n<ul>\n'
        + li_list(data["mistakes"][:4])
        + '\n</ul>\n</section>\n<!-- /wp:html -->'
    )

    links = (
        '<!-- wp:html -->\n<section class="seo-services-links" style="margin:22px 0 10px; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">'
        '<h3 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">Полезные страницы и услуги</h3>'
        '<p style="margin:0 0 12px; font-size:18px; line-height:1.5; color:#3f3f3f;">Быстрые переходы по ключевым разделам:</p>'
        '<div style="display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;">'
        '<a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Все морги Москвы</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        '<a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Документы на погребение</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        '<a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Крематории Москвы</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        '<a href="https://mosritual.net/poleznaya-informaciya/kladbishha-moskvy/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Кладбища Москвы</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        '<a href="https://mosritual.net/services/vyzov-ritualnogo-agenta/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Вызов ритуального агента</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        '<a href="https://mosritual.net/services/ritual-transport/" style="display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; background:#fff; border:1px solid #dcdcdc; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:20px; font-weight:700;"><span>Ритуальный транспорт</span><span style="font-weight:700; color:#8f3f3a;">→</span></a>'
        '</div></section>\n<!-- /wp:html -->'
    )

    faq = faq_section(page["title"], data["faq"])
    body = "\n\n".join([
        info,
        map_block,
        main,
        '<!-- wp:shortcode -->\n[seo_random_products_dynamic count="20"]\n<!-- /wp:shortcode -->',
        packages,
        links,
        faq,
    ])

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
            print(f"=== {page['slug']} ===", flush=True)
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
                print(f"WARN {page['slug']}: top region markers incomplete", flush=True)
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

    print("DONE 5 pages", flush=True)


if __name__ == "__main__":
    main()


