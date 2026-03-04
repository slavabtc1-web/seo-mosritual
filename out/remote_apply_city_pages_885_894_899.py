#!/usr/bin/env python3
import subprocess
from pathlib import Path


ROOT = "/home/s/slavab1j/mosritual.net/public_html"
TMP = Path("/home/s/slavab1j")


def sh(cmd: str) -> str:
    out = subprocess.check_output(cmd, shell=True, text=True)
    return out


def wp_get_content(post_id: int) -> str:
    return sh(f'cd "{ROOT}" && wp post get {post_id} --field=post_content')


def wp_paragraph(text: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n"


def wp_heading(text: str, level: int = 2) -> str:
    return f'<!-- wp:heading {{"level":{level}}} -->\n<h{level}>{text}</h{level}>\n<!-- /wp:heading -->\n'


def wp_list(items: list[str]) -> str:
    inner = "\n".join([f"<li>{item}</li>" for item in items])
    return f"<!-- wp:list -->\n<ul>\n{inner}\n</ul>\n<!-- /wp:list -->\n"


def help_block() -> str:
    return (
        wp_heading("Помощь специалиста", 2)
        + wp_paragraph(
            'Если нужно срочно уточнить порядок действий и документы, получите бесплатную консультацию: <a href="tel:+74952913351">+7 (495) 291-33-51</a> (круглосуточно).'
        )
    )


def useful_links_block() -> str:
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


def intro(topic: str, hint: str) -> str:
    return (
        wp_paragraph(
            f"На странице собраны {topic} в Москве. Проверьте актуальность данных перед визитом и уточните детали по телефону выбранного учреждения."
        )
        + wp_paragraph(hint)
    )


PAGES = {
    885: {
        "intro_topic": "адреса отделений ПФР",
        "intro_hint": "Для удобства список сгруппирован по административным округам.",
        "faq_title": "FAQ по адресам ПФР Москвы",
        "faq": [
            ("Можно ли использовать этот список как официальный источник?", "Список носит справочный характер. Перед поездкой рекомендуем уточнять информацию на официальных ресурсах и по телефону отделения."),
            ("Что уточнить перед визитом в отделение?", "Режим работы, перечень документов, формат приема (по записи или в порядке живой очереди), а также возможность дистанционного обращения."),
            ("Как быстро подобрать нужное отделение?", "Ориентируйтесь по административному округу и ближайшей станции метро, затем сверяйте телефон и адрес перед посещением."),
            ("Куда обратиться за помощью в сложной ситуации?", "Если нужна поддержка по сопутствующим вопросам, можно обратиться за консультацией к специалисту по телефону горячей линии."),
        ],
        "meta": "Адреса отделений ПФР Москвы по округам: телефоны, ориентиры и рекомендации по проверке данных перед визитом.",
        "slug": "adresa-pfr-moskvy",
    },
    894: {
        "intro_topic": "контакты ОВД Москвы",
        "intro_hint": "Список структурирован по округам, чтобы быстрее найти нужное подразделение.",
        "faq_title": "FAQ по ОВД Москвы",
        "faq": [
            ("Как выбрать нужное ОВД в Москве?", "Ориентируйтесь по району или округу, затем проверьте адрес и телефон подразделения перед обращением."),
            ("Нужно ли предварительно звонить в ОВД?", "Да, это помогает уточнить график приема, компетенцию подразделения и перечень документов для вашего вопроса."),
            ("Информация на странице может меняться?", "Да, графики и контакты периодически обновляются. Перед визитом рекомендуется дополнительная проверка."),
            ("Где получить консультацию по сложной ситуации?", "Вы можете связаться со специалистом по круглосуточному телефону и получить первичные рекомендации по дальнейшим действиям."),
        ],
        "meta": "ОВД Москвы по округам: адреса и телефоны подразделений, как быстро найти нужный отдел и что уточнить перед обращением.",
        "slug": "ovd-moskvy",
    },
    899: {
        "intro_topic": "адреса и телефоны поликлиник Москвы",
        "intro_hint": "В таблице собраны наименования учреждений, адреса и телефоны для предварительного уточнения информации.",
        "faq_title": "FAQ по поликлиникам Москвы",
        "faq": [
            ("Как пользоваться списком поликлиник на странице?", "Найдите подходящее учреждение по названию или району, затем свяжитесь с регистратурой для проверки графика и условий приема."),
            ("Можно ли записаться только по телефону?", "Способы записи зависят от конкретной поликлиники. Обычно доступны телефон, онлайн-запись и очное обращение."),
            ("Почему важно проверять данные перед визитом?", "Контакты и режим работы могут меняться, поэтому перед поездкой лучше уточнить информацию напрямую в учреждении."),
            ("Куда обратиться за дополнительной консультацией?", "При необходимости вы можете получить консультацию специалиста по круглосуточному телефону горячей линии."),
        ],
        "meta": "Поликлиники Москвы: большая таблица адресов и телефонов, рекомендации по проверке режима работы и записи перед визитом.",
        "slug": "polikliniki-moskvy",
    },
}


def update_content(post_id: int, content: str) -> None:
    path = TMP / f"post_{post_id}_new_content.html"
    path.write_text(content, encoding="utf-8")
    cmd = (
        f'cd "{ROOT}" && wp eval-file /home/s/slavab1j/remote_wp_eval_update_post_from_file.php '
        f"{post_id} {path}"
    )
    subprocess.check_call(cmd, shell=True)


def main() -> None:
    for post_id, cfg in PAGES.items():
        src = wp_get_content(post_id)
        new_content = (
            intro(cfg["intro_topic"], cfg["intro_hint"])
            + help_block()
            + useful_links_block()
            + src.strip()
            + "\n"
            + faq_block(cfg["faq_title"], cfg["faq"])
        )
        update_content(post_id, new_content)
        sh(f'cd "{ROOT}" && wp post meta update {post_id} _yoast_wpseo_metadesc "{cfg["meta"]}"')
        sh(f'cd "{ROOT}" && wp post meta update {post_id} rank_math_description "{cfg["meta"]}"')
        print(f"Updated post {post_id}")

    sh(f'cd "{ROOT}" && wp cache flush')
    print("Flushed wp cache")


if __name__ == "__main__":
    main()
