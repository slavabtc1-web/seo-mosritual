import pathlib
import re


HTML_PATH = pathlib.Path(r"C:\SEO\out\khramy_catalog_mock.html")


def main() -> None:
    html = HTML_PATH.read_text(encoding="utf-8")

    html = html.replace(
        "<title>Храмы Москвы и МО — тестовый каталог</title>",
        "<title>Храмы Москвы и Московской области — каталог с поиском и картой</title>",
    )
    html = html.replace(
        '<meta name="description" content="Тестовый макет каталога храмов с поиском, фильтрами, алфавитом и картой.">',
        '<meta name="description" content="Каталог храмов, церквей и соборов Москвы и Московской области: поиск по названию и адресу, фильтр по алфавиту, карта и быстрый маршрут в Яндекс Картах.">',
    )
    html = html.replace(
        "<h1>Храмы Москвы и Московской области — тестовый каталог</h1>",
        '<h2 class="catalog-title">Храмы Москвы и Московской области — каталог</h2>',
    )
    html = html.replace(
        "Старый контент удален в макете. Ниже тестовая версия нового каталога: поиск, фильтры, алфавит, карта и маршрут в Яндекс.",
        "Найдите храм, церковь или собор по названию, адресу, городу и алфавиту. Доступна карта объектов и быстрый переход к маршруту в Яндекс Картах.",
    )

    html = html.replace(
        ".lead {\n      margin: 0 0 16px;\n      color: var(--muted);\n    }\n",
        ".lead {\n      margin: 0 0 16px;\n      color: var(--muted);\n    }\n    .catalog-title {\n      margin: 0 0 8px;\n      font-size: 30px;\n      line-height: 1.2;\n    }\n    .seo-block {\n      background: var(--card);\n      border: 1px solid var(--line);\n      border-radius: 12px;\n      padding: 14px;\n      margin-bottom: 16px;\n    }\n    .seo-block h2 {\n      margin: 0 0 8px;\n      font-size: 22px;\n    }\n    .seo-block p {\n      margin: 0 0 8px;\n      font-size: 15px;\n    }\n    .seo-links a {\n      margin-right: 10px;\n      white-space: nowrap;\n    }\n",
    )

    intro_section = (
        '\n    <section class="seo-block" id="seoIntro">\n'
        "      <h2>Каталог храмов Москвы и МО</h2>\n"
        "      <p>В каталоге собраны действующие храмы, церкви и соборы Москвы и Московской области. Используйте строку поиска, фильтр по региону и алфавитный указатель, чтобы быстро найти нужный объект.</p>\n"
        "      <p>Для каждой записи доступны адрес, контакты, время работы (если указано в источнике), отметка на карте и кнопка быстрого перехода к маршруту в Яндекс Картах.</p>\n"
        "    </section>\n"
    )
    html = html.replace(
        '<section class="cards" id="cards"></section>',
        intro_section + '    <section class="cards" id="cards"></section>',
    )

    tail_section = (
        '\n    <section class="seo-block" id="seoFaq">\n'
        "      <h2>Часто задаваемые вопросы</h2>\n"
        "      <h3>Как найти храм рядом с нужным адресом?</h3>\n"
        "      <p>Введите часть адреса в строку поиска или выберите объект на карте — выдача отфильтруется автоматически.</p>\n"
        "      <h3>Можно ли отобрать только храмы Московской области?</h3>\n"
        "      <p>Да, используйте фильтр «Регион» и выберите «Московская область».</p>\n"
        "      <h3>Как быстро построить маршрут?</h3>\n"
        "      <p>Нажмите кнопку «Маршрут в Яндекс Картах» в карточке нужного объекта.</p>\n"
        "    </section>\n"
        '    <section class="seo-block seo-links" id="seoLinks">\n'
        "      <h2>Полезные разделы</h2>\n"
        '      <p><a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/">Морги Москвы</a>'
        ' <a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy/">Крематории Москвы</a>'
        ' <a href="https://mosritual.net/poleznaya-informaciya/kladbishha-moskvy/">Кладбища Москвы</a></p>\n'
        "    </section>\n"
        '    <script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":"Как найти храм рядом с нужным адресом?","acceptedAnswer":{"@type":"Answer","text":"Введите часть адреса в строку поиска или выберите объект на карте — выдача отфильтруется автоматически."}},{"@type":"Question","name":"Можно ли отобрать только храмы Московской области?","acceptedAnswer":{"@type":"Answer","text":"Да, используйте фильтр «Регион» и выберите «Московская область»."}},{"@type":"Question","name":"Как быстро построить маршрут?","acceptedAnswer":{"@type":"Answer","text":"Нажмите кнопку «Маршрут в Яндекс Картах» в карточке нужного объекта."}}]}</script>\n'
    )
    html = html.replace(
        "    </section>\n  </div>\n\n  <div id=\"metroModal\"",
        "    </section>\n" + tail_section + "  </div>\n\n  <div id=\"metroModal\"",
    )

    html = re.sub(
        r"const temples = \[[\s\S]*?\];\s*\n\s*const metroStations = ",
        'const DATA_URL = "https://mosritual.net/out/khramy_dataset.json";\n    let temples = [];\n\n    const metroStations = ',
        html,
        count=1,
    )

    insertion_point = "let stationPlacemark;\n    let visibleLimit = 0;\n"
    loader_js = (
        "let stationPlacemark;\n    let visibleLimit = 0;\n"
        "\n"
        "    async function loadTemplesData() {\n"
        "      resultMeta.textContent = \"Загрузка каталога...\";\n"
        "      try {\n"
        "        const resp = await fetch(DATA_URL, { cache: \"no-store\" });\n"
        "        if (!resp.ok) throw new Error(\"HTTP \" + resp.status);\n"
        "        temples = await resp.json();\n"
        "      } catch (e) {\n"
        "        resultMeta.textContent = \"Ошибка загрузки данных каталога\";\n"
        "        temples = [];\n"
        "      }\n"
        "    }\n"
    )
    html = html.replace(insertion_point, loader_js, 1)

    html = html.replace(
        "    buildAlpha();\n    initMetroModal();\n    bindEvents();\n    render(true);\n    initMap();\n",
        "    async function bootstrap() {\n      buildAlpha();\n      initMetroModal();\n      bindEvents();\n      await loadTemplesData();\n      render(true);\n      initMap();\n    }\n\n    bootstrap();\n",
        1,
    )

    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"updated={HTML_PATH}")


if __name__ == "__main__":
    main()

