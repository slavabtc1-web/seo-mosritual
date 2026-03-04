from pathlib import Path


SRC = Path(r"C:\SEO\out\post_796_src.html")
OUT = Path(r"C:\SEO\out\post_796_mfc_seo_final.html")


def main() -> None:
    table_block = SRC.read_text(encoding="utf-8").strip()

    intro = """<!-- wp:paragraph -->
<p><strong>МФЦ Москвы</strong> — ключевая точка оформления документов, которые часто нужны при организации похорон: получения свидетельств, справок и других официальных бумаг. Ниже собран список адресов многофункциональных центров по районам Москвы.</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph -->
<p><strong>Важно:</strong> перед визитом в МФЦ уточняйте актуальный режим работы и перечень документов. Данные в таблице носят справочный характер и могут обновляться.</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"level":2} -->
<h2 class="wp-block-heading">Адреса МФЦ Москвы по районам</h2>
<!-- /wp:heading -->"""

    how_to_use = """<!-- wp:heading {"level":2} -->
<h2 class="wp-block-heading">Как использовать список МФЦ для оформления документов</h2>
<!-- /wp:heading -->

<!-- wp:list {"ordered":true} -->
<ol><li>Определите удобный МФЦ по району проживания или месту обращения.</li><li>Уточните, какие документы нужны именно в вашей ситуации.</li><li>Подготовьте паспорта, медицинские и иные документы по списку.</li><li>Проверьте график работы МФЦ перед выездом.</li></ol>
<!-- /wp:list -->"""

    help_block = """<!-- wp:html -->
<section class="seo-help-specialist" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">Помощь специалиста</h2>
  <p style="margin:0 0 10px; font-size:18px; line-height:1.5; color:#3f3f3f;">Если вам нужна помощь с оформлением документов и организацией похорон, мы подскажем порядок действий и поможем собрать пакет без лишних поездок.</p>
  <div style="display:flex; flex-wrap:wrap; gap:10px;">
    <a href="tel:+74952913351" style="display:inline-block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700;">Позвонить: +7 (495) 291-33-51</a>
    <a href="https://mosritual.net/kontakty/" style="display:inline-block; padding:12px 14px; background:#ffffff; border:1px solid #8f3f3a; border-radius:8px; color:#8f3f3a; text-decoration:none; font-size:18px; font-weight:700;">Контакты</a>
  </div>
</section>
<!-- /wp:html -->"""

    links_block = """<!-- wp:html -->
<section class="seo-services-links" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">Полезные разделы</h2>
  <div style="display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;">
    <a href="https://mosritual.net/services/yuridicheskoe-obsluzhivanie/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;">Юридическое сопровождение</a>
    <a href="https://mosritual.net/services/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;">Услуги</a>
    <a href="https://mosritual.net/services/pakety-uslug/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;">Пакеты услуг</a>
    <a href="https://mosritual.net/services/ritualnyjj-agent/" style="display:block; padding:12px 14px; background:#8f3f3a; border:1px solid #8f3f3a; border-radius:8px; color:#fff; text-decoration:none; font-size:18px; font-weight:700; text-align:center;">Ритуальный агент</a>
  </div>
</section>
<!-- /wp:html -->"""

    faq_block = """<!-- wp:html -->
<section class="seo-faq-bottom" itemscope itemtype="https://schema.org/FAQPage" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2 style="margin:0 0 14px; font-size:28px; line-height:1.25; color:#8f3f3a;">Часто задаваемые вопросы</h2>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Зачем нужен список МФЦ при организации похорон?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Через МФЦ часто оформляют документы, связанные с регистрационными и юридическими процедурами. Список помогает быстрее выбрать удобный адрес и сократить время на оформление.</div></div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Нужно ли записываться в МФЦ заранее?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Рекомендуется заранее проверить условия приёма выбранного центра: по записи или в порядке живой очереди. Это зависит от конкретного отделения и услуги.</div></div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Какие документы чаще всего проверяют перед визитом в МФЦ?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Обычно проверяют паспорт заявителя, свидетельства и профильные справки по конкретной услуге. Точный список лучше уточнить заранее по выбранной процедуре.</div></div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Куда обратиться, если нужна помощь с оформлением всех документов?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Вы можете обратиться за консультацией к специалисту по телефону <a href="tel:+74952913351">+7 (495) 291-33-51</a>. Мы подскажем порядок действий и поможем организовать процесс.</div></div>
  </div>
</section>
<!-- /wp:html -->"""

    final = "\n\n".join([intro, table_block, how_to_use, help_block, links_block, faq_block, ""])
    OUT.write_text(final, encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()

