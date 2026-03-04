import json
import re
from pathlib import Path


SRC = Path(r"C:\SEO\out\post_3880_strong_src.html")
OUT = Path(r"C:\SEO\out\post_3880_strong_final.html")

FIELD_TITLE = "field_64672495910e1"
FIELD_IMAGE = "field_6466f837084d0"
FIELD_DESC = "field_6466f846084d1"

PHONE_TEL = "+74952913351"
PHONE_TEXT = "+7 (495) 291-33-51"


def esc_html_for_block(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)[1:-1]


def make_infov2(title: str, desc_html: str, image) -> str:
    image_part = '""' if image == "" else str(int(image))
    title_esc = json.dumps(title, ensure_ascii=False)
    desc_esc = esc_html_for_block(desc_html)
    return (
        f'<!-- wp:acf/block-infov2 {{"name":"acf/block-infov2","data":{{"block-title":{title_esc},"_block-title":"{FIELD_TITLE}",'
        f'"image":{image_part},"_image":"{FIELD_IMAGE}","desc":"{desc_esc}","_desc":"{FIELD_DESC}"}},"align":"wide","mode":"edit"}} /-->'
    )


def extract_block(content: str, pattern: str, name: str) -> str:
    m = re.search(pattern, content, flags=re.S | re.I)
    if not m:
        raise RuntimeError(f"Block not found: {name}")
    return m.group(0).strip()


def main() -> None:
    content = SRC.read_text(encoding="utf-8")

    documents_block = extract_block(
        content,
        r"<!-- wp:acf/block-documents [\s\S]*?/-->",
        "acf/block-documents",
    )
    heading_block = extract_block(
        content,
        r"<!-- wp:heading -->\s*<h2 class=\"wp-block-heading\">[\s\S]*?</h2>\s*<!-- /wp:heading -->",
        "heading free plots",
    )
    gallery_block = extract_block(
        content,
        r"<!-- wp:acf/block-gallery [\s\S]*?/-->",
        "acf/block-gallery",
    )
    faq_block = extract_block(
        content,
        r"<!-- wp:html -->\s*<section class=\"seo-faq-bottom\"[\s\S]*?<!-- /wp:html -->",
        "faq wp:html",
    )

    intro_html = (
        "<p><strong>Необходимые документы на погребение</strong> — это перечень справок и удостоверений, "
        "которые нужны для оформления похорон и организации <strong>захоронения</strong> или <strong>кремации</strong>. "
        "Ниже — понятный список для Москвы и Московской области.</p>"
        "<p><strong>Важно:</strong> точный набор может отличаться в зависимости от ситуации (подзахоронение, место смерти, "
        "обстоятельства смерти и т. д.). Если нужно — подскажем, что потребуется именно вам.</p>"
        '<div style="margin:14px 0; padding:14px 16px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">'
        '<p style="margin:0 0 10px; font-size:18px; line-height:1.5; color:#3f3f3f;"><strong>Пошагово:</strong></p>'
        '<ol style="margin:0; padding-left:18px;">'
        "<li>Получить медицинское свидетельство о смерти.</li>"
        "<li>Оформить гербовое свидетельство о смерти (ЗАГС/МФЦ).</li>"
        "<li>Выбрать формат (захоронение/кремация) и подготовить документы заявителя.</li>"
        "<li>Оформить услуги кладбища или крематория.</li>"
        "</ol>"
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
        "<p>Для <strong>захоронения на кладбище</strong> обычно требуется оформить документы о смерти и подготовить документы заявителя. "
        "При подзахоронении могут понадобиться дополнительные подтверждения — их запрашивает администрация кладбища.</p>"
        "<ul style=\"margin:0; padding-left:18px;\">"
        "<li><strong>Гербовое свидетельство о смерти</strong>.</li>"
        "<li><strong>Паспорт заявителя</strong> (кто оформляет похороны).</li>"
        "<li>Если подзахоронение/родственная могила — документы, подтверждающие право/ответственного за захоронение (по правилам кладбища).</li>"
        "<li>Договор/заказ-наряд с ритуальной службой (если вы поручаете организацию специалистам) и подтверждение оплат — при необходимости.</li>"
        "</ul>"
        "<p style=\"margin:12px 0 0;\"><strong>Примечание:</strong> платёжные документы (в том числе по форме БО, если она используется при оформлении) могут запросить в отдельных случаях.</p>"
    )

    cremation_html = (
        "<p>Для <strong>кремации</strong> базовые документы такие же, плюс оформление услуг крематория.</p>"
        "<ul style=\"margin:0; padding-left:18px;\">"
        "<li><strong>Гербовое свидетельство о смерти</strong>.</li>"
        "<li><strong>Паспорт заявителя</strong>.</li>"
        "<li>Договор/заявление и подтверждение оплаты услуг крематория (или оформление через ритуальную службу).</li>"
        "</ul>"
        "<p style=\"margin:12px 0 0;\">Если смерть наступила при обстоятельствах, требующих проверки, для отдельных действий может потребоваться дополнительное разрешение уполномоченного органа/должностного лица.</p>"
        "<p style=\"margin:10px 0 0;\">Для получения урны и последующего захоронения урны обычно предъявляют документ/справку о кремации и документы об оплате.</p>"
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
        "<p style=\"margin:12px 0 0;\">Заявления и дополнительные формы для оформления выдадут на месте — требования зависят от отделения.</p>"
    )

    situations_html = (
        "<p><strong>Частые ситуации, которые влияют на перечень документов:</strong></p>"
        "<ul style=\"margin:0; padding-left:18px;\">"
        "<li><strong>Подзахоронение</strong>: обычно нужны документы на родственное захоронение/ответственного и согласование с кладбищем.</li>"
        "<li><strong>Нет паспорта умершего на руках</strong>: порядок уточняется по месту оформления, иногда достаточно данных и документа заявителя.</li>"
        "<li><strong>Проверка обстоятельств смерти</strong>: сроки и действия могут зависеть от процедур проверки; для отдельных действий может потребоваться разрешение.</li>"
        "</ul>"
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

    parts = [
        make_infov2("", intro_html, image=""),
        make_infov2("Помощь специалиста", help_html, image=""),
        make_infov2("Документы для захоронения", burial_html, image=3881),
        make_infov2("Документы для кремации", cremation_html, image=""),
        make_infov2("Документы для получения медицинского свидетельства", med_cert_html, image=""),
        make_infov2("Документы для получения гербового свидетельства", stamped_cert_html, image=""),
        make_infov2("Что может понадобиться дополнительно", situations_html, image=""),
        make_infov2("Полезные разделы", services_links_html, image=""),
        documents_block,
        heading_block,
        gallery_block,
        faq_block,
        "",
    ]

    OUT.write_text("\n\n".join([p for p in parts if p is not None]), encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()

