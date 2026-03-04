#!/usr/bin/env python3
import subprocess
from pathlib import Path


ROOT = "/home/s/slavab1j/mosritual.net/public_html"
TMP = Path("/home/s/slavab1j")
TODAY = "27.02.2026"


PAGES = {
    917: {
        "slug": "pravoslavnye-pokhorony",
        "base_file": TMP / "post_917_original_clean.html",
        "intro": "Православные похороны включают духовную и организационную часть. Ниже собран базовый порядок действий в Москве, чтобы семье было проще пройти все этапы без лишних ошибок.",
        "focus": "Важно заранее согласовать формат отпевания, порядок прощания, транспорт и документы для захоронения. Это позволяет сохранить последовательность действий и снизить эмоциональную нагрузку на родственников.",
    },
    919: {
        "slug": "musulmanskie-pokhorony",
        "base_file": TMP / "post_919_original_clean.html",
        "intro": "Мусульманские похороны требуют точного соблюдения религиозных правил и оперативной организации. На странице — практический ориентир по ключевым этапам.",
        "focus": "Рекомендуется заранее определить ответственного за документы, транспорт и связь с профильными службами. Это помогает соблюдать сроки и провести обряд корректно.",
    },
    921: {
        "slug": "iudejjskie-pokhorony",
        "base_file": TMP / "post_921_original_clean.html",
        "intro": "Иудейские похороны строятся на традиции и четком ритуальном порядке. Материал помогает семье ориентироваться в последовательности действий в Москве.",
        "focus": "Практично заранее сверить список обязательных шагов и распределить организационные задачи между родственниками или доверенным специалистом.",
    },
    911: {
        "slug": "konfessionalnye-obryady",
        "base_file": TMP / "post_911_original_clean.html",
        "intro": "Раздел объединяет конфессиональные похоронные обряды: православие, ислам и иудаизм. Выберите нужное направление и переходите к пошаговому материалу.",
        "focus": "Для быстрого старта сначала определите конфессиональный порядок, затем проверьте документы и организационные вопросы.",
    },
}


def sh(cmd: str) -> str:
    return subprocess.check_output(cmd, shell=True, text=True)


def wp_paragraph(text: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n"


def wp_heading(text: str, level: int = 2) -> str:
    return f'<!-- wp:heading {{"level":{level}}} -->\n<h{level}>{text}</h{level}>\n<!-- /wp:heading -->\n'


def wp_list(items: list[str]) -> str:
    html = "\n".join([f"<li>{i}</li>" for i in items])
    return f"<!-- wp:list -->\n<ul>\n{html}\n</ul>\n<!-- /wp:list -->\n"


def buttons_grid(items: list[tuple[str, str]]) -> str:
    links = []
    for label, href in items:
        links.append(
            f'<a href="{href}" style="display:block;text-decoration:none;background:#B3504B;color:#fff;padding:12px 10px;border-radius:4px;text-align:center;font-weight:600;line-height:1.35;">{label}</a>'
        )
    return (
        "<!-- wp:html -->\n"
        '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:10px 0 22px;">'
        + "".join(links)
        + "</div>\n"
        '<style>@media (max-width: 980px){.entry-content div[style*="grid-template-columns:repeat(3"]{grid-template-columns:repeat(2,minmax(0,1fr)) !important;}}@media (max-width: 640px){.entry-content div[style*="grid-template-columns:repeat(3"]{grid-template-columns:1fr !important;}}</style>\n'
        "<!-- /wp:html -->\n"
    )


def useful_buttons(slug: str) -> str:
    common_info = [
        ("Православные похороны", "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/"),
        ("Мусульманские похороны", "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/"),
        ("Иудейские похороны", "https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/"),
        ("Необходимые документы", "https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/"),
        ("Городские учреждения", "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/"),
        ("Ритуальный агент", "https://mosritual.net/services/ritualnyjj-agent/"),
    ]
    if slug == "konfessionalnye-obryady":
        return wp_heading("Полезные ссылки по теме", 2) + buttons_grid(common_info)
    return wp_heading("Полезные ссылки по теме", 2) + buttons_grid(common_info)


def compact_faq(slug: str) -> str:
    if slug == "pravoslavnye-pokhorony":
        rows = [
            ("Можно ли организовать православные похороны без ошибок по документам?", "Да, если заранее проверить перечень документов и согласовать порядок действий."),
            ("Что важнее в первую очередь: обряд или организация?", "Оба аспекта важны: религиозная часть и корректная административная подготовка."),
        ]
    elif slug == "musulmanskie-pokhorony":
        rows = [
            ("Почему важна оперативность в мусульманских похоронах?", "Сроки проведения имеют значение в религиозной традиции, поэтому нужна четкая координация."),
            ("Кто помогает согласовать организационные шаги?", "Эти вопросы можно заранее уточнить у профильного специалиста."),
        ]
    elif slug == "iudejjskie-pokhorony":
        rows = [
            ("Какая ключевая особенность иудейского обряда?", "Строгое соблюдение традиции и последовательности ритуальных действий."),
            ("Как снизить риск организационных ошибок?", "Составить пошаговый план и заранее согласовать обязательные этапы."),
        ]
    else:
        rows = [
            ("Как выбрать нужную страницу раздела?", "Начните с конфессионального направления и переходите к тематическому материалу."),
            ("Где искать сопутствующие данные?", "Используйте ссылки на документы и городские учреждения в конце страницы."),
        ]

    paragraphs = []
    schema = []
    for q, a in rows:
        paragraphs.append(f"<p><strong>{q}</strong><br>{a}</p>")
        schema.append(
            '{"@type":"Question","name":"%s","acceptedAnswer":{"@type":"Answer","text":"%s"}}'
            % (q.replace('"', "&quot;"), a.replace('"', "&quot;"))
        )
    return (
        "<!-- wp:html -->\n"
        + "\n".join(paragraphs)
        + "\n"
        + '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":['
        + ",".join(schema)
        + "]}</script>\n"
        + "<!-- /wp:html -->\n"
    )


def main() -> None:
    for post_id, cfg in PAGES.items():
        base = cfg["base_file"].read_text(encoding="utf-8").strip()
        new_content = (
            wp_paragraph(cfg["intro"])
            + wp_heading("Что важно учесть семье", 2)
            + wp_paragraph(cfg["focus"])
            + wp_list(
                [
                    "сверьте документы и порядок действий до выезда;",
                    "зафиксируйте ответственного за организационные вопросы;",
                    "соблюдайте последовательность ритуальных и административных шагов.",
                ]
            )
            + base
            + "\n"
            + useful_buttons(cfg["slug"])
            + wp_paragraph(
                'Консультация по организации: <a href="tel:+74952913351">+7 (495) 291-33-51</a> (круглосуточно).'
            )
            + compact_faq(cfg["slug"])
            + wp_paragraph(
                f"<strong>Дата обновления:</strong> {TODAY}. Информация носит справочный характер и может меняться."
            )
        )

        out = TMP / f"post_{post_id}_balanced_intent.html"
        out.write_text(new_content, encoding="utf-8")
        sh(f'cd "{ROOT}" && wp eval-file /home/s/slavab1j/remote_wp_eval_update_post_from_file.php {post_id} {out}')
        print(f"Balanced post {post_id}")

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
