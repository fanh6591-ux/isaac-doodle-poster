#!/usr/bin/env python3
"""把 pages.py 的文字 + doodles/ 插画排成极简海报（2160×3240）。
用法：python3 render.py 工作目录/pages.py [页名前缀...]   插画读 工作目录/doodles/N-a|b/*.png，输出 工作目录/posters/"""
import glob, os, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import importlib.util
_pf = Path(sys.argv[1]).resolve(); _sp = importlib.util.spec_from_file_location('pages', _pf)
_m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m); PAGES = _m.PAGES

HERE = _pf.parent
S = 2                      # 2 倍渲染，输出 2160×3240
W, H = 1080 * S, 1620 * S
M = 92 * S                 # 左右边距
TOP, BOTTOM = 96 * S, 130 * S
HIRA = "/System/Library/Fonts/Hiragino Sans GB.ttc"
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
PICK = getattr(_m, "PICK", {})                  # 插画选哪一版：{"1": "a"}，默认 a；"1b" 这种写法直接指定
NOPUNCT_START = set("，。、；：？！）」』》”’…—·,.;:?!)")

def font(size, bold=False):
    return ImageFont.truetype(HIRA, int(size * S), index=2 if bold else 0)

def segs(text):
    out, bold = [], False
    for part in re.split(r"(\*\*)", text):
        if part == "**": bold = not bold
        elif part: out.append((part, bold))
    return out

def wrap(text, size, width):
    """返回行列表，每行是 [(字, bold)]；支持 \n 和 **加粗**（可跨行）；英文/数字连写不拆开。"""
    lines, line, w = [], [], 0
    toks = []
    for s, b in segs(text):
        for m in re.finditer(r"\n|[A-Za-z0-9.:/_\-]+|.", s):
            toks.append((m.group(), b))
    for tk, b in toks:
        if tk == "\n":
            lines.append(line); line, w = [], 0; continue
        f = font(size, b); cw = f.getlength(tk)
        if w + cw > width and line:
            if tk in NOPUNCT_START:
                line += [(c, b) for c in tk]; lines.append(line); line, w = [], 0; continue
            if tk == " ": lines.append(line); line, w = [], 0; continue
            lines.append(line); line, w = [], 0
        line += [(c, b) for c in tk]; w += cw
    lines.append(line)
    return lines

def draw_lines(d, lines, x, y, size, lh, color=0):
    for ln in lines:
        cx = x
        for c, b in ln:
            f = font(size, b); d.text((cx, y), c, font=f, fill=color); cx += f.getlength(c)
        y += lh
    return y

def doodle(ref):
    ref = str(ref); n, v = (ref[:-1], ref[-1]) if ref[-1] in "ab" else (ref, PICK.get(ref, "a"))
    p = sorted(glob.glob(str(HERE / f"doodles/{n}-{v}/*.png")))
    if not p: return None
    im = Image.open(p[-1]).convert("L")
    im = im.point(lambda x: 255 if x > 225 else (0 if x < 60 else x))
    bbox = Image.eval(im, lambda x: 255 - x).getbbox()     # 裁掉四周空白
    return im.crop(bbox).convert("RGB") if bbox else im.convert("RGB")

def layout(blocks, k, img_k):
    """k=字号缩放，img_k=插画高度缩放。返回 [(block, height)]。"""
    tw = W - 2 * M; out = []
    for b in blocks:
        t = b[0]
        if t == "tag": h = 54 * S
        elif t == "h1": h = len(wrap(b[1], 74 * k, tw)) * int(74 * k * 1.28 * S)
        elif t == "hero": h = len(b[1].split("\n")) * int(118 * S * 1.2)
        elif t == "h2": h = int(36 * k * 1.5 * S)
        elif t in ("p",): h = len(wrap(b[1], 30 * k, tw)) * int(30 * k * 1.7 * S)
        elif t in ("num", "dot"): h = len(wrap(b[1], 30 * k, tw - 58 * S)) * int(30 * k * 1.62 * S)
        elif t == "box": h = len(wrap(b[1], 30 * k, tw - 76 * S)) * int(30 * k * 1.66 * S) + 60 * S
        elif t == "card": h = int(34 * k * 1.6 * S) + len(wrap(b[2], 28 * k, tw - 76 * S)) * int(28 * k * 1.62 * S) + 56 * S
        elif t == "sched": h = len(b[1]) * int(132 * k * S)
        elif t == "big": h = len(wrap(b[1], 42 * k, tw)) * int(42 * k * 1.35 * S)
        elif t == "gap": h = b[1] * S
        elif t == "img": h = int(b[2] * img_k * S)
        out.append((b, h))
    return out

