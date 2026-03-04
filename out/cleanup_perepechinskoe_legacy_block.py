from pathlib import Path
import re

src = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\wp_tmp\post_8403_before_cleanup.html")
dst = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1\out\wp_tmp\post_8403_after_cleanup.html")

text = src.read_text(encoding="utf-8")

# Remove legacy SEO fragment inside first infov2 desc:
# from "Перепечинское кладбище сайт" section through the old pricing section tail.
pattern = (
    r"\\u003ch3\\u003eПерепечинское кладбище сайт\\u003c/h3\\u003e"
    r".*?"
    r"МОСРИТУАЛ \+7 495 291-33-51\."
)

cleaned, n = re.subn(pattern, "", text, count=1, flags=re.S)
print(f"removed={n}")
dst.write_text(cleaned, encoding="utf-8")
