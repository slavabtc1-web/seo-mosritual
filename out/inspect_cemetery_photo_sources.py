import re
import urllib.request


urls = [
    "https://mosritual.net/cemeteries/akulovskoe-kladbishhe/",
    "https://mosritual.net/cemeteries/feninskoe-kladbishhe/",
    "https://mosritual.net/cemeteries/alabushevskoe-kladbishhe-5/",
]

for u in urls:
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    imgs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html, re.I)
    uploads = [x for x in imgs if "/wp-content/uploads/" in x]
    print("\nURL", u)
    print("uploads_imgs_count", len(uploads))
    print("uploads_imgs_sample", uploads[:5])
    print("has_hero_slide_id", "hero-slide" in html)
    print("has_place_layout2", ("block-place-layout-2" in html) or ("wp-block-acf-block-place-layout-2" in html))
    print("has_wp_html_wrapper", "<!-- wp:html -->" in html)

