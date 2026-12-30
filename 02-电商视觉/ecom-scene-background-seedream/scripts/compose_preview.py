# -*- coding: utf-8 -*-
"""把山野背景 + 产品 + 标题拼成"同款主图"预览（1200×1200）

用途：验证背景能不能承接产品与文字；不是最终成品，标题文案沿用运营给的参考版。
产物：预览_01..05.jpg、_预览板.jpg

用法：python compose_preview.py
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(BASE)
CUT = os.path.join(WS, "零外主图_v6", "_cutout_面膜.png")
SERIF = "C:/Windows/Fonts/NotoSerifSC-VF.ttf"
SANS = "C:/Windows/Fonts/NotoSansSC-VF.ttf"

S = 1200
INK = (26, 46, 40)
INK_LIGHT = (245, 248, 244)


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


def tracked(d, xy, text, f, fill, tracking=0, anchor_center=True):
    """带字距的居中文本。"""
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = (S - total) / 2 if anchor_center else xy[0]
    y = xy[1]
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=fill)
        x += w + tracking
    return total


def top_luma(bg, y0=0, y1=260):
    a = np.asarray(bg.crop((0, y0, S, y1)).convert("L"), dtype=np.float32)
    return a.mean()


def compose(bg_path, out_path, headline=("零外 LINGWAI", 96), sub="山野间的舒缓保湿",
            spec="28ml × 10 片", prod_h=560, prod_y=1152):
    bg = Image.open(bg_path).convert("RGB").resize((S, S), Image.LANCZOS)

    # 顶部若偏亮，自动加一层极淡压暗，保证字压得住
    if top_luma(bg) > 200:
        scrim = Image.new("L", (1, 420))
        for y in range(420):
            scrim.putpixel((0, y), int(46 * (1 - y / 420)))
        scrim = scrim.resize((S, 420))
        bg.paste(Image.new("RGB", (S, 420), (10, 26, 20)), (0, 0), scrim)

    light = top_luma(bg) < 135
    ink = INK_LIGHT if light else INK

    # 产品
    prod = Image.open(CUT).convert("RGBA")
    sc = prod_h / prod.height
    pw, ph = int(prod.width * sc), prod_h
    prod = prod.resize((pw, ph), Image.LANCZOS)
    cx, cy = S // 2, prod_y

    # 落地阴影：贴地的一层接触阴影 + 一层扩散阴影（盒子才不像浮着）
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.ellipse([cx - pw * 0.52, cy - 16, cx + pw * 0.52, cy + 14], fill=(14, 26, 20, 150))
    ds.ellipse([cx - pw * 0.78, cy - 40, cx + pw * 0.78, cy + 34], fill=(18, 30, 24, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    bg.paste(sh, (0, 0), sh)

    bg.paste(prod, (cx - pw // 2, cy - ph), prod)

    d = ImageDraw.Draw(bg)
    # 主标
    f1 = font(SERIF, headline[1], "Bold")
    tracked(d, (0, 74), headline[0], f1, ink, tracking=8)
    # 副标
    f2 = font(SERIF, 42, "Regular")
    tracked(d, (0, 196), sub, f2, ink, tracking=7)

    # 规格角标（右下，小字）
    f3 = font(SANS, 24, "Medium")
    tw = d.textlength(spec, font=f3)
    d.text((S - 56 - tw, S - 74), spec, font=f3, fill=ink)

    bg.save(out_path, quality=94)
    return out_path


def main():
    items = sorted(f for f in os.listdir(BASE) if f.startswith("山野背景_") and f.endswith(".jpg"))
    made = []
    for i, f in enumerate(items, 1):
        out = os.path.join(BASE, f"预览_{i:02d}.jpg")
        compose(os.path.join(BASE, f), out)
        made.append(out)
        print("ok", out)

    if made:
        tw = 560
        cols, rows = 3, (len(made) + 2) // 3
        board = Image.new("RGB", (cols * tw + 20 * (cols + 1), rows * tw + 20 * (rows + 1)), (240, 242, 240))
        for i, p in enumerate(made):
            t = Image.open(p).resize((tw, tw), Image.LANCZOS)
            x = 20 + (i % cols) * (tw + 20)
            y = 20 + (i // cols) * (tw + 20)
            board.paste(t, (x, y))
        bp = os.path.join(BASE, "_预览板.jpg")
        board.save(bp, quality=92)
        print("board", bp, board.size)


if __name__ == "__main__":
    main()
