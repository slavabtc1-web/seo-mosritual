#!/usr/bin/env python3
import subprocess
from pathlib import Path


ROOT = "/home/s/slavab1j/mosritual.net/public_html"
TMP = Path("/home/s/slavab1j")
TODAY = "27.02.2026"

POSTS = {
    919: {
        "slug": "musulmanskie-pokhorony",
        "base_file": TMP / "post_919_original_clean.html",
        "intro": (
            "Мусульманские похороны в Москве проходят по установленным религиозным канонам. "
            "Ниже собран базовый порядок обряда и важные моменты, которые стоит учитывать семье."
        ),
        "faq_title": "FAQ по мусульманским похоронам",
        "faq": [
            ("Какие основные этапы мусульманского похоронного обряда?", "Обычно выделяют омовение, подготовку тела, чтение молитв и быстрое погребение с соблюдением религиозных норм."),
            ("Кто может выполнять омовение умершего?", "По традиции мужчину омывают мужчины, женщину — женщины."),
            ("Почему важно действовать оперативно?", "В исламской традиции погребение стараются проводить без необоснованной задержки, с соблюдением религиозных требований."),
            ("Где получить помощь в организации похорон?", "Можно обратиться к специалисту по круглосуточной горячей линии и уточнить порядок действий в вашем случае."),
        ],
    },
    917: {
        "slug": "pravoslavnye-pokhorony",
        "base_file": TMP / "post_917_original_clean.html",
        "intro": (
            "Православные похороны включают подготовку тела, отпевание и проводы в соответствии с церковной традицией. "
            "Страница помогает понять общий порядок действий."
        ),
        "faq_title": "FAQ по православным похоронам",
        "faq": [
            ("Что входит в православный порядок похорон?", "Подготовка усопшего, прощание, отпевание и погребение с соблюдением церковных норм."),
            ("Можно ли провести заочное отпевание?", "Да, в отдельных случаях допускается заочное отпевание; формат уточняется в храме."),
            ("Какие вещи обычно помещают в гроб по традиции?", "Как правило, нательное распятие и иные предметы, соответствующие православной традиции."),
            ("Где получить помощь по организации православных похорон?", "Обратитесь к специалисту по горячей линии, чтобы быстро согласовать порядок действий и необходимые услуги."),
        ],
    },
    921: {
        "slug": "iudejjskie-pokhorony",
        "base_file": TMP / "post_921_original_clean.html",
        "intro": (
            "Иудейские похороны строятся на строгом соблюдении традиций и ритуальных правил. "
            "Ниже собраны основные этапы и особенности обряда."
        ),
        "faq_title": "FAQ по иудейским похоронам",
        "faq": [
            ("Какие особенности отличают иудейские похороны?", "Соблюдение ритуальных предписаний, специальная подготовка тела и традиционный порядок прощания."),
            ("Кто выполняет омовение в иудейской традиции?", "Омовение обычно проводят члены погребального братства с учетом религиозных правил."),
            ("Допускаются ли траурные венки и цветы?", "В классической традиции иудейских похорон такие элементы обычно не используются."),
            ("Можно ли получить консультацию перед организацией обряда?", "Да, специалист горячей линии поможет сориентироваться по этапам и дальнейшим действиям."),
        ],
    },
    911: {
        "slug": "konfessionalnye-obryady",
        "base_file": TMP / "post_911_original_clean.html",
        "intro": (
            "Раздел объединяет материалы по конфессиональным похоронным обрядам: православие, ислам и иудаизм. "
            "Выберите нужное направление и изучите порядок проведения."
        ),
        "faq_title": "FAQ по конфессиональным обрядам",
        "faq": [
            ("Какие конфессиональные направления представлены в разделе?", "Собраны материалы по православным, мусульманским и иудейским похоронам с базовым порядком проведения."),
            ("С чего лучше начать подготовку?", "С выбора соответствующего конфессионального порядка, затем проверьте организационные вопросы и необходимые документы."),
            ("Можно ли получить консультацию перед организацией?", "Да, можно обратиться по круглосуточной горячей линии и получить первичные рекомендации по дальнейшим шагам."),
            ("Где посмотреть связанные полезные страницы?", "На странице есть блоки со ссылками на профильные материалы, документы и городские учреждения."),
        ],
    },
}


def sh(cmd: str) -> str:
    return subprocess.check_output(cmd, shell=True, text=True)


