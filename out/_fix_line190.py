from pathlib import Path
p = Path(r"c:/SEO/out/generate_apply_morg_batch_gpt4o.py")
lines = p.read_text(encoding="utf-8").splitlines()
lines[189] = '    lines = [x.strip(" .,\\t") for x in re.split(r"[\\r\\n]+", text) if x.strip()]'
del lines[190]
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("ok")
