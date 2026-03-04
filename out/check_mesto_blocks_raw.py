import re
import subprocess

KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
HOST = "slavab1j_root@slavab1j.beget.tech"
WP = "cd /home/s/slavab1j/mosritual.net/public_html && "

POSTS = [
    ("aprelevskoe-kladbishhe", 8707),
    ("bolshevolzhskogo-kladbishha", 8709),
    ("dementevskoe-kladbishhe", 8723),
    ("domodedovskoe-kladbishhe", 8727),
    ("kladbishhe-novaya-derevnya", 8737),
]

for slug, pid in POSTS:
    cmd = ["ssh", "-i", KEY, HOST, WP + f"wp post get {pid} --field=post_content"]
    out = subprocess.run(
        cmd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stdout
    print(f"\n{slug}")
    print("services=", len(re.findall(r'<section class="seo-services-links"', out)))
    print("cemetery=", len(re.findall(r'<section class="seo-cemetery-links"', out)))
    print("freeplots=", len(re.findall(r'<section class="seo-free-plots-links"', out)))
    print("faq=", len(re.findall(r'<section class="seo-faq-bottom"', out)))
    print("shortcode=", out.count('[seo_random_products_dynamic count="20"]'))
