import re
import subprocess
from pathlib import Path
from urllib import request


PROGRESS_FILE = Path(r"C:\SEO\CEMETERIES_PROGRESS_LIST.txt")
SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"

NEW_SLUGS = [
    "aprelevskoe-kladbishhe",
    "bolshevolzhskogo-kladbishha",
    "dementevskoe-kladbishhe",
    "domodedovskoe-kladbishhe",
    "kladbishhe-novaya-derevnya",
    "kuncevskoe-kladbishhe",
    "levoberezhnoe-kladbishhe",
    "novodeviche-kladbishhe",
    "novoderevenskoe-kladbishhe",
    "novolyubereckoe-kladbishhe",
    "novoskhodnenskoe-kladbishhe",
    "novskoe-kladbishhe",
    "noginskoe-kladbishhe",
    "ozereckoe-kladbishhe",
    "orekhovskoe-kladbishhe",
    "orlovskoe-kladbishhe",
    "peredelkinskoe-kladbishhe",
    "rodnikovskoe-kladbishhe",
    "rozhdestvenskoe-kladbishhe",
    "rublevskoe-kladbishhe",
    "savvinskoe-kladbishhe",
    "spasskoe-kladbishhe",
    "staro-lyubereckoe-kladbishhe",
    "staro-markovskoe-kladbishhe",
    "staro-pokrovskoe-kladbishhe-moskva",
    "timiryazevskoe-kladbishhe",
    "tokarjovskoe-kladbishhe",
    "troice-lykovskoe-kladbishhe",
    "feninskoe-kladbishhe",
    "centralnoe-ramenskoe-kladbishhe",
    "cherkizovskoe-kladbishhe",
    "chernevskoe-kladbishhe",
    "sheremetevskoe-kladbishhe",
    "shherbinskoe-kladbishhe",
    "yasenevskoe-kladbishhe",
]


def run_ssh(cmd: str) -> str:
    proc = subprocess.run(
        ["ssh", "-i", SSH_KEY, SSH_HOST, cmd],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return (proc.stdout or "").strip()


def fetch(url: str) -> str:
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", "ignore")


def parse_old_slugs() -> list[str]:
    lines = PROGRESS_FILE.read_text(encoding="utf-8").splitlines()
    i = lines.index("PODTVERZHDENO_SDELANO:") + 1
    j = lines.index("OBSHII_SPISOK:")
    return [ln[2:].strip() for ln in lines[i:j] if ln.startswith("- ")]


def check_old_batch(old_slugs: list[str]) -> tuple[int, list[str]]:
    bad = []
    for slug in old_slugs:
        url = f"https://mosritual.net/cemeteries/{slug}/"
        html = fetch(url)
        issues = []
        if 'class="seo-faq-bottom"' not in html:
            issues.append("no_faq_block")
        if "Описание кладбища" not in html:
            issues.append("no_description_heading")
        if any(x in html for x in ("Ð", "Ñ", "�")):
            issues.append("mojibake")
        if issues:
            bad.append(f"{slug}: {','.join(issues)}")
    return len(old_slugs), bad


def check_new_batch(new_slugs: list[str]) -> tuple[int, list[str]]:
    bad = []
    for slug in new_slugs:
        # live check
        url = (
            "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/"
            f"mesto-na-kladbishhe/{slug}/"
        )
        html = fetch(url)
        issues = []
        if any(
            s in html
            for s in (
                "– Хованское (Западное)",
                "- Хованское (Западное)",
                "– Алабушевское кладбище",
                "- Алабушевское кладбище",
            )
        ):
            issues.append("legacy_free_plots_text")
        if "Часто задаваемые вопросы" not in html:
            issues.append("no_visible_faq_heading")
        # raw post_content check
        post_id = run_ssh(
            f"cd {WP_ROOT} && wp post list --name={slug} --post_type=any --field=ID"
        ).strip()
        if not post_id:
            issues.append("no_post_id")
        else:
            raw = run_ssh(f"cd {WP_ROOT} && wp post get {post_id} --field=post_content")
            if '<section class="seo-services-links"' not in raw:
                issues.append("no_services_block")
            if '<section class="seo-cemetery-links"' not in raw:
                issues.append("no_cemetery_block")
            if '<section class="seo-free-plots-links"' not in raw:
                issues.append("no_freeplots_block")
            if '[seo_random_products_dynamic count="20"]' not in raw:
                issues.append("no_products_shortcode")
            if '<section class="seo-faq-bottom"' not in raw:
                issues.append("no_faq_block")
        if issues:
            bad.append(f"{slug}: {','.join(issues)}")
    return len(new_slugs), bad


def main() -> None:
    old_slugs = parse_old_slugs()
    old_count, old_bad = check_old_batch(old_slugs)
    new_count, new_bad = check_new_batch(NEW_SLUGS)

    print(f"OLD_COUNT={old_count}")
    print(f"OLD_OK={old_count - len(old_bad)}")
    print(f"OLD_BAD={len(old_bad)}")
    for row in old_bad:
        print(f"OLD_ISSUE {row}")

    print(f"NEW_COUNT={new_count}")
    print(f"NEW_OK={new_count - len(new_bad)}")
    print(f"NEW_BAD={len(new_bad)}")
    for row in new_bad:
        print(f"NEW_ISSUE {row}")

    print(f"TOTAL_DONE={old_count + new_count}")


if __name__ == "__main__":
    main()