GAP = 26  # 块之间的基础间距

def render(name, blocks, idx, total):
    usable = H - TOP - BOTTOM
    for k, img_k in [(1, 1), (1, .88), (1, .76), (.96, .7), (.93, .64), (.9, .58), (.87, .52), (.84, .48)]:
        lay = layout(blocks, k, img_k)
        need = sum(h for _, h in lay) + GAP * S * (len(lay) - 1)
        if need <= usable: break
    if img_k == 1:                      # 页面不挤时插画最多放大到 1.15 倍（原来 1.3 会盖掉“字多的页插画放小”的意图）
        for ik in (1.15, 1.08):
            lay2 = layout(blocks, k, ik); need2 = sum(h for _, h in lay2) + GAP * S * (len(lay2) - 1)
            if need2 <= usable: lay, need, img_k = lay2, need2, ik; break
    extra = max(0, usable - need)
    gap = GAP * S + min(extra / max(1, len(lay) - 1), 16 * S)        # 多余空间适度均分，不撑满
    y = TOP + max(0, (usable - need - (gap - GAP * S) * (len(lay) - 1)) / 2)
    img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img); tw = W - 2 * M
    num = 0
    for b, h in lay:
        t = b[0]
        if t == "tag":
            f = font(24, True); w = f.getlength(b[1]) + 44 * S
            d.rounded_rectangle((M, y, M + w, y + 46 * S), radius=23 * S, fill=0)
            d.text((M + 22 * S, y + 9 * S), b[1], font=f, fill="white")
        elif t == "hero":
            for ln in b[1].split("\n"):
                if font(118, True).getlength(ln) > tw: WARN.append(f"{name}: hero 这一行太长会出界：{ln}（一行最多约 7 个汉字）")
            draw_lines(d, [[(c, True) for c in ln] for ln in b[1].split("\n")], M, y, 118, int(118 * S * 1.2))
        elif t == "h1":
            for ln in b[1].split("\n"):
                if font(74 * k, True).getlength(ln) > tw: WARN.append(f"{name}: h1 这一行太长被自动折行：{ln}（一行最多约 11 个汉字，手动加 \\n）")
            draw_lines(d, [[(c, True) for c in ln] for ln in b[1].split("\n")] if all(font(74 * k, True).getlength(l) <= tw for l in b[1].split("\n")) else wrap("**" + b[1] + "**", 74 * k, tw), M, y, 74 * k, int(74 * k * 1.28 * S))
        elif t == "h2":
            s = 36 * k; d.rectangle((M, y + 14 * S, M + 12 * S, y + 14 * S + s * S * .7), fill=0)
            d.text((M + 26 * S, y), b[1], font=font(s, True), fill=0)
        elif t == "p":
            draw_lines(d, wrap(b[1], 30 * k, tw), M, y, 30 * k, int(30 * k * 1.7 * S))
        elif t == "num":
            num += 1; s = 30 * k; r = 19 * S; cy = y + s * S * .62
            d.ellipse((M, cy - r, M + 2 * r, cy + r), fill=0)
            f = ImageFont.truetype(AVENIR, int(22 * S), index=0); tx = str(num)
            d.text((M + r - f.getlength(tx) / 2, cy - 15 * S), tx, font=f, fill="white")
            draw_lines(d, wrap(b[1], s, tw - 58 * S), M + 58 * S, y, s, int(s * 1.62 * S))
        elif t == "dot":
            s = 30 * k; cy = y + s * S * .64; r = 8 * S
            d.ellipse((M + 8 * S, cy - r, M + 8 * S + 2 * r, cy + r), fill=0)
            draw_lines(d, wrap(b[1], s, tw - 58 * S), M + 58 * S, y, s, int(s * 1.62 * S))
        elif t == "box":
            d.rounded_rectangle((M, y, W - M, y + h), radius=22 * S, outline=0, width=5 * S)
            draw_lines(d, wrap(b[1], 30 * k, tw - 76 * S), M + 38 * S, y + 30 * S, 30 * k, int(30 * k * 1.66 * S))
        elif t == "card":
            d.rounded_rectangle((M, y, W - M, y + h), radius=22 * S, outline=0, width=4 * S)
            hh = int(34 * k * 1.6 * S)
            d.rectangle((M + 38 * S, y + 30 * S, M + 38 * S + 10 * S, y + 30 * S + hh - 14 * S), fill=0)
            d.text((M + 60 * S, y + 28 * S), b[1], font=font(34 * k, True), fill=0)
            draw_lines(d, wrap(b[2], 28 * k, tw - 76 * S), M + 38 * S, y + 28 * S + hh, 28 * k, int(28 * k * 1.62 * S))
        elif t == "sched":
            rh = int(132 * k * S); fb = ImageFont.truetype(AVENIR, int(28 * k * S), index=0)
            for i, (day, title, sub) in enumerate(b[1]):
                ry = y + i * rh
                d.line((M, ry, W - M, ry), fill=0, width=(5 if i == 0 else 2) * S)
                pw = 132 * k * S; py = ry + rh / 2 - 27 * k * S
                d.rounded_rectangle((M, py, M + pw, py + 54 * k * S), radius=27 * k * S, fill=0)
                d.text((M + (pw - fb.getlength(day)) / 2, py + 9 * k * S), day, font=fb, fill="white")
                tx = M + pw + 34 * S
                d.text((tx, ry + 22 * k * S), title, font=font(36 * k, True), fill=0)
                d.text((tx, ry + 76 * k * S), sub, font=font(27 * k), fill=(70, 70, 70))
            d.line((M, y + len(b[1]) * rh, W - M, y + len(b[1]) * rh), fill=0, width=5 * S)
        elif t == "big":
            draw_lines(d, wrap("**" + b[1] + "**", 42 * k, tw), M, y, 42 * k, int(42 * k * 1.35 * S))
        elif t == "img":
            im = doodle(b[1])
            if im:
                sc = min(h / im.height, tw / im.width); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
                img.paste(im, (int((W - im.width) / 2), int(y + (h - im.height) / 2)))
            else:
                WARN.append(f"{name}: 缺插画 {b[1]}（doodles/ 里没有对应的 png）")
                d.rectangle((M, y, W - M, y + h), outline=0, width=3 * S)
        if os.environ.get("ANATOMY") and t != "gap":       # 画参考图用：在右边标出块类型
            fa = font(22, True); lab = t if t != "img" else f"img {b[1]}"; lw = fa.getlength(lab) + 20 * S
            d.rectangle((W - lw - 8 * S, y, W - 8 * S, y + 36 * S), fill=(220, 0, 0)); d.text((W - lw + 2 * S, y + 4 * S), lab, font=fa, fill="white")
        y += h + gap
    f = ImageFont.truetype(AVENIR, int(26 * S), index=5); ft = getattr(_m, "FOOTER", "isaac. · From Ideas to Action")
    d.text(((W - f.getlength(ft)) / 2, H - 82 * S), ft, font=f, fill=0)
    out = HERE / "posters"; out.mkdir(exist_ok=True)
    p = out / f"{name}.png"; img.save(p); return p, k, img_k

WARN = []

if __name__ == "__main__":
    want = sys.argv[2:]
    od = HERE / "posters"; od.mkdir(exist_ok=True)
    if not want:                         # 全量重排时，把不在 PAGES 里的旧海报挪进 posters/_old/，免得混进交付
        keep = {n for n, _ in PAGES}
        for p in od.glob("*.png"):
            if p.stem not in keep: (od / "_old").mkdir(exist_ok=True); p.rename(od / "_old" / p.name); print("挪走旧海报:", p.name)
    for i, (name, blocks) in enumerate(PAGES, 1):
        if want and not any(name.startswith(w) for w in want): continue
        p, k, ik = render(name, blocks, i, len(PAGES))
        print(p.name, f"字号×{k} 插画×{ik}" + ("   ← 太挤，删字或拆页" if k < .9 else ""))
    for w in WARN: print("⚠", w)
    sys.exit(1 if WARN else 0)
