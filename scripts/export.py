#!/usr/bin/env python3
"""交付：python3 export.py 工作目录/pages.py 交付目录 前缀 [--webp]
只导出 pages.py 里 PAGES 列出的页，按 PAGES 顺序（posters/ 里其他旧图不会混进来）。
- 交付目录/前缀-NN-页名.png（原尺寸 2160×3240，发图用，放大也清楚）
- 交付目录/PDF-前缀.pdf（全部页合成一个 PDF，原尺寸、无损压缩）
- --webp：再出灰度 webp（上网站用，1440×2160 q80）"""
import sys, re, importlib.util; from pathlib import Path; from PIL import Image
pf, O, pre = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).expanduser(), sys.argv[3]; O.mkdir(parents=True, exist_ok=True)
sp = importlib.util.spec_from_file_location("pages", pf); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
pdf, miss = [], []
for i, (name, _) in enumerate(m.PAGES, 1):
    p = pf.parent / "posters" / f"{name}.png"
    if not p.exists(): miss.append(name); continue
    im = Image.open(p).convert("RGB"); title = re.sub(r"^[\w]*?\d+-", "", name)
    im.save(O / f"{pre}-{i:02d}-{title}.png", optimize=True)
    pdf.append(name)
    if "--webp" in sys.argv: im.convert("L").resize((1440, 2160), Image.LANCZOS).save(O / f"{pre}-{i:02d}.webp", quality=80)
if miss: sys.exit(f"这些页还没渲染，先跑 render.py：{miss}")
# PDF 用 PyMuPDF 直接嵌入 PNG（无损）。不要用 PIL 存 PDF：它会转成 JPEG，文字边缘发糊。
import fitz
doc = fitz.open()
for i, (name, _) in enumerate(m.PAGES, 1):
    pg = doc.new_page(width=540, height=810)
    pg.insert_image(pg.rect, filename=str(pf.parent / "posters" / f"{name}.png"))
doc.save(O / f"PDF-{pre}.pdf", deflate=True); doc.close()
print(len(pdf), "页 ->", O)
