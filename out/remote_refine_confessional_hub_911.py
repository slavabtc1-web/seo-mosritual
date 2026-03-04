#!/usr/bin/env python3
import subprocess
from datetime import datetime
from pathlib import Path


ROOT = "/home/s/slavab1j/mosritual.net/public_html"
TMP = Path("/home/s/slavab1j")
TODAY = datetime.now().strftime("%d.%m.%Y")
POST_ID = 911


def sh(cmd: str) -> str:
    return subprocess.check_output(cmd, shell=True, text=True)


def wp_paragraph(text: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n"


def wp_heading(text: str, level: int = 2) -> str:
    return f'<!-- wp:heading {{"level":{level}}} -->\n<h{level}>{text}</h{level}>\n<!-- /wp:heading -->\n'


def wp_list(items: list[str]) -> str:
    inner = "\n".join([f"<li>{item}</li>" for item in items])
    return f"<!-- wp:list -->\n<ul>\n{inner}\n</ul>\n<!-- /wp:list -->\n"


def faq_block() -> str:
    qa = [
        (
            "Какие конфессиональные направления представлены в разделе?",
            "Собраны материалы по православным, мусульманским и иудейским похоронам с базовым порядком проведения.",
        ),
        (
            "С чего лучше начать подготовку?",
            "С выбора соответствующего конфессионального порядка, затем проверьте организационные вопросы и необходимые документы.",
        ),
        (
            "Можно ли получить консультацию перед организацией?",
            "Да, можно обратиться по круглосуточной горячей линии и получить первичные рекомендации по дальнейшим шагам.",
        ),
        (
            "Где посмотреть связанные полезные страницы?",
            "На странице есть блоки со ссылками на профильные материалы, документы и городские учреждения.",
        ),
    ]
    html = ["<h2>FAQ по конфессиональным обрядам</h2>"]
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


def main() -> None:
    base = (TMP / "post_911_original_clean.html").read_text(encoding="utf-8").strip()

    content = (
        wp_paragraph(
            "Раздел объединяет материалы по конфессиональным похоронным обрядам: православие, ислам и иудаизм. "
            "Выберите нужное направление и изучите порядок проведения."
        )
        + wp_paragraph(
            f"<strong>Дата обновления:</strong> {TODAY}. Информация носит справочный характер и может меняться."
        )
        + base
        + "\n"
        + wp_heading("Поддержка специалиста 24/7", 2)
        + wp_paragraph(
            'Если нужна консультация по организации похорон с учетом конфессиональных требований, '
            'позвоните: <a href="tel:+74952913351">+7 (495) 291-33-51</a> (круглосуточно).'
        )
        + wp_heading("Полезные разделы сервиса", 2)
        + wp_list(
            [
                '<a href="https://mosritual.net/services/religioznoe-soprovozhdenie/">Религиозное сопровождение</a>',
                '<a href="https://mosritual.net/services/yuridicheskoe-obsluzhivanie/">Юридическое сопровождение</a>',
                '<a href="https://mosritual.net/services/pakety-uslug/">Пакеты услуг</a>',
                '<a href="https://mosritual.net/services/ritualnyjj-agent/">Ритуальный агент</a>',
            ]
        )
        + wp_heading("Рекомендуем по теме", 2)
        + wp_list(
            [
                '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/pravoslavnye-pokhorony/">Православные похороны</a>',
                '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/musulmanskie-pokhorony/">Мусульманские похороны</a>',
                '<a href="https://mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/iudejjskie-pokhorony/">Иудейские похороны</a>',
                '<a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/">Необходимые документы на погребение</a>',
                '<a href="https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/">Городские учреждения</a>',
            ]
        )
        + faq_block()
    )

    p = TMP / "post_911_refined_layout.html"
    p.write_text(content, encoding="utf-8")
    sh(
        f'cd "{ROOT}" && wp eval-file /home/s/slavab1j/remote_wp_eval_update_post_from_file.php {POST_ID} {p}'
    )

    sh(
        f'cd "{ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_title "Конфессиональные обряды: православие, ислам, иудаизм"'
    )
    sh(
        f'cd "{ROOT}" && wp post meta update {POST_ID} rank_math_title "Конфессиональные обряды: православие, ислам, иудаизм"'
    )
    sh(f'cd "{ROOT}" && wp cache flush')
    sh(
        'rm -rf '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady/index* '
        '/home/s/slavab1j/mosritual.net/public_html/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/konfessionalnye-obryady*'
    )
    print("Refined post 911")


if __name__ == "__main__":
    main()
