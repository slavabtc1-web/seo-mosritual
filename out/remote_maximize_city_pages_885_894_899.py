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


def intro_block(topic: str, hint: str) -> str:
    return (
        wp_paragraph(
            f"На странице собраны {topic} в Москве. "
            f"Материал обновлен {TODAY}; перед визитом рекомендуем дополнительно уточнить данные по телефону учреждения."
        )
        + wp_paragraph(hint)
    )


def update_date_block() -> str:
    return wp_paragraph(
        f"<strong>Дата обновления:</strong> {TODAY}. "
        "Информация носит справочный характер и может меняться."
    )


def help_block() -> str:
    return (
        wp_heading("Помощь специалиста", 2)
        + wp_paragraph(
            'Если нужна срочная консультация по порядку действий и документам, '
            'позвоните на горячую линию: <a href="tel:+74952913351">+7 (495) 291-33-51</a> (круглосуточно).'
        )
    )


def services_block() -> str:
    return (
        wp_heading("Полезные разделы", 2)
        + wp_list(
            [
                '<a href="https://mosritual.net/services/yuridicheskoe-obsluzhivanie/">Юридическое сопровождение</a>',
                '<a href="https://mosritual.net/services/">Услуги</a>',
                '<a href="https://mosritual.net/services/pakety-uslug/">Пакеты услуг</a>',
                '<a href="https://mosritual.net/services/ritualnyjj-agent/">Ритуальный агент</a>',
            ]
        )
    )


def crosslink_block(current_slug: str) -> str:
    pages = [
        ("adresa-pfr-moskvy", "Адреса ПФР Москвы"),
        ("ovd-moskvy", "ОВД Москвы"),
        ("polikliniki-moskvy", "Поликлиники Москвы"),
        ("zagsy-moskvy", "ЗАГСы Москвы"),
        ("mfcmnogofunkcionalnye-centry", "МФЦ Москвы"),
    ]
    links = []
    for slug, title in pages:
        if slug == current_slug:
            continue
        links.append(
            f'<a href="https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/{slug}/">{title}</a>'
        )
    return wp_heading("Смотрите также по теме", 2) + wp_list(links)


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
    885: {
        "slug": "adresa-pfr-moskvy",
        "src_file": "/home/s/slavab1j/post_885_src_tmp_max.html",
        "title": "Адреса ПФР Москвы: отделения и телефоны",
        "yoast_title": "Адреса ПФР Москвы: отделения и телефоны",
        "meta": "Адреса отделений ПФР Москвы по округам: телефоны, ориентиры и советы, как быстро найти нужное отделение перед визитом.",
        "intro_topic": "адреса отделений ПФР",
        "intro_hint": "Список сгруппирован по административным округам, чтобы быстрее найти нужный адрес.",
        "faq_title": "FAQ по адресам ПФР Москвы",
        "faq": [
            ("Можно ли использовать список как официальный источник?", "Список подготовлен как справочный материал. Перед поездкой рекомендуем уточнять график и контакты в отделении."),
            ("Что уточнить перед визитом в ПФР?", "Проверьте режим работы, перечень документов, формат приема и возможность предварительной записи."),
            ("Как быстрее найти нужное отделение?", "Ориентируйтесь по округу, ближайшей станции метро и телефону отделения для уточнения деталей."),
            ("Где получить консультацию по смежным вопросам?", "Можно обратиться к специалисту по круглосуточному телефону горячей линии."),
        ],
    },
    894: {
        "slug": "ovd-moskvy",
        "src_file": "/home/s/slavab1j/post_894_src_tmp_max.html",
        "title": "ОВД Москвы: адреса и телефоны по округам",
        "yoast_title": "ОВД Москвы: адреса и телефоны по округам",
        "meta": "ОВД Москвы по округам: адреса и телефоны подразделений, как быстро найти нужный отдел и что уточнить перед обращением.",
        "intro_topic": "контакты ОВД Москвы",
        "intro_hint": "Данные структурированы по округам для быстрого поиска нужного подразделения.",
        "faq_title": "FAQ по ОВД Москвы",
        "faq": [
            ("Как выбрать нужное ОВД в Москве?", "Ориентируйтесь по району и округу, затем уточните адрес и телефон нужного подразделения."),
            ("Нужно ли заранее звонить в ОВД?", "Да, звонок помогает уточнить график приема и перечень документов для вашего вопроса."),
            ("Информация на странице может обновляться?", "Да, контакты и режимы работы меняются, поэтому перед визитом лучше перепроверять данные."),
            ("Где получить первичную помощь по ситуации?", "Можно получить консультацию специалиста по круглосуточной горячей линии."),
        ],
    },
    899: {
        "slug": "polikliniki-moskvy",
        "src_file": "/home/s/slavab1j/post_899_src_tmp_max.html",
        "title": "Поликлиники Москвы: адреса и телефоны",
        "yoast_title": "Поликлиники Москвы: адреса и телефоны",
        "meta": "Поликлиники Москвы: большая таблица адресов и телефонов, как проверить режим работы и запись перед визитом.",
        "intro_topic": "адреса и телефоны поликлиник",
        "intro_hint": "В таблице собраны учреждения, адреса и телефоны для предварительной проверки информации.",
        "faq_title": "FAQ по поликлиникам Москвы",
        "faq": [
            ("Как пользоваться таблицей поликлиник?", "Найдите нужное учреждение по названию, затем уточните режим работы и запись по телефону."),
            ("Можно ли записаться только по телефону?", "Это зависит от конкретной поликлиники: обычно доступны телефон, онлайн‑сервисы и личное обращение."),
            ("Почему важно перепроверять контакты?", "Контакты и графики могут меняться, поэтому перед поездкой лучше уточнить данные напрямую."),
            ("Где получить дополнительную консультацию?", "При необходимости можно обратиться к специалисту по круглосуточному телефону горячей линии."),
        ],
    },
}