def wp_paragraph(text: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n"


def wp_heading(text: str, level: int = 2) -> str:
    return f'<!-- wp:heading {{"level":{level}}} -->\n<h{level}>{text}</h{level}>\n<!-- /wp:heading -->\n'


def wp_list(items: list[str]) -> str:
    items_html = "\n".join([f"<li>{item}</li>" for item in items])
    return f"<!-- wp:list -->\n<ul>\n{items_html}\n</ul>\n<!-- /wp:list -->\n"


def buttons_block(title: str, items: list[tuple[str, str]]) -> str:
    btns = []
    for label, href in items:
        btns.append(
            f'<a href="{href}" style="display:block;text-decoration:none;background:#B3504B;color:#fff;padding:12px 10px;border-radius:4px;text-align:center;font-weight:600;line-height:1.35;">{label}</a>'
        )
    html = (
        f"{wp_heading(title, 2)}"
        "<!-- wp:html -->\n"
        '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:10px 0 22px;">'
        + "".join(btns)
        + "</div>\n"
        '<style>@media (max-width: 980px){.entry-content div[style*="grid-template-columns:repeat(3"]{grid-template-columns:repeat(2,minmax(0,1fr)) !important;}}@media (max-width: 640px){.entry-content div[style*="grid-template-columns:repeat(3"]{grid-template-columns:1fr !important;}}</style>\n'
        "<!-- /wp:html -->\n"
    )
    return html


def help_block() -> str:
    return (
        wp_heading("Помощь специалиста", 2)
        + wp_paragraph(
            'Если нужна консультация по организации похорон с учетом конфессиональных требований, '
            'позвоните: <a href="tel:+74952913351">+7 (495) 291-33-51</a> (круглосуточно).'
        )
    )


def seo_expanded_block(slug: str) -> str:
    if slug == "pravoslavnye-pokhorony":
        return (
            wp_heading("Как организовать православные похороны в Москве", 2)
            + wp_paragraph("Православные похороны требуют соблюдения церковных традиций и одновременно решения организационных вопросов: документы, транспорт, место захоронения, согласование отпевания. Ниже — базовый алгоритм, который помогает семье действовать последовательно и без лишнего стресса.")
            + wp_heading("Что уточнить заранее", 3)
            + wp_list([
                "какой храм и в каком формате проведет отпевание (очное или заочное);",
                "какие документы нужны для морга, перевозки и оформления захоронения;",
                "какие ритуальные принадлежности необходимы по православной традиции;",
                "в какое время удобнее провести прощание и поминальную трапезу.",
            ])
            + wp_heading("Практический совет", 3)
            + wp_paragraph("Даже если семья знакома с традицией, лучше заранее сверить план действий с профильным специалистом: это снижает риск ошибок по срокам и документам, а также помогает соблюсти религиозные требования корректно и уважительно.")
        )
    if slug == "musulmanskie-pokhorony":
        return (
            wp_heading("Как организовать мусульманские похороны в Москве", 2)
            + wp_paragraph("Мусульманские похороны проводятся с учетом религиозных предписаний и, как правило, в сжатые сроки. Важно заранее понимать порядок действий, чтобы соблюсти каноны и одновременно решить все городские организационные вопросы.")
            + wp_heading("Ключевые организационные моменты", 3)
            + wp_list([
                "оперативное оформление документов и координация действий с профильными службами;",
                "соблюдение требований к омовению и подготовке усопшего;",
                "согласование времени прощания и погребения;",
                "логистика перевозки и сопровождения родственников.",
            ])
            + wp_heading("Практический совет", 3)
            + wp_paragraph("Чтобы избежать задержек и конфликтов по срокам, полезно заранее определить ответственного за коммуникацию с моргом, кладбищем и религиозными представителями. Это позволяет провести обряд организованно и без лишних эмоциональных перегрузок для семьи.")
        )
    if slug == "iudejjskie-pokhorony":
        return (
            wp_heading("Как организовать иудейские похороны в Москве", 2)
            + wp_paragraph("Иудейские похороны предполагают строгое соблюдение религиозных норм и последовательности ритуальных действий. Для семьи важно заранее понимать, какие этапы обязательны и какие организационные задачи нужно закрыть в первую очередь.")
            + wp_heading("На что обратить внимание", 3)
            + wp_list([
                "своевременное оформление документов и согласование порядка погребения;",
                "соблюдение религиозных требований к подготовке тела и прощанию;",
                "корректная организация транспорта и сопровождения;",
                "согласование поминальных действий с учетом традиции.",
            ])
            + wp_heading("Практический совет", 3)
            + wp_paragraph("Лучше заранее согласовать общий сценарий похорон с профильным специалистом: это снижает вероятность организационных ошибок и помогает семье сосредоточиться на прощании, а не на срочных технических вопросах.")
        )
    # hub page
    return (
        wp_heading("Как пользоваться разделом «Конфессиональные обряды»", 2)
        + wp_paragraph("Раздел собран как навигационный центр по религиозным традициям похорон: православие, ислам и иудаизм. Для каждой конфессии выделена отдельная страница с базовым порядком действий и практическими рекомендациями.")
        + wp_heading("С чего начать", 3)
        + wp_list([
            "перейдите на страницу нужной конфессии и изучите порядок проведения обряда;",
            "сверьте перечень документов и организационные шаги перед выездом;",
            "используйте связанные разделы для решения сопутствующих задач (документы, учреждения, услуги);",
            "при необходимости сразу получите консультацию специалиста по телефону.",
        ])
        + wp_heading("Практический совет", 3)
        + wp_paragraph("Если ситуация срочная, сначала зафиксируйте обязательные шаги по конфессионной части, а затем переходите к административным вопросам. Такая последовательность помогает избежать ошибок и ускоряет подготовку.")
    )


def links_block() -> str:
    return buttons_block(
        "Полезные разделы сервиса",
        [
            ("Религиозное сопровождение", "https://mosritual.net/services/religioznoe-soprovozhdenie/"),
            ("Юридическое сопровождение", "https://mosritual.net/services/yuridicheskoe-obsluzhivanie/"),
            ("Пакеты услуг", "https://mosritual.net/services/pakety-uslug/"),
            ("Ритуальный агент", "https://mosritual.net/services/ritualnyjj-agent/"),
        ],
    )


def crosslinks(slug: str) -> str:
    if slug == "konfessionalnye-obryady":
        items = [
            '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/">Православные похороны</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/">Мусульманские похороны</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/">Иудейские похороны</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/">Необходимые документы на погребение</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/">Городские учреждения</a>',
        ]
    else:
        items = [
            '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/">Православные похороны</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/">Мусульманские похороны</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/">Иудейские похороны</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/">Конфессиональные обряды</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/">Необходимые документы на погребение</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/">Городские учреждения</a>',
        ]
    parsed = []
    for raw in items:
        href = raw.split('href="', 1)[1].split('"', 1)[0]
        label = raw.split(">", 1)[1].rsplit("<", 1)[0]
        parsed.append((label, href))
    return buttons_block("Рекомендуем по теме", parsed)


def agent_form_block() -> str:
    return '<!-- wp:acf/block-form {"name":"acf/block-form","data":{"block-title":"Вызвать ритуального агента","_block-title":"field_646636bd05e90","decsription":"Для освобождения от тяжёлых забот, достаточно оставить номер телефона. Мы перезвоним в ближайшее время","_decsription":"field_646636c505e91","image":9285,"_image":"field_646636d705e92","switch":"0","_switch":"field_64672c05d6dcf"},"align":"wide","mode":"edit"} /-->\n'


def faq_block(title: str, qa: list[tuple[str, str]]) -> str:
    html = [f"<h2>{title}</h2>"]
    schema_items = []
    for q, a in qa:
        html.append(f"<h3>{q}</h3>")
        html.append(f"<p>{a}</p>")
        schema_items.append(
            '{"@type":"Question","name":"%s","acceptedAnswer":{"@type":"Answer","text":"%s"}}'
            % (q.replace('"', "&quot;"), a.replace('"', "&quot;"))
        )
    html.append(
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[%s]}</script>'
        % ",".join(schema_items)
    )
    return "<!-- wp:html -->\n" + "\n".join(html) + "\n<!-- /wp:html -->\n"


