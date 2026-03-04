import re, json
from pathlib import Path
files=[
 r'c:\SEO\out\feninskoe_live_v1.html',
 r'c:\SEO\out\feninskoe_live_v2_nocache.html',
 r'c:\SEO\out\feninskoe_live_v3_ua.html',
]
banned=[r'живописн',r'богатая истор',r'известные личност',r'начинается от определенной суммы']
for f in files:
    t=Path(f).read_text(encoding='utf-8',errors='ignore')
    low=t.lower()
    pars=[re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',p)).strip().lower() for p in re.findall(r'<p[^>]*>(.*?)</p>',t,flags=re.I|re.S)]
    seen={}
    for p in pars:
        if not p or p in {'[',']'} or 'seo_random_products_dynamic' in p or len(p) < 20:
            continue
        seen[p]=seen.get(p,0)+1
    dups=sum(1 for v in seen.values() if v>=2)
    result={
        'file': Path(f).name,
        'banned': any(re.search(p,low) for p in banned),
        'dupe_paragraphs': dups,
        'map_block': ('block-only-map' in low),
        'faq_blocks': low.count('class="seo-faq-bottom"'),
        'products_blocks': low.count('class="seo-random-products"'),
        'products_count12_rendered': ('seo-random-products' in low),
        'cta_shop': ('/shop/' in low and 'смотреть каталог товаров' in low),
        'h1_count': len(re.findall(r'<h1[^>]*>',t,flags=re.I)),
        'h2_count': len(re.findall(r'<h2[^>]*>',t,flags=re.I)),
    }
    print(json.dumps(result, ensure_ascii=False))
