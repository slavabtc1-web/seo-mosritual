from pathlib import Path


BASE = Path(r"C:\SEO\out")


def wp_paragraph(text: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n"


def wp_heading(text: str, level: int = 2) -> str:
    return f'<!-- wp:heading {{"level":{level}}} -->\n<h{level}>{text}</h{level}>\n<!-- /wp:heading -->\n'


def wp_list(items: list[str]) -> str:
    inner = "\n".join([f"<li>{item}</li>" for item in items])
    return f"<!-- wp:list -->\n<ul>\n{inner}\n</ul>\n<!-- /wp:list -->\n"


def build_help_block() -> str:
    return (
        wp_heading("Помощь специалиста", 2)
        + wp_paragraph(
            "Если нужно срочно уточнить порядок действий и документы, получите бесплатную консультацию: "
            '<a href="tel:+74952913351">+7 (495) 291-33-51</a> (круглосуточно).'
        )
    )


def build_useful_links_block() -> str:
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


def build_faq_block(title: str, qa: list[tuple[str, str]]) -> str:
    faq_html = [f"<h2>{title}</h2>"]
    schema_items = []
    for q, a in qa:
        faq_html.append(f"<h3>{q}</h3>")
        faq_html.append(f"<p>{a}</p>")
        schema_items.append(
            '{"@type":"Question","name":"%s","acceptedAnswer":{"@type":"Answer","text":"%s"}}'
            % (q.replace('"', "&quot;"), a.replace('"', "&quot;"))
        )
    schema = (
        '<script type="application/ld+json">'
        '{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[%s]}'
        "</script>" % ",".join(schema_items)
    )
    faq_html.append(schema)
    joined = "\n".join(faq_html)
    return f"<!-- wp:html -->\n{joined}\n<!-- /wp:html -->\n"


def build_intro(topic: str, hint: str) -> str:
    return (
        wp_paragraph(
            f"На странице собраны {topic} в Москве. "
            f"Проверьте актуальность данных перед визитом и уточните детали по телефону выбранного учреждения."
        )
        + wp_paragraph(hint)
    )


CONFIG = {
    885: {
        "src": BASE / "post_885_src.html",
        "dst": BASE / "post_885_new.html",
        "intro_topic": "адреса отделений ПФР",
        "intro_hint": "Для удобства список сгруппирован по административным округам.",
        "faq_title": "FAQ по адресам ПФР Москвы",
        "faq": [
            (
                "Можно ли использовать этот список как официальный источник?",
                "Список носит справочный характер. Перед поездкой рекомендуем уточнять информацию на официальных ресурсах и по телефону отделения.",
            ),
            (
                "Что уточнить перед визитом в отделение?",
                "Режим работы, перечень документов, формат приема (по записи или в порядке живой очереди), а также возможность дистанционного обращения.",
            ),
            (
                "Как быстро подобрать нужное отделение?",
                "Ориентируйтесь по административному округу и ближайшей станции метро, затем сверяйте телефон и адрес перед посещением.",
            ),
            (
                "Куда обратиться за помощью в сложной ситуации?",
                "Если нужна поддержка по сопутствующим вопросам, можно обратиться за консультацией к специалисту по телефону горячей линии.",
            ),
        ],
    },
    894: {
        "src": BASE / "post_894_src.html",
        "dst": BASE / "post_894_new.html",
        "intro_topic": "контакты ОВД Москвы",
        "intro_hint": "Список структурирован по округам, чтобы быстрее найти нужное подразделение.",
        "faq_title": "FAQ по ОВД Москвы",
        "faq": [
            (
                "Как выбрать нужное ОВД в Москве?",
                "Ориентируйтесь по району или округу, затем проверьте адрес и телефон подразделения перед обращением.",
            ),
            (
                "Нужно ли предварительно звонить в ОВД?",
                "Да, это помогает уточнить график приема, компетенцию подразделения и перечень документов для вашего вопроса.",
            ),
            (
                "Информация на странице может меняться?",
                "Да, графики и контакты периодически обновляются. Перед визитом рекомендуется дополнительная проверка.",
            ),
            (
                "Где получить консультацию по сложной ситуации?",
                "Вы можете связаться со специалистом по круглосуточному телефону и получить первичные рекомендации по дальнейшим действиям.",
            ),
        ],
    },
    899: {
        "src": BASE / "post_899_src.html",
        "dst": BASE / "post_899_new.html",
        "intro_topic": "адреса и телефоны поликлиник Москвы",
        "intro_hint": "В таблице собраны наименования учреждений, адреса и телефоны для предварительного уточнения информации.",
        "faq_title": "FAQ по поликлиникам Москвы",
        "faq": [
            (
                "Как пользоваться списком поликлиник на странице?",
                "Найдите подходящее учреждение по названию или району, затем свяжитесь с регистратурой для проверки графика и условий приема.",
            ),
            (
                "Можно ли записаться только по телефону?",
                "Способы записи зависят от конкретной поликлиники. Обычно доступны телефон, онлайн-запись и очное обращение.",
            ),
            (
                "Почему важно проверять данные перед визитом?",
                "Контакты и режим работы могут меняться, поэтому перед поездкой лучше уточнить информацию напрямую в учреждении.",
            ),
            (
                "Куда обратиться за дополнительной консультацией?",
                "При необходимости вы можете получить консультацию специалиста по круглосуточному телефону горячей линии.",
            ),
        ],
    },
}


def main() -> None:
    for post_id, cfg in CONFIG.items():
        src = cfg["src"].read_text(encoding="utf-8")
        new_content = (
            build_intro(cfg["intro_topic"], cfg["intro_hint"])
            + build_help_block()
            + build_useful_links_block()
            + src.strip()
            + "\n"
            + build_faq_block(cfg["faq_title"], cfg["faq"])
        )
        cfg["dst"].write_text(new_content, encoding="utf-8")
        print(f"Prepared: post {post_id} -> {cfg['dst']}")


if __name__ == "__main__":
    main()
