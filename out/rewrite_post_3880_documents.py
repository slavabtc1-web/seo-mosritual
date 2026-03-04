import json
import re
from pathlib import Path


FIELD_TITLE = "field_64672495910e1"
FIELD_IMAGE = "field_6466f837084d0"
FIELD_DESC = "field_6466f846084d1"

PHONE_TEL = "+74952913351"
PHONE_TEXT = "+7 (495) 291-33-51"


def esc_html_for_block(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)[1:-1]


def make_infov2(title: str, desc_html: str, image) -> str:
    # image: "" or int
    image_part = '""' if image == "" else str(int(image))
    title_esc = json.dumps(title, ensure_ascii=False)
    desc_esc = esc_html_for_block(desc_html)
    return (
        f'<!-- wp:acf/block-infov2 {{"name":"acf/block-infov2","data":{{"block-title":{title_esc},"_block-title":"{FIELD_TITLE}",'
        f'"image":{image_part},"_image":"{FIELD_IMAGE}","desc":"{desc_esc}","_desc":"{FIELD_DESC}"}},"align":"wide","mode":"edit"}} /-->'
    )


def find_infov2_block_by_title(text: str, title: str) -> re.Match[str] | None:
    title_pat = re.escape(f'"block-title":{json.dumps(title, ensure_ascii=False)}')
    patt = re.compile(r"<!-- wp:acf/block-infov2\s+\{[\s\S]*?" + title_pat + r"[\s\S]*?\}\s*/-->", re.S)
    return patt.search(text)


def replace_desc_in_infov2_block(block: str, new_html: str) -> str:
    desc_esc = esc_html_for_block(new_html)
    return re.sub(
        r'"desc":"(?:\\.|[^"])*","_desc"',
        lambda _: f'"desc":"{desc_esc}","_desc"',
        block,
        count=1,
    )


def upsert_infov2_desc(content: str, title: str, new_html: str) -> str:
    m = find_infov2_block_by_title(content, title)
    if not m:
        raise RuntimeError(f"Infov2 block not found: title={title!r}")
    block = m.group(0)
    updated = replace_desc_in_infov2_block(block, new_html)
    return content[: m.start()] + updated + content[m.end() :]


def insert_after_first_infov2(content: str, new_block: str) -> str:
    m = find_infov2_block_by_title(content, "")
    if not m:
        raise RuntimeError("First (blank title) infov2 block not found")
    insert_pos = m.end()
    return content[:insert_pos] + "\n\n" + new_block + "\n\n" + content[insert_pos:]


def insert_before_documents_block(content: str, blocks: list[str]) -> str:
    anchor = content.find("<!-- wp:acf/block-documents ")
    if anchor == -1:
        raise RuntimeError("block-documents anchor not found")
    payload = "\n\n".join(blocks) + "\n\n"
    return content[:anchor] + payload + content[anchor:]


