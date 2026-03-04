#!/usr/bin/env python3
import subprocess
from datetime import datetime
from pathlib import Path


ROOT = "/home/s/slavab1j/mosritual.net/public_html"
TMP = Path("/home/s/slavab1j")
TODAY = datetime.now().strftime("%d.%m.%Y")


def sh(cmd: str) -> str:
    return subprocess.check_output(cmd, shell=True, text=True)


def wp_paragraph(text: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n"


def wp_heading(text: str, level: int = 2) -> str:
    return f'<!-- wp:heading {{"level":{level}}} -->\n<h{level}>{text}</h{level}>\n<!-- /wp:heading -->\n'


def wp_list(items: list[str]) -> str:
    inner = "\n".join([f"<li>{item}</li>" for item in items])
    return f"<!-- wp:list -->\n<ul>\n{inner}\n</ul>\n<!-- /wp:list -->\n"


def update_date_block() -> str:
    return wp_paragraph(
        f"<strong>Дата обновления:</strong> {TODAY}. Информация носит справочный характер и может меняться."
    )


def help_block() -> str:
    return (
        wp_heading("Помощь специалиста", 2)
        + wp_paragraph(
            'Если нужна консультация по организации похорон с учетом конфессиональных требований, '
            'позвоните: <a href="tel:+74952913351">+7 (495) 291-33-51</a> (круглосуточно).'
        )
    )


def services_block() -> str:
    return (
        wp_heading("Полезные разделы", 2)
        + wp_list(
            [
                '<a href="https://mosritual.net/services/religioznoe-soprovozhdenie/">Религиозное сопровождение</a>',
                '<a href="https://mosritual.net/services/yuridicheskoe-obsluzhivanie/">Юридическое сопровождение</a>',
                '<a href="https://mosritual.net/services/pakety-uslug/">Пакеты услуг</a>',
                '<a href="https://mosritual.net/services/ritualnyjj-agent/">Ритуальный агент</a>',
            ]
        )
    )


def confessional_crosslinks(current_slug: str) -> str:
    links = {
        "pravoslavnye-pokhorony": "Православные похороны",
        "musulmanskie-pokhorony": "Мусульманские похороны",
        "iudejjskie-pokhorony": "Иудейские похороны",
        "konfessionalnye-obryady": "Конфессиональные обряды",
    }
    items = []
    for slug, title in links.items():
        if slug == current_slug:
            continue
        items.append(
            f'<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/{slug}/">{title}</a>'
            if slug != "konfessionalnye-obryady"
            else '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/">Конфессиональные обряды</a>'
        )
    items.extend(
        [
            '<a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/">Необходимые документы на погребение</a>',
            '<a href="https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/">Городские учреждения</a>',
        ]
    )
    return wp_heading("Смотрите также по теме", 2) + wp_list(items)


def faq_block(title: str, qa: list[tuple[str, str]]) -> str:
    html = [f"<h2>{title}</h2>"]
    schema = []
    for q, a in qa:
        html.append(f"<h3>{q}</h3>")
        html.append(f"<p>{a}</p>")
        schema.append(
            '{"@type":"Question","name":"%s","acceptedAnswer":{"@type":"Answer","text":"%s"}}'
            % (q.replace('"', "&quot;"), a.replace('"', "&quot;"))
        )
    html.append(
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[%s]}</script>'
        % ",".join(schema)
    )
    return "<!-- wp:html -->\n" + "\n".join(html) + "\n<!-- /wp:html -->\n"


