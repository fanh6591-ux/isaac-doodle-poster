#!/usr/bin/env python3
"""拼总览图，用来挑插画或检查海报。
python3 sheet.py doodles 工作目录      -> 工作目录/sheet-doodles.jpg（每个编号 a|b 并排，带编号）
python3 sheet.py posters 工作目录      -> 工作目录/sheet-posters.jpg（全部海报一排一排）"""
import sys; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
mode, W = sys.argv[1], Path(sys.argv[2])
f = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 28, index=2)
if mode == "doodles":
    ds = sorted((W / "doodles").glob("*-[ab]"), key=lambda p: (int(p.name.split("-")[0]) if p.name.split("-")[0].isdigit() else 0, p.name))
    ims = [(d.name, sorted(d.glob("*.png"))) for d in ds]; ims = [(n, p[-1]) for n, p in ims if p]
    cols, c = 4, 360
else:
    ims = [(p.stem, p) for p in sorted((W / "posters").glob("*.png"))]; cols, c = 5, 400
rows = (len(ims) + cols - 1) // cols; ch = c if mode == "doodles" else int(c * 1.5)
s = Image.new("RGB", (cols * c, rows * (ch + 40)), "white"); d = ImageDraw.Draw(s)
for i, (n, p) in enumerate(ims):
    im = Image.open(p).convert("RGB"); im.thumbnail((c - 12, ch - 12))
    x, y = (i % cols) * c, (i // cols) * (ch + 40); s.paste(im, (x + 6, y + 6)); d.text((x + 8, y + ch + 4), n, font=f, fill="red")
out = W / f"sheet-{mode}.jpg"; s.save(out, quality=85); print(out)
