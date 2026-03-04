import re
import subprocess
import tempfile
from pathlib import Path

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

PAGES = [
    (1888, "centralnyjj-institut-travmatologii-i-ortopedii-im-n-n-priorova", "Морг Центрального института травматологии и ортопедии им. Н. Н. Приорова"),
    (1891, "gospital-dlya-veteranov-vojjn-3", "Морг госпиталя для ветеранов войн №3"),
    (1894, "morg-goroda-vidnoe", "Морг города Видное"),
    (1898, "glavnyjj-klinicheskijj-voennyjj-gospital-fsb-rf", "Морг Главного клинического военного госпиталя ФСБ РФ"),
    (1902, "morg-pri-morozovskojj-detskojj-gorodskojj-klinicheskojj-bolnice", "Морг при Морозовской детской городской клинической больнице"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "").strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local: Path, remote: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local), f"{SSH_HOST}:{remote}"])


def fix_faq_heading(content: str, title_base: str) -> str:
    return re.sub(r"FAQ по странице [^<\r\n]+", f"FAQ по странице {title_base}", content)


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for post_id, slug, title_base in PAGES:
            src = ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            fixed = fix_faq_heading(src, title_base)
            local = tdp / f"post_{post_id}_fix_all.html"
            local.write_text(fixed, encoding="utf-8")
            remote = f"/home/s/slavab1j/post_{post_id}_fix_all.html"
            scp_upload(local, remote)
            ssh(f"cd {WP_ROOT} && wp eval-file {REMOTE_APPLY} {post_id} {remote}")

            seo_title = f"{title_base}: адрес и порядок действий"
            seo_desc = f"{title_base}: адрес, телефоны, порядок действий для родственников, документы и FAQ."
            ssh(f"cd {WP_ROOT} && wp post update {post_id} --post_title='{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} rank_math_title '{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} rank_math_description '{seo_desc}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} _yoast_wpseo_title '{seo_title}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} _yoast_wpseo_metadesc '{seo_desc}'")
            ssh(f"cd {WP_ROOT} && wp post meta update {post_id} rank_math_canonical_url 'https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}/'")
            ssh(f"cd {WP_ROOT} && rm -rf {WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/morgi-moskvy/{slug}*")
            print(f"fixed {slug}", flush=True)
        ssh(f"cd {WP_ROOT} && wp cache flush")
        print("done", flush=True)


if __name__ == "__main__":
    main()
