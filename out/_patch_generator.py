from pathlib import Path
import re

p = Path(r"C:/SEO/out/generate_apply_morg_batch_gpt4o.py")
s = p.read_text(encoding="utf-8")

compact_block = '''def compact_about_block(block_about: str) -> str:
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
        address = (lines[0] if lines[0].endswith(".") else lines[0] + ".")
    short_parts = [f"<strong>Адрес:</strong> {address}" if address else "<strong>Адрес:</strong> Информация уточняется."]
    if spravka:
        short_parts.append(f"<strong>Справочная:</strong> {spravka}.")
    # Rule: the +7 (495) 291-33-51 number must appear only once in top region (map block).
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

s = re.sub(r"def compact_about_block\(block_about: str\) -> str:[\s\S]*?return f'<!-- wp:acf/block-about \{json\.dumps\(payload, ensure_ascii=False, separators=\(\",\", \":\"\)\)\} /-->'\n", compact_block + "\n", s, count=1)

s = s.replace('return ("<img" in chunk) and ("Как добрать:" in chunk) and ("дре:" in chunk)',
              'return ("<img" in chunk) and ("Как добраться:" in chunk) and ("Адрес:" in chunk)')
s = s.replace('desc = "Информаци уточнет по телефону +7 (495) 291-33-51."',
              'desc = "Информация уточняется по телефону +7 (495) 291-33-51."')
s = s.replace('\\u003cdiv\\u003eаш отрудник приедет к Вам в течение 45 минут.\\u003c/div\\u003e\\r\\n',
              '\\u003cdiv\\u003eНаш сотрудник приедет к Вам в течение 45 минут.\\u003c/div\\u003e\\r\\n')

if 'def top_phone_count_in_region(' not in s:
    s = s.replace(
        'def build_block_about_from_infov2(infov2_block: str) -> str:\n',
        'def top_phone_count_in_region(html: str) -> int:\n'
        '    h1 = html.find("<h1")\n'
        '    map_h = html.find("Схема проезда")\n'
        '    if h1 < 0 or map_h <= h1:\n'
        '        return -1\n'
        '    chunk = html[h1:map_h]\n'
        '    return len(re.findall(r"\\+7\\s*\\(495\\)\\s*291-33-51", chunk))\n\n\n'
        'def build_block_about_from_infov2(infov2_block: str) -> str:\n'
    )

s = s.replace(
    '            if not has_top_region_markers(clean_html):\n                print(f"WARN {page[\'slug\']}: top region markers incomplete")\n',
    '            if not has_top_region_markers(clean_html):\n                print(f"WARN {page[\'slug\']}: top region markers incomplete")\n'
    '            top_phone_count = top_phone_count_in_region(clean_html)\n'
    '            if top_phone_count != 1:\n'
    '                raise RuntimeError(f"{page[\'slug\']}: top region +7 (495) 291-33-51 count = {top_phone_count} (expected 1)")\n'
)

p.write_text(s, encoding="utf-8")
print("patched")
