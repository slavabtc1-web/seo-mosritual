#!/usr/bin/env python3
import subprocess
from pathlib import Path


ROOT = "/home/s/slavab1j/mosritual.net/public_html"
TMP = Path("/home/s/slavab1j")
POST_IDS = [919, 917, 921, 911]

SIDEBAR_START = "<!-- conf-agent-sidebar:start -->"
SIDEBAR_END = "<!-- conf-agent-sidebar:end -->"
FORM_START = "<!-- conf-agent-form:start -->"
FORM_END = "<!-- conf-agent-form:end -->"


def sh(cmd: str) -> str:
    return subprocess.check_output(cmd, shell=True, text=True)


def remove_section(text: str, start_marker: str, end_marker: str) -> str:
    while True:
        s = text.find(start_marker)
        if s == -1:
            break
        e = text.find(end_marker, s)
        if e == -1:
            break
        text = text[:s] + text[e + len(end_marker):]
    return text


def build_sidebar_html_block() -> str:
    html = f"""
{SIDEBAR_START}
<!-- wp:html -->
<div style="float:right; width:330px; margin:0 0 24px 24px;">
  <div class="sidebar">
    <div class="sidebar__form sidebar-form">
      <div class="sidebar-form__image">
        <img src="https://mosritual.net/wp-content/uploads/2023/05/111-1.jpg" alt="" width="330" height="248" style="width:100%;height:auto;display:block;">
      </div>
      <div class="sidebar-form__main">
        <h5 class="sidebar-form__title">Введите номер телефона и мы Вам перезвоним</h5>
        <div class="sidebar-form__body form-v2">
          <input type="tel" name="your-phone" placeholder="Ваш телефон*" class="sidebar-form__input input" required>
          <button class="btn-main sidebar-form__btn" form-send>вызвать агента</button>
        </div>
      </div>
    </div>
    <a class="sidebar__banner sidebar-banner" href="https://mosritual.net/raschjot-stoimosti-na-ritualnye-uslugi/" style="display:block;background-image:url('https://mosritual.net/wp-content/themes/themename/assets/img/sidebar-bg.jpg');background-size:cover;background-position:center;">
      <div class="sidebar-banner__title">Рассчитать стоимость похорон онлайн</div>
      <div class="sidebar-banner__arrow">→</div>
    </a>
  </div>
</div>
<!-- /wp:html -->
{SIDEBAR_END}
""".strip()
    return html + "\n"


def build_agent_form_block() -> str:
    return (
        f"{FORM_START}\n"
        '<!-- wp:acf/block-form {"name":"acf/block-form","data":{"block-title":"Вызвать ритуального агента","_block-title":"field_646636bd05e90","decsription":"Для освобождения от тяжёлых забот, достаточно оставить номер телефона. Мы перезвоним в ближайшее время","_decsription":"field_646636c505e91","image":9285,"_image":"field_646636d705e92","switch":"0","_switch":"field_64672c05d6dcf"},"align":"wide","mode":"edit"} /-->\n'
        f"{FORM_END}\n"
    )


def main() -> None:
    sidebar_block = build_sidebar_html_block()
    form_block = build_agent_form_block()
    injection = sidebar_block + form_block

    for post_id in POST_IDS:
        content = sh(f'cd "{ROOT}" && wp post get {post_id} --field=post_content')
        content = remove_section(content, SIDEBAR_START, SIDEBAR_END)
        content = remove_section(content, FORM_START, FORM_END)

        faq_pos = content.find("<!-- wp:html -->\n<h2>FAQ")
        if faq_pos == -1:
            faq_pos = len(content)
        new_content = content[:faq_pos] + injection + content[faq_pos:]

        out = TMP / f"post_{post_id}_with_agent_cta.html"
        out.write_text(new_content, encoding="utf-8")
        sh(
            f'cd "{ROOT}" && wp eval-file /home/s/slavab1j/remote_wp_eval_update_post_from_file.php {post_id} {out}'
        )
        print(f"Updated post {post_id}")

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
