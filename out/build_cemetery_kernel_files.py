import csv
from pathlib import Path
from collections import Counter, defaultdict

base = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out")
full_in = base / "kernel_global.csv"
rows = []
with full_in.open('r', encoding='utf-8', newline='') as f:
    r = csv.DictReader(f)
    for row in r:
        rows.append(row)

full_out = base / "kernel_cemeteries_global.csv"
with full_out.open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['url','kind','term'])
    w.writeheader()
    w.writerows(rows)

counter = Counter()
examples = defaultdict(list)
for row in rows:
    t = row['term']
    u = row['url']
    counter[t] += 1
    if len(examples[t]) < 3 and u not in examples[t]:
        examples[t].append(u)

top_out = base / "kernel_cemeteries_top200.csv"
with top_out.open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['term','count','example_urls'])
    w.writeheader()
    for term, cnt in counter.most_common(200):
        w.writerow({'term': term, 'count': cnt, 'example_urls': ' | '.join(examples[term])})

kind_counter = Counter(row['kind'] for row in rows)
print(f"ROWS={len(rows)}")
print(f"UNIQUE_TERMS={len(counter)}")
print(f"PRIMARY={kind_counter.get('primary',0)} SECONDARY={kind_counter.get('secondary',0)} ENTITIES={kind_counter.get('entities',0)}")
print(str(full_out))
print(str(top_out))
