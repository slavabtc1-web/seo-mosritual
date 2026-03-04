from pathlib import Path

p = Path(r"C:/SEO/out/generate_apply_morg_batch_gpt4o.py")
lines = p.read_text(encoding="utf-8").splitlines()

start = next(i for i,l in enumerate(lines) if l.startswith("def compact_about_block("))
end = next(i for i,l in enumerate(lines) if l.startswith("def has_top_region_markers("))

block_text = '''def compact_about_block(block_about: str) -> str:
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
    data["description"] = "\\r\\n\\r\\n".join(short_parts)
    data["switch"] = str(data.get("switch", "0"))
    if not data.get("image"):
        data["image"] = DEFAULT_TOP_IMAGE_ID
    payload["data"] = data
    payload.setdefault("name", "acf/block-about")
    payload.setdefault("align", "wide")
    payload.setdefault("mode", "edit")
    return f'<!-- wp:acf/block-about {json.dumps(payload, ensure_ascii=False, separators=(",", ":"))} /-->'
'''

new_block = block_text.splitlines()
lines = lines[:start] + new_block + [""] + lines[end:]

for i, l in enumerate(lines):
    if "seo_title = f\"{page['title']}" in l:
        lines[i] = "            seo_title = f\"{page['title']}: адрес и порядок действий\""
    if "seo_desc = f\"{page['title']}" in l:
        lines[i] = "            seo_desc = f\"{page['title']}: адрес, телефоны, порядок действий для родственников, документы и FAQ.\""

p.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("line-patched")