PAGES = {
    919: {
        "slug": "musulmanskie-pokhorony",
        "base_file": TMP / "post_919_original_clean.html",
        "title": "Мусульманские похороны: обряд и порядок проведения",
        "seo_title": "Мусульманские похороны: обряд и порядок проведения",
        "meta": "Мусульманские похороны в Москве: порядок обряда, ключевые правила и практические рекомендации по подготовке и организации.",
        "intro": (
            "Мусульманские похороны в Москве проходят по установленным религиозным канонам. "
            "Ниже собран базовый порядок обряда и важные моменты, которые стоит учитывать семье."
        ),
        "faq_title": "FAQ по мусульманским похоронам",
        "faq": [
            ("Какие основные этапы мусульманского похоронного обряда?", "Обычно выделяют омовение, подготовку тела, чтение молитв и быстрое погребение с соблюдением религиозных норм."),
            ("Кто может выполнять омовение умершего?", "По традиции мужчину омывают мужчины, женщину — женщины."),
            ("Почему важно действовать оперативно?", "В исламской традиции погребение стараются проводить без необоснованной задержки, с соблюдением всех религиозных требований."),
            ("Где получить помощь в организации похорон?", "Можно обратиться к специалисту по круглосуточной горячей линии и уточнить порядок действий в вашем случае."),
        ],
    },
    917: {
        "slug": "pravoslavnye-pokhorony",
        "base_file": TMP / "post_917_original_clean.html",
        "title": "Православные похороны: порядок и традиции",
        "seo_title": "Православные похороны: порядок и традиции",
        "meta": "Православные похороны в Москве: этапы подготовки, отпевание, проводы и основные церковные традиции прощания.",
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
        "title": "Иудейские похороны: традиции и порядок обряда",
        "seo_title": "Иудейские похороны: традиции и порядок обряда",
        "meta": "Иудейские похороны в Москве: традиции, ключевые этапы обряда, требования к подготовке и погребению.",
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
        "title": "Конфессиональные обряды: православие, ислам, иудаизм",
        "seo_title": "Конфессиональные обряды: православие, ислам, иудаизм",
        "meta": "Конфессиональные обряды похорон в Москве: православные, мусульманские и иудейские традиции, ссылки на подробные материалы.",
        "intro": (
            "Раздел объединяет материалы по конфессиональным похоронным обрядам: православие, ислам и иудаизм. "
            "Выберите нужное направление и изучите порядок проведения."
        ),
        "faq_title": "FAQ по конфессиональным обрядам",
        "faq": [
            ("Какие обряды представлены в разделе?", "В разделе собраны материалы по православным, мусульманским и иудейским похоронам."),
            ("Можно ли получить консультацию по выбору порядка действий?", "Да, вы можете обратиться на круглосуточную горячую линию и получить первичные рекомендации."),
            ("Где посмотреть сопутствующие документы и учреждения?", "Используйте ссылки на разделы с документами и городскими учреждениями."),
            ("Как понять, какая страница нужна в первую очередь?", "Начните с соответствующего конфессионального материала, затем переходите к документам и организационным вопросам."),
        ],
    },
}


def update_post(post_id: int, content: str) -> None:
    path = TMP / f"post_{post_id}_conf_final_clean_content.html"
    path.write_text(content, encoding="utf-8")
    cmd = (
        f'cd "{ROOT}" && wp eval-file /home/s/slavab1j/remote_wp_eval_update_post_from_file.php '
        f"{post_id} {path}"
    )
    subprocess.check_call(cmd, shell=True)


def main() -> None:
    for post_id, cfg in PAGES.items():
        base = cfg["base_file"].read_text(encoding="utf-8")
        content = (
            wp_paragraph(cfg["intro"])
            + update_date_block()
            + help_block()
            + services_block()
            + confessional_crosslinks(cfg["slug"])
            + base.strip()
            + "\n"
            + faq_block(cfg["faq_title"], cfg["faq"])
        )

        update_post(post_id, content)
        sh(f'cd "{ROOT}" && wp post update {post_id} --post_title="{cfg["title"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} _yoast_wpseo_title "{cfg["seo_title"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} _yoast_wpseo_metadesc "{cfg["meta"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} rank_math_title "{cfg["seo_title"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} rank_math_description "{cfg["meta"]}"')
        print(f"Finalized confessional post {post_id}")

    sh(f'cd "{ROOT}" && wp cache flush')
    sh(
        'rm -rf '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/index* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady*'
    )
    print("Cache cleared")


if __name__ == "__main__":
    main()
