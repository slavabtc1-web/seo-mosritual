import re
from pathlib import Path


SRC = Path(r"C:\SEO\out\backup\post_3880_prehardening_20260226_130335.html")
OUT = Path(r"C:\SEO\out\post_3880_hardened_final.html")


FAQ_HTML = """
<section class="seo-faq-bottom" itemscope itemtype="https://schema.org/FAQPage" style="margin:20px 0; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2 style="margin:0 0 14px; font-size:28px; line-height:1.25; color:#8f3f3a;">Часто задаваемые вопросы</h2>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Какие документы нужны для похорон в первую очередь?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Обычно начинают с получения медицинского свидетельства о смерти, затем оформляют гербовое свидетельство о смерти. После этого подготавливают документы заявителя и выбирают формат похорон — захоронение или кремация.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Где получить гербовое свидетельство о смерти в Москве?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Гербовое свидетельство оформляется в органах ЗАГС (в Москве часто через МФЦ). Как правило, потребуются медицинское свидетельство о смерти и документ заявителя.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Чем отличаются документы для захоронения и кремации?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Базовые документы совпадают: гербовое свидетельство о смерти и паспорт заявителя. Для кремации дополнительно оформляют документы и оплату крематория, а для захоронения могут запросить документы на участок/родственное захоронение.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Что делать, если нет паспорта умершего на руках?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Порядок зависит от конкретной ситуации и места оформления документов. Обычно ориентируются на документы заявителя и сведения, которые запросят в медицинской организации, ЗАГС/МФЦ или профильной службе.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Какие документы нужны для подзахоронения в родственную могилу?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Обычно нужны документы, подтверждающие право на родственное захоронение, данные ответственного за участок и документы заявителя. Точный список лучше уточнить в администрации кладбища перед подачей.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Сколько времени занимает оформление документов на похороны?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Сроки зависят от обстоятельств смерти и конкретной процедуры (захоронение/кремация). При стандартной ситуации ключевые документы обычно оформляются в короткие сроки, но при дополнительных проверках сроки могут увеличиваться.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Можно ли поручить сбор документов ритуальному агенту?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Да, специалист может сопровождать оформление документов и координировать этапы организации похорон. Это помогает сократить время и снизить количество ошибок при подаче.
      </div>
    </div>
  </div>

  <div itemscope itemprop="mainEntity" itemtype="https://schema.org/Question" style="margin:0 0 14px;">
    <h3 itemprop="name" style="margin:0 0 6px; font-size:20px; line-height:1.35;">Где получить консультацию по документам на погребение?</h3>
    <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
      <div itemprop="text" style="color:#3f3f3f; font-size:16px; line-height:1.6;">
        Вы можете получить консультацию по телефону: <a href="tel:+74952913351">+7 (495) 291-33-51</a>. Подскажем порядок действий и перечень документов именно в вашей ситуации.
      </div>
    </div>
  </div>
</section>
""".strip()


def main() -> None:
    content = SRC.read_text(encoding="utf-8")

    wrapped_pattern = r'<!-- wp:html -->\s*<section class="seo-faq-bottom"[\s\S]*?</section>\s*<!-- /wp:html -->'
    faq_block = f"<!-- wp:html -->\n{FAQ_HTML}\n<!-- /wp:html -->"

    if re.search(wrapped_pattern, content, flags=re.S):
        content = re.sub(wrapped_pattern, faq_block, content, count=1, flags=re.S)
    else:
        content = content.rstrip() + "\n\n" + faq_block + "\n"

    OUT.write_text(content, encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()

