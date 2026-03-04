from pathlib import Path


SRC = Path(r"C:\SEO\out\backup\post_876_src_20260226_131219.html")
OUT = Path(r"C:\SEO\out\post_876_zags_seo_fixed_final.html")


def split_blocks(content: str) -> list[str]:
    blocks = []
    chunk = []
    for line in content.splitlines():
        chunk.append(line)
        if line.strip().startswith("<!-- /wp:"):
            blocks.append("\n".join(chunk).strip())
            chunk = []
    if chunk:
        blocks.append("\n".join(chunk).strip())
    return [b for b in blocks if b]


def main() -> None:
    source = SRC.read_text(encoding="utf-8")
    blocks = split_blocks(source)

    filtered: list[str] = []
    for b in blocks:
        # Drop only legacy mission/cta paragraphs at the tail.
        if "Миссия" in b and "МОСРИТУАЛ" in b:
            continue
        if 'href="tel:+74952913351"' in b and "strong" in b and "Миссия" not in b:
            # remove legacy standalone phone paragraph; we add modern help block below
            continue
        filtered.append(b)

    source_clean = "\n\n".join(filtered)

    intro = """<!-- wp:paragraph -->
<p><strong>ЗАГСы Москвы и Московской области</strong> — справочный список отделов и управлений, которые могут понадобиться при оформлении документов после смерти близкого человека.</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph -->
<p><strong>Важно:</strong> перед визитом в ЗАГС уточняйте актуальный адрес, режим работы и список документов. Данные на странице носят информационный характер и могут обновляться.</p>
<!-- /wp:paragraph -->

<!-- wp:heading {"level":2} -->
<h2 class="wp-block-heading">Список ЗАГСов Москвы и Московской области</h2>
<!-- /wp:heading -->"""

    how_to_use = """<!-- wp:heading {"level":2} -->
<h2 class="wp-block-heading">Как использовать список ЗАГСов для оформления документов</h2>
<!-- /wp:heading -->

<!-- wp:list -->
<ul><li>Найдите ближайший отдел ЗАГС по адресу из списка.</li><li>Проверьте график приёма и порядок обращения.</li><li>Подготовьте документы заявителя и профильные документы по вашей процедуре.</li><li>Уточните дополнительные требования в выбранном отделении.</li></ul>
<!-- /wp:list -->"""

    help_block = """<!-- wp:html -->
<section class="seo-help-specialist" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2 style="margin:0 0 10px; font-size:28px; line-height:1.25; color:#8f3f3a;">Помощь специалиста</h2>
  <p style="margin:0 0 10px; font-size:18px; line-height:1.5; color:#3f3f3f;">Если вам нужна помощь с оформлением документов и организацией похорон, мы подскажем порядок действий и поможем собрать комплект без лишних ошибок.</p>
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
  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;"><h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Для чего нужен список ЗАГСов на этой странице?</h3><div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Список помогает быстро найти отдел ЗАГС по нужному адресу и заранее подготовиться к оформлению документов.</div></div></div>
  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;"><h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Какие документы обычно нужны при обращении в ЗАГС?</h3><div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Точный перечень зависит от процедуры. Как правило, нужен документ заявителя и профильные документы по вашему случаю. Перед визитом лучше уточнить требования в конкретном отделении.</div></div></div>
  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;"><h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Нужно ли заранее звонить в выбранный ЗАГС?</h3><div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Да, это рекомендуется: можно уточнить график работы, формат приёма и актуальный список документов.</div></div></div>
  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;"><h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Куда обратиться, если нужна помощь с оформлением документов?</h3><div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">Вы можете получить консультацию по телефону <a href="tel:+74952913351">+7 (495) 291-33-51</a>. Специалист подскажет порядок действий и поможет с организацией процесса.</div></div></div>
</section>
<!-- /wp:html -->"""

    final = "\n\n".join([intro, source_clean, how_to_use, help_block, links_block, faq_block, ""])
    OUT.write_text(final, encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()

