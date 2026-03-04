import argparse
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path
from urllib import request


def run_cmd(cmd: list[str]) -> str:
    proc = subprocess.run(
        cmd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return (proc.stdout or "").strip()


def run_ssh(ssh_key: str, ssh_host: str, remote_cmd: str) -> str:
    return run_cmd(["ssh", "-i", ssh_key, ssh_host, remote_cmd])


def run_scp_download(ssh_key: str, remote_spec: str, local_path: Path) -> None:
    run_cmd(["scp", "-i", ssh_key, remote_spec, str(local_path)])


def run_scp_upload(ssh_key: str, local_path: Path, remote_spec: str) -> None:
    run_cmd(["scp", "-i", ssh_key, str(local_path), remote_spec])


def strip_tags(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html or "")


def count_sentences(html_fragment: str) -> int:
    text = strip_tags(html_fragment)
    parts = [p.strip() for p in re.split(r"[.!?…]+", text) if p.strip()]
    return len(parts)


def extract_h2_sections(main_html: str) -> dict[str, str]:
    matches = list(re.finditer(r"<h2[^>]*>(.*?)</h2>", main_html, flags=re.I | re.S))
    sections: dict[str, str] = {}
    for idx, match in enumerate(matches):
        heading = re.sub(r"\s+", " ", strip_tags(match.group(1))).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(main_html)
        sections[heading] = main_html[start:end]
    return sections


def validate_min_sentences(main_html: str) -> None:
    sections = extract_h2_sections(main_html)
    required_prefixes = [
        "Описание кладбища",
        "Услуги и виды захоронений",
        "Тарифы на услуги кладбища",
    ]
    for prefix in required_prefixes:
        found = next((h for h in sections if h.startswith(prefix)), "")
        if not found:
            raise RuntimeError(f"Required section missing: {prefix}")
        if count_sentences(sections[found]) < 5:
            raise RuntimeError(f"Section too short: {found}")


def api_chat(api_key: str, model: str, system: str, user: str) -> str:
    payload = {
        "model": model,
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
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def strip_fences(text: str) -> str:
    value = (text or "").strip()
    if value.startswith("```"):
        value = value.split("\n", 1)[-1]
        if value.endswith("```"):
            value = value[:-3]
    return value.strip()


def extract_json(text: str) -> str:
    cleaned = strip_fences(text)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end > start:
        return cleaned[start : end + 1]
    return cleaned


BLANK_INFOV2_RE = re.compile(
    r'<!-- wp:acf/block-infov2 (?:(?!-->).)*"block-title":""(?:(?!-->).)*/-->\s*',
    flags=re.S,
)


def find_target_blank_infov2_range(post_content: str) -> tuple[int, int] | None:
    matches = list(BLANK_INFOV2_RE.finditer(post_content))
    if not matches:
        return None
    anchor = post_content.find("<!-- wp:acf/block-place-layout-2 ")
    if anchor != -1:
        for m in matches:
            if m.start() > anchor:
                return (m.start(), m.end())
    m = matches[0]
    return (m.start(), m.end())


def replace_second_infov2_desc(post_content: str, new_html: str) -> str:
    target = find_target_blank_infov2_range(post_content)
    escaped = json.dumps(new_html, ensure_ascii=False)[1:-1]
    if not target:
        injected_block = (
            '<!-- wp:acf/block-infov2 {"name":"acf/block-infov2","data":{"block-title":"","_block-title":"field_64672495910e1",'
            '"image":"","_image":"field_6466f837084d0","desc":"'
            + escaped
            + '","_desc":"field_6466f846084d1"},"align":"wide","mode":"edit"} /-->'
        )
        anchor_re = re.compile(r'<!-- wp:acf/block-place-layout-2 [^\n]*/-->\s*', flags=re.S)
        anchor = anchor_re.search(post_content)
        if anchor:
            return post_content[:anchor.end()] + "\n\n" + injected_block + "\n\n" + post_content[anchor.end():]
        return post_content + "\n\n" + injected_block + "\n"
    start, end = target
    block = post_content[start:end]
    block = re.sub(
        r'"desc":"(?:\\.|[^"])*","_desc"',
        lambda _: f'"desc":"{escaped}","_desc"',
        block,
        count=1,
    )
    return post_content[:start] + block + post_content[end:]


def replace_faq_section(post_content: str, faq_html: str) -> str:
    block = f"<!-- wp:html -->\n{faq_html}\n<!-- /wp:html -->"
    wrapped_pattern = r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->'
    raw_pattern = r'<section class="seo-faq-bottom"[\s\S]*?</section>'
    cleaned = re.sub(wrapped_pattern, "", post_content, flags=re.S)
    cleaned = re.sub(raw_pattern, "", cleaned, flags=re.S)
    products_match = re.search(
        r'<!-- wp:shortcode -->\s*\[seo_random_products_dynamic[^\]]*\]\s*<!-- /wp:shortcode -->',
        cleaned,
        flags=re.S,
    )
    if products_match:
        return cleaned[:products_match.end()] + "\n\n" + block + cleaned[products_match.end():]
    return cleaned.rstrip() + "\n\n" + block + "\n"


def extract_wp_html_section_by_class(post_content: str, class_name: str) -> str:
    pattern = (
        r"<!-- wp:html -->\s*"
        + r'(<section class="' + re.escape(class_name) + r'"[\s\S]*?</section>)\s*'
        + r"<!-- /wp:html -->"
    )
    m = re.search(pattern, post_content, flags=re.S)
    if not m:
        return ""
    return f"<!-- wp:html -->\n{m.group(1)}\n<!-- /wp:html -->"


def ensure_etalon_extra_sections(post_content: str, etalon_content: str) -> str:
    required = ["seo-services-links", "seo-cemetery-links"]
    blocks_to_add = []
    for class_name in required:
        if class_name in post_content:
            continue
        etalon_block = extract_wp_html_section_by_class(etalon_content, class_name)
        if etalon_block:
            blocks_to_add.append(etalon_block)
    if not blocks_to_add:
        return post_content
    insert_payload = "\n\n".join(blocks_to_add) + "\n\n"
    faq_pattern = r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->'
    faq_match = re.search(faq_pattern, post_content, flags=re.S)
    if faq_match:
        return post_content[:faq_match.start()] + insert_payload + post_content[faq_match.start():]
    return post_content.rstrip() + "\n\n" + insert_payload


def remove_legacy_agent_cards(post_content: str) -> str:
    pattern = re.compile(
        r'\s*<!-- wp:acf/block-any-items [^\n]*"block-title":"Вызов ритуального агента"[^\n]*/-->\s*',
        flags=re.I,
    )
    return re.sub(pattern, "\n\n", post_content)


def normalize_free_plots_links_block(post_content: str) -> str:
    new_section = (
        '<section class="seo-free-plots-links" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">'
        '<h3 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">Бесплатные участки на кладбищах</h3>'
        '<p style="margin:0 0 12px; font-size:18px; line-height:1.5; color:#3f3f3f;">Выберите кладбище и перейдите на страницу с актуальной информацией:</p>'
        '<div style="display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;">'
        '<a href="https://mosritual.net/cemeteries/zakharinskoe-kladbishhe/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:20px; font-weight:700; text-align:center;">Захарьинское</a>'
        '<a href="https://mosritual.net/cemeteries/alabushevskoe-kladbishhe-5/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:20px; font-weight:700; text-align:center;">Алабушевское</a>'
        '<a href="https://mosritual.net/cemeteries-for-order/yastrebkovskoe-kladbishhe/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:20px; font-weight:700; text-align:center;">Ястребковское</a>'
        '<a href="https://mosritual.net/domodedovskoe-kladbishhe/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:20px; font-weight:700; text-align:center;">Домодедовское</a>'
        "</div></section>"
    )
    wrapped = f"<!-- wp:html -->\n{new_section}\n<!-- /wp:html -->"
    # Remove legacy plain text list variant.
    post_content = re.sub(
        r"<p>\s*Бесплатные участки на кладбищах:?\s*</p>\s*(?:<p>\s*[–-][^<]*</p>\s*){1,8}",
        "\n",
        post_content,
        flags=re.I,
    )
    post_content = re.sub(
        r"<!-- wp:paragraph -->\s*<p>\s*Бесплатные участки на кладбищах:?\s*</p>\s*<!-- /wp:paragraph -->\s*"
        r"(?:<!-- wp:paragraph -->\s*<p>\s*[–-][\s\S]*?</p>\s*<!-- /wp:paragraph -->\s*){1,8}",
        "\n",
        post_content,
        flags=re.I,
    )
    post_content = re.sub(
        r"Бесплатные участки на кладбищах:\s*(?:\r?\n\s*[–-].*){1,8}",
        "\n",
        post_content,
        flags=re.I,
    )
    existing = re.search(
        r'<!-- wp:html -->\s*<section class="seo-free-plots-links"[\s\S]*?</section>\s*<!-- /wp:html -->',
        post_content,
        flags=re.S,
    )
    if existing:
        return post_content[:existing.start()] + wrapped + post_content[existing.end():]
    insert_before = re.search(r"<!-- wp:acf/block-packages ", post_content)
    if insert_before:
        return post_content[:insert_before.start()] + wrapped + "\n\n" + post_content[insert_before.start():]
    return post_content.rstrip() + "\n\n" + wrapped + "\n"


def normalize_random_products_block(post_content: str) -> str:
    products_block = '<!-- wp:shortcode -->\n[seo_random_products_dynamic count="20"]\n<!-- /wp:shortcode -->'
    products_html_pattern = r'<!-- wp:html -->\s*<section class="seo-random-products"[\s\S]*?</section>\s*<!-- /wp:html -->'
    products_shortcode_pattern = r'<!-- wp:shortcode -->\s*\[seo_random_products_dynamic[^\]]*\]\s*<!-- /wp:shortcode -->'
    post_content = re.sub(products_html_pattern, "", post_content, flags=re.S)
    post_content = re.sub(products_shortcode_pattern, "", post_content, flags=re.S)
    faq_match = re.search(r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->', post_content, flags=re.S)
    if faq_match:
        return post_content[:faq_match.start()] + products_block + "\n\n" + post_content[faq_match.start():]
    return post_content.rstrip() + "\n\n" + products_block + "\n"


def enforce_seo_blocks_order(post_content: str) -> str:
    services_pattern = r'<!-- wp:html -->\s*<section class="seo-services-links"[\s\S]*?</section>\s*<!-- /wp:html -->'
    products_shortcode_pattern = r'<!-- wp:shortcode -->\s*\[seo_random_products_dynamic[^\]]*\]\s*<!-- /wp:shortcode -->'
    cemetery_pattern = r'<!-- wp:html -->\s*<section class="seo-cemetery-links"[\s\S]*?</section>\s*<!-- /wp:html -->'
    services_match = re.search(services_pattern, post_content, flags=re.S)
    cemetery_match = re.search(cemetery_pattern, post_content, flags=re.S)
    cleaned = re.sub(services_pattern, "", post_content, flags=re.S)
    cleaned = re.sub(products_shortcode_pattern, "", cleaned, flags=re.S)
    cleaned = re.sub(cemetery_pattern, "", cleaned, flags=re.S)
    blocks = []
    if services_match:
        blocks.append(services_match.group(0).strip())
    blocks.append('<!-- wp:shortcode -->\n[seo_random_products_dynamic count="20"]\n<!-- /wp:shortcode -->')
    if cemetery_match:
        blocks.append(cemetery_match.group(0).strip())
    payload = "\n\n".join(blocks) + "\n\n"
    faq_match = re.search(
        r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->',
        cleaned,
        flags=re.S,
    )
    if faq_match:
        return cleaned[:faq_match.start()] + payload + cleaned[faq_match.start():]
    return cleaned.rstrip() + "\n\n" + payload


def fetch_h1(url: str) -> str:
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", "ignore")
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.I | re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", strip_tags(m.group(1))).strip()


def gen_content(api_key: str, model: str, url: str, page_name: str) -> tuple[str, str]:
    system = (
        "Ты SEO-редактор для WordPress. Верни ТОЛЬКО валидный JSON без markdown. "
        "Никаких плейсхолдеров. Только читабельный русский текст. "
        "В faq_html обязательно должен быть видимый FAQ с заголовком <h2>Часто задаваемые вопросы</h2>."
    )
    user = (
        f"Сгенерируй JSON с ключами main_html и faq_html для страницы: {url}\n"
        f"Название страницы: {page_name}\n"
        "Требования для main_html:\n"
        "- H2: Описание кладбища {название}\n"
        "- H2: Услуги и виды захоронений\n"
        "- H2: Как оформить захоронение на кладбище {название}\n"
        "- H2: Тарифы на услуги кладбища {название}\n"
        "- В первых трех секциях минимум по 5 предложений.\n"
        "- Добавь H3: Как добраться до {название} и 2-3 абзаца.\n"
        "- Добавь нумерованный список шагов оформления.\n"
        "- Телефон: <a href=\"tel:+74952913351\">+7 495 291-33-51</a>\n"
        "Требования для faq_html:\n"
        "- section class=\"seo-faq-bottom\"\n"
        "- Внутри видимый заголовок H2: Часто задаваемые вопросы\n"
        "- 5 вопросов и ответов как HTML\n"
        "- Используй schema.org FAQ разметку в HTML атрибутах."
    )
    raw = api_chat(api_key, model, system, user)
    data = json.loads(extract_json(raw))
    main_html = str(data.get("main_html", "")).strip()
    faq_html = str(data.get("faq_html", "")).strip()
    if not main_html or not faq_html:
        raise RuntimeError("Empty generated html")
    if any(mark in main_html for mark in ("Ð", "Ñ", "�")) or any(mark in faq_html for mark in ("Ð", "Ñ", "�")):
        raise RuntimeError("Mojibake detected")
    validate_min_sentences(main_html)
    if "Часто задаваемые вопросы" not in faq_html:
        raise RuntimeError("Visible FAQ heading missing")
    return main_html, faq_html


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slug", required=True)
    parser.add_argument("--post-id", required=True, type=int)
    parser.add_argument("--url", required=True)
    parser.add_argument("--api-key", required=True)
    parser.add_argument("--model", default="gpt-4o")
    parser.add_argument("--ssh-host", default="slavab1j_root@slavab1j.beget.tech")
    parser.add_argument("--ssh-key", default=r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519")
    parser.add_argument("--wp-root", default="/home/s/slavab1j/mosritual.net/public_html")
    parser.add_argument("--etalon-post-id", default=8598, type=int)
    args = parser.parse_args()

    page_name = fetch_h1(args.url)
    if " - " in page_name:
        page_name = page_name.split(" - ", 1)[0].strip()
    if not page_name:
        page_name = args.slug.replace("-", " ").strip()

    main_html = ""
    faq_html = ""
    last_err = None
    for _ in range(3):
        try:
            main_html, faq_html = gen_content(args.api_key, args.model, args.url, page_name)
            break
        except Exception as exc:
            last_err = exc
            time.sleep(2)
    if not main_html or not faq_html:
        raise RuntimeError(f"Generation failed: {last_err}")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        local_src = tmp / f"post_{args.post_id}_src.html"
        remote_src = f"/home/s/slavab1j/post_{args.post_id}_src_tmp.html"
        etalon_local = tmp / f"post_{args.etalon_post_id}_etalon_src.html"
        etalon_remote = f"/home/s/slavab1j/post_{args.etalon_post_id}_etalon_src_tmp.html"
        run_ssh(args.ssh_key, args.ssh_host, f"cd {args.wp_root} && wp post get {args.post_id} --field=post_content > {remote_src}")
        run_ssh(args.ssh_key, args.ssh_host, f"cd {args.wp_root} && wp post get {args.etalon_post_id} --field=post_content > {etalon_remote}")
        run_scp_download(args.ssh_key, f"{args.ssh_host}:{remote_src}", local_src)
        run_scp_download(args.ssh_key, f"{args.ssh_host}:{etalon_remote}", etalon_local)
        content = local_src.read_text(encoding="utf-8")
        etalon_content = etalon_local.read_text(encoding="utf-8")

        updated = replace_second_infov2_desc(content, main_html)
        updated = replace_faq_section(updated, faq_html)
        updated = ensure_etalon_extra_sections(updated, etalon_content)
        updated = remove_legacy_agent_cards(updated)
        updated = normalize_random_products_block(updated)
        updated = normalize_free_plots_links_block(updated)
        updated = enforce_seo_blocks_order(updated)

        local_final = tmp / f"post_{args.post_id}_final.html"
        local_final.write_text(updated, encoding="utf-8")
        remote_final = f"/home/s/slavab1j/post_{args.post_id}_final_tmp.html"
        run_scp_upload(args.ssh_key, local_final, f"{args.ssh_host}:{remote_final}")
        run_ssh(args.ssh_key, args.ssh_host, f"cd {args.wp_root} && wp post update {args.post_id} {remote_final} --post_content")

    print(f"UPDATED slug={args.slug} post_id={args.post_id}")


if __name__ == "__main__":
    main()
