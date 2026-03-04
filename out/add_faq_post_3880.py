import re
from pathlib import Path


SRC = Path(r"C:\SEO\out\post_3880_faq_src.html")
OUT = Path(r"C:\SEO\out\post_3880_faq_final.html")


FAQ_HTML = """
<section class="seo-faq-bottom" itemscope itemtype="https://schema.org/FAQPage" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2 style="margin:0 0 14px; font-size:28px; line-height:1.25; color:#8f3f3a;">Часто задаваемые вопросы</h2>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Какие документы нужны для похорон в первую очередь?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Обычно начинают с получения <strong>медицинского свидетельства о смерти</strong>, затем оформляют <strong>гербовое свидетельство о смерти</strong>. После этого собирают документы заявителя и оформляют услуги кладбища или крематория.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Где получить гербовое свидетельство о смерти?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Гербовое свидетельство оформляется в органах ЗАГС (в Москве часто через МФЦ). Как правило, потребуется медицинское свидетельство о смерти и паспорта (умершего — если есть, и заявителя).
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Отличается ли список документов для захоронения и кремации?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Базовые документы совпадают (гербовое свидетельство и паспорт заявителя). Для кремации дополнительно оформляют документы и оплату крематория, а для захоронения могут потребоваться документы на родственное захоронение/участок — по требованиям администрации кладбища.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Что делать, если смерть наступила при обстоятельствах, требующих проверки?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        В таких случаях сроки и перечень документов могут зависеть от процедур проверки. Для отдельных действий (например, кремации) может потребоваться дополнительное разрешение уполномоченного органа/должностного лица.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Можно ли поручить оформление документов ритуальному агенту?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Да. Специалист может помочь с организацией процесса и оформлением документов в зависимости от вашей ситуации. Для консультации позвоните: <a href="tel:+74952913351">+7 (495) 291-33-51</a>.
      </div>
    </div>
  </div>
</section>
""".strip()


def main() -> None:
    content = SRC.read_text(encoding="utf-8")

    # Remove existing FAQ blocks if any (wrapped or raw)
    wrapped_pattern = r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->'
    raw_pattern = r'<section class="seo-faq-bottom"[\s\S]*?</section>'
    content = re.sub(wrapped_pattern, "", content, flags=re.S)
    content = re.sub(raw_pattern, "", content, flags=re.S)

    faq_block = f"<!-- wp:html -->\n{FAQ_HTML}\n<!-- /wp:html -->"

    # Insert at the very end, after the gallery block (preferred)
    gallery_match = re.search(r"<!-- wp:acf/block-gallery [\\s\\S]*?/-->", content, flags=re.S)
    if gallery_match:
        insert_pos = gallery_match.end()
        content = content[:insert_pos] + "\n\n" + faq_block + "\n" + content[insert_pos:]
    else:
        content = content.rstrip() + "\n\n" + faq_block + "\n"

    OUT.write_text(content, encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()