def main() -> None:
    for post_id, cfg in POSTS.items():
        base = cfg["base_file"].read_text(encoding="utf-8").strip()
        content = (
            wp_paragraph(cfg["intro"])
            + seo_expanded_block(cfg["slug"])
            + base
            + "\n"
            + help_block()
            + links_block()
            + crosslinks(cfg["slug"])
            + agent_form_block()
            + faq_block(cfg["faq_title"], cfg["faq"])
            + wp_paragraph(
                f"<strong>Дата обновления:</strong> {TODAY}. Информация носит справочный характер и может меняться."
            )
        )

        out = TMP / f"post_{post_id}_relayout_bottom.html"
        out.write_text(content, encoding="utf-8")
        sh(
            f'cd "{ROOT}" && wp eval-file /home/s/slavab1j/remote_wp_eval_update_post_from_file.php {post_id} {out}'
        )
        sh(f'cd "{ROOT}" && wp post meta update {post_id} rank_math_robots "a:1:{{i:0;s:5:\\"index\\";}}"')
        sh(f'cd "{ROOT}" && wp post meta delete {post_id} _yoast_wpseo_meta-robots-noindex || true')
        sh(f'cd "{ROOT}" && wp post meta delete {post_id} _yoast_wpseo_meta-robots-nofollow || true')
        print(f"Relayout done: {post_id}")

    sh(f'cd "{ROOT}" && wp cache flush')
    sh(
        'rm -rf '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady*'
    )
    print("Cache cleared")


if __name__ == "__main__":
    main()