def update_post_content(post_id: int, content: str) -> None:
    path = TMP / f"post_{post_id}_max_new_content.html"
    path.write_text(content, encoding="utf-8")
    cmd = (
        f'cd "{ROOT}" && wp eval-file /home/s/slavab1j/remote_wp_eval_update_post_from_file.php '
        f"{post_id} {path}"
    )
    subprocess.check_call(cmd, shell=True)


def main() -> None:
    for post_id, cfg in PAGES.items():
        # pull original source backup-ish copy to avoid duplicate blocks from previous iteration
        raw = sh(f'cd "{ROOT}" && wp post get {post_id} --field=post_content')
        Path(cfg["src_file"]).write_text(raw, encoding="utf-8")

        # use previously saved pristine source if exists
        pristine_path = TMP / f"post_{post_id}_src_pristine.html"
        if not pristine_path.exists():
            pristine_path.write_text(raw, encoding="utf-8")
        src_base = pristine_path.read_text(encoding="utf-8")

        new_content = (
            intro_block(cfg["intro_topic"], cfg["intro_hint"])
            + update_date_block()
            + help_block()
            + services_block()
            + crosslink_block(cfg["slug"])
            + src_base.strip()
            + "\n"
            + faq_block(cfg["faq_title"], cfg["faq"])
        )

        update_post_content(post_id, new_content)

        sh(f'cd "{ROOT}" && wp post update {post_id} --post_title="{cfg["title"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} _yoast_wpseo_title "{cfg["yoast_title"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} _yoast_wpseo_metadesc "{cfg["meta"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} rank_math_title "{cfg["yoast_title"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} rank_math_description "{cfg["meta"]}"')
        print(f"Maximized post {post_id}")

    sh(f'cd "{ROOT}" && wp cache flush')
    sh(
        'rm -rf '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/adresa-pfr-moskvy* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/ovd-moskvy* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/polikliniki-moskvy*'
    )
    print("Cache cleared")


if __name__ == "__main__":
    main()