def main() -> None:
    src = Path(r"C:\SEO\out\post_3880_edit_src.html")
    content = src.read_text(encoding="utf-8")

    intro_html = (
        "<p><strong>Документы на погребение</strong> — это набор справок и удостоверений, которые нужны для оформления похорон, "
        "получения свидетельства о смерти и организации <strong>захоронения</strong> или <strong>кремации</strong>. "
        "Мы собрали понятный список для Москвы и Московской области, чтобы вы могли действовать спокойно и по шагам.</p>"
        "<p><strong>Важно:</strong> точный перечень зависит от ситуации (место смерти, подзахоронение, обстоятельства смерти и т. д.). "
        "Если нужно — подскажем, что потребуется именно вам.</p>"
        '<div style="margin:14px 0; padding:14px 16px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">'
        '<p style="margin:0 0 10px; font-size:18px; line-height:1.5; color:#3f3f3f;"><strong>Коротко:</strong></p>'
        '<ul style="margin:0; padding-left:18px;">'
        "<li><strong>Для захоронения</strong>: гербовое свидетельство о смерти + паспорт заявителя; часто — документы на место/родственное захоронение и подтверждение оплаты услуг.</li>"
        "<li><strong>Для кремации</strong>: гербовое свидетельство о смерти + паспорт заявителя + документы/квитанции крематория; при проверке обстоятельств смерти — доп. разрешение.</li>"
        "</ul>"
        "</div>"
    )

    help_html = (
        "<p style=\"margin:0 0 10px;\">Нужно быстро разобраться, какие документы собирать и куда ехать в первую очередь? "
        "Мы подскажем порядок действий и поможем с оформлением.</p>"
        "<div style=\"display:flex; flex-wrap:wrap; gap:10px; margin:12px 0 0;\">"
        f"<a href=\"tel:{PHONE_TEL}\" style=\"display:inline-block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700;\">Позвонить: {PHONE_TEXT}</a>"
        "<a href=\"https://mosritual.net/kontakty/\" style=\"display:inline-block; padding:12px 14px; background:#ffffff; border:1px solid #8f3f3a; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:18px; font-weight:700;\">Контакты</a>"
        "</div>"
        "<p style=\"margin:10px 0 0; font-size:14px; line-height:1.4; color:#6b6b6b;\">Консультация бесплатная, работаем круглосуточно.</p>"
    )

    burial_html = (
        "<p>Для оформления <strong>захоронения на кладбище</strong> важно сначала получить официальные документы о смерти, "
        "а затем согласовать дату и порядок захоронения с администрацией кладбища (или через ритуальную службу).</p>"
        "<h3 style=\"margin:12px 0 8px;\">Порядок действий (коротко)</h3>"
        "<ol style=\"margin:0 0 12px; padding-left:18px;\">"
        "<li>Получить медицинское свидетельство о смерти (морг/медорганизация).</li>"
        "<li>Оформить гербовое свидетельство о смерти (ЗАГС/МФЦ).</li>"
        "<li>Подготовить документы заявителя и, при необходимости, документы на родственное захоронение.</li>"
        "<li>Оформить услуги кладбища/ритуальной службы и согласовать захоронение.</li>"
        "</ol>"
        "<h3 style=\"margin:12px 0 8px;\">Обычно требуются</h3>"
        "<ul style=\"margin:0; padding-left:18px;\">"
        "<li><strong>Гербовое свидетельство о смерти</strong>.</li>"
        "<li><strong>Паспорт заявителя</strong> (кто оформляет похороны).</li>"
        "<li>При подзахоронении/родственной могиле — документы, которые запрашивает администрация кладбища (подтверждение права/ответственного за захоронение).</li>"
        "<li>Договор/заказ-наряд с ритуальной службой (если вы поручаете организацию специалистам) и подтверждение оплат.</li>"
        "</ul>"
        "<p style=\"margin:12px 0 0;\"><strong>Примечание:</strong> в отдельных случаях могут попросить платёжный документ по форме БО (например, БО‑13), если он используется при оформлении услуг.</p>"
    )

    cremation_html = (
        "<p>Для <strong>кремации</strong> пакет документов обычно формируется быстро — главное, чтобы было оформлено гербовое свидетельство о смерти "
        "и подтверждение оформления/оплаты услуг крематория.</p>"
        "<ul style=\"margin:0; padding-left:18px;\">"
        "<li><strong>Гербовое свидетельство о смерти</strong>.</li>"
        "<li><strong>Паспорт заявителя</strong>.</li>"
        "<li>Договор/заявление и подтверждение оплаты услуг крематория (или оформление через ритуальную службу).</li>"
        "</ul>"
        "<p style=\"margin:12px 0 0;\">Если смерть наступила при обстоятельствах, требующих проверки, может понадобиться дополнительное разрешение уполномоченного органа/должностного лица.</p>"
        "<p style=\"margin:10px 0 0;\">Чтобы <strong>получить урну</strong> и при последующем <strong>захоронении урны</strong> обычно предъявляют документ/справку о кремации и платёжные документы.</p>"
        f"<p style=\"margin:12px 0 0;\"><strong>Консультация:</strong> <a href=\"tel:{PHONE_TEL}\">{PHONE_TEXT}</a></p>"
    )

    med_cert_html = (
        "<p><strong>Медицинское свидетельство о смерти</strong> обычно выдают в морге или медицинской организации. "
        "Чтобы получить документ, как правило, понадобится:</p>"
        "<ul style=\"margin:0; padding-left:18px;\">"
        "<li>паспорт умершего (если он на руках);</li>"
        "<li>паспорт заявителя (кто получает документы);</li>"
        "<li>полис ОМС умершего (если есть);</li>"
        "<li>медицинские документы (амбулаторная карта/выписки) — могут запросить дополнительно.</li>"
        "</ul>"
    )

    stamped_cert_html = (
        "<p><strong>Гербовое свидетельство о смерти</strong> оформляется в органах ЗАГС (в Москве часто через МФЦ). Обычно нужны:</p>"
        "<ul style=\"margin:0; padding-left:18px;\">"
        "<li>медицинское свидетельство о смерти;</li>"
        "<li>паспорт умершего (если есть);</li>"
        "<li>паспорт заявителя.</li>"
        "</ul>"
        "<p style=\"margin:12px 0 0;\">Заявления/формы для оформления выдадут на месте — требования зависят от конкретного отделения.</p>"
    )

    services_links_html = (
        "<p style=\"margin:0 0 10px;\">Если помимо документов вам нужна организация похорон или сопровождение — вот полезные страницы:</p>"
        "<div style=\"display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;\">"
        "<a href=\"https://mosritual.net/services/yuridicheskoe-obsluzhivanie/\" style=\"display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;\">Юридическое сопровождение</a>"
        "<a href=\"https://mosritual.net/services/\" style=\"display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;\">Услуги</a>"
        "<a href=\"https://mosritual.net/services/pakety-uslug/\" style=\"display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;\">Пакеты услуг</a>"
        "<a href=\"https://mosritual.net/services/ritualnyjj-agent/\" style=\"display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;\">Ритуальный агент</a>"
        "</div>"
    )

    content = upsert_infov2_desc(content, "", intro_html)
    content = upsert_infov2_desc(content, "Документы для захоронения", burial_html)

    if "Помощь специалиста" not in content:
        content = insert_after_first_infov2(content, make_infov2("Помощь специалиста", help_html, image=""))

    new_blocks: list[str] = []
    for title, html in [
        ("Документы для кремации", cremation_html),
        ("Медицинское свидетельство о смерти", med_cert_html),
        ("Гербовое свидетельство о смерти", stamped_cert_html),
        ("Полезные разделы", services_links_html),
    ]:
        if title in content:
            continue
        new_blocks.append(make_infov2(title, html, image=""))

    if new_blocks:
        content = insert_before_documents_block(content, new_blocks)

    out = Path(r"C:\SEO\out\post_3880_edit_final.html")
    out.write_text(content, encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()

