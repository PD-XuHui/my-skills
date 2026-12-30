# -*- coding: utf-8 -*-
"""11 条链接 · 机制图批量（800×800）

规格来源：`零外_11条链接文案_20261211.md`（运营 2026-12-11 确认，不再做点位差调整）
素材：面膜盒抠图 / 洁面软管抠图 / 合成单片袋（_sachet_mask.png） / 山野背景 5 张

用法：python render_11.py      全部
      python render_11.py M3 C2 只出指定
"""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(BASE)
S = 800
SERIF = "C:/Windows/Fonts/NotoSerifSC-VF.ttf"
SANS = "C:/Windows/Fonts/NotoSansSC-VF.ttf"

BOX = os.path.join(WS, "零外主图_v6", "_cutout_面膜.png")
TUBE = os.path.join(WS, "零外_洁面_创意图_20261117", "_assets", "洁面_抠图_修边.png")
SACHET = os.path.join(BASE, "_sachet_mask.png")
BG = os.path.join(WS, "零外_面膜_主图背景_山野_20261207")

BAND_Y0, BAND_Y1 = 106, 156
PANEL_Y0, PANEL_Y1 = 490, 792
PANEL_X0, PANEL_X1 = 60, 704
PANEL = (24, 42, 36, 240)
BAND = (28, 46, 40, 205)
WHITE = (255, 255, 255)

MASK_T = "零外 LINGWAI 舒缓保湿面膜"
CL_T = "零外 LINGWAI 舒润氨基酸清透洁面乳"


def font(path, size, weight="Black"):
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def fit_font(d, text, path, max_w, start=26, floor=12, weight="Bold"):
    size = start
    while size > floor:
        f = font(path, size, weight)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 1
    return font(path, floor, weight)


def tracked(d, cx, y, text, f, fill, tracking=2):
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=fill)
        x += w + tracking


def load_cut(path, h):
    im = Image.open(path).convert("RGBA")
    bbox = im.split()[3].point(lambda a: 255 if a > 8 else 0).getbbox()
    if bbox:
        im = im.crop(bbox)
    sc = h / im.height
    return im.resize((int(im.width * sc), h), Image.LANCZOS)


def drop(img, cut, cx, bottom, alpha=150):
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    w = cut.width
    d.ellipse([cx - w * 0.55, bottom - 16, cx + w * 0.55, bottom + 12], fill=(12, 24, 18, alpha))
    d.ellipse([cx - w * 0.85, bottom - 34, cx + w * 0.85, bottom + 26], fill=(12, 24, 18, 50))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(sh)
    img.alpha_composite(cut, (int(cx - w / 2), int(bottom - cut.height)))


def price_text(d, x, y, price, size=48):
    f_big = font(SANS, size, "Black")
    if "." in price:
        big, small = price.split(".")
        d.text((x, y), big, font=f_big, fill=WHITE + (255,))
        xw = d.textlength(big, font=f_big)
        d.text((x + xw + 2, y + 14), "." + small, font=font(SANS, int(size * 0.52), "Black"), fill=WHITE + (255,))
    else:
        d.text((x, y), price, font=f_big, fill=WHITE + (255,))


def panel(d, it):
    d.rectangle([PANEL_X0, PANEL_Y0, PANEL_X1, PANEL_Y1], fill=PANEL)
    f_l1 = fit_font(d, it["l1"], SANS, 560, start=33, floor=22, weight="Black")
    d.text((96, PANEL_Y0 + 24), it["l1"], font=f_l1, fill=WHITE + (255,))
    d.text((96, PANEL_Y0 + 70), it["l2"], font=f_l1, fill=WHITE + (255,))
    d.text((96, PANEL_Y0 + 124), it["spec"], font=font(SANS, 15, "Regular"), fill=(226, 236, 230, 255))
    d.text((96, PANEL_Y0 + 152), "零售价 ¥" + it["retail"], font=font(SANS, 15, "Medium"), fill=(206, 220, 212, 255))

    f_lab = font(SANS, 19, "Medium")
    d.text((100, PANEL_Y0 + 188), "活动价", font=f_lab, fill=(226, 236, 230, 255))
    x = 100 + d.textlength("活动价", font=f_lab) + 10
    d.text((x, PANEL_Y0 + 172), "¥", font=font(SANS, 26, "Black"), fill=WHITE + (255,))
    x += d.textlength("¥", font=font(SANS, 26, "Black")) + 3
    price_text(d, x, PANEL_Y0 + 158, it["price"])

    d.line([(80, PANEL_Y0 + 166), (80, PANEL_Y0 + 246)], fill=(255, 255, 255, 120), width=2)
    d.line([(96, PANEL_Y0 + 256), (668, PANEL_Y0 + 256)], fill=(255, 255, 255, 90), width=1)
    f_m = fit_font(d, it["mech"], SANS, 572, start=18, floor=13, weight="Black")
    d.text((96, PANEL_Y0 + 270), it["mech"], font=f_m, fill=WHITE + (255,))


def compose(it, out):
    bg = Image.open(os.path.join(BG, it["bg"])).convert("RGBA").resize((S, S), Image.LANCZOS)
    sc = Image.new("L", (1, 190))
    for y in range(190):
        sc.putpixel((0, y), int(165 * (1 - y / 190) ** 0.8))
    bg.paste(Image.new("RGB", (S, 190), (10, 24, 18)), (0, 0), sc.resize((S, 190)))

    d = ImageDraw.Draw(bg, "RGBA")
    tracked(d, S / 2, 18, "零外", font(SERIF, 38, "Bold"), (248, 252, 248, 255), tracking=6)
    tracked(d, S / 2, 62, "LINGWAI", font(SERIF, 10, "Regular"), (236, 244, 238, 240), tracking=4)

    d.rectangle([0, BAND_Y0, S, BAND_Y1], fill=BAND)
    f_t = fit_font(d, it["title"], SERIF, S - 72, start=26, floor=15)
    d.text((S / 2, (BAND_Y0 + BAND_Y1) / 2 + 1), it["title"], font=f_t, fill=WHITE + (255,), anchor="mm")

    kinds = {"box": BOX, "tube": TUBE, "sachet": SACHET}
    for p in it["items"]:
        cut = load_cut(kinds[p["k"]], p["h"])
        drop(bg, cut, p["cx"], p["bottom"], p.get("alpha", 150))

    d = ImageDraw.Draw(bg, "RGBA")
    panel(d, it)
    bg.convert("RGB").save(out, quality=95)
    print("ok", out)


B = dict(k="box")
T = dict(k="tube")
SA = dict(k="sachet")

SPECS = {
    # ── 面膜 5 条
    "M1": dict(key="M1", title=MASK_T, retail="13.9", price="7.9",
               spec="零外舒缓保湿面膜 28ml × 2 片",
               l1="两片先试 舒服再囤", l2="干燥起皮 敷上清润",
               mech="体验装｜2 片面膜 7.9 元包邮",
               bg="山野背景_01_2048x2048.jpg",
               items=[dict(SA, h=210, cx=330, bottom=494), dict(SA, h=230, cx=430, bottom=500)]),
    "M2": dict(key="M2", title=MASK_T, retail="79", price="35.9",
               spec="零外舒缓保湿面膜 28ml×10片 + 加赠 3 片 + 试用 2 片",
               l1="补水保湿 舒缓润护", l2="清润贴肤 换季维稳",
               mech="加赠装｜买 1 盒加赠 3 片 免费试用 2 片 到手 15 片",
               bg="山野背景_04_2048x2048.jpg",
               items=[dict(SA, h=148, cx=236, bottom=474, alpha=110),
                      dict(SA, h=148, cx=312, bottom=470, alpha=115),
                      dict(B, h=286, cx=512, bottom=484),
                      dict(SA, h=154, cx=196, bottom=502),
                      dict(SA, h=156, cx=272, bottom=504),
                      dict(SA, h=154, cx=348, bottom=502)]),
    "M3": dict(key="M3", title=MASK_T, retail="239", price="69.9",
               spec="零外舒缓保湿面膜 28ml×10片 × 3 盒",
               l1="一周三敷 敷够一季", l2="三十片装 换季常备",
               mech="囤货装｜买 2 送 1 到手 3 盒面膜 共 30 片",
               bg="山野背景_02_2048x2048.jpg",
               items=[dict(B, h=258, cx=332, bottom=466, alpha=90),
                      dict(B, h=286, cx=420, bottom=478, alpha=120),
                      dict(B, h=304, cx=508, bottom=486)]),
    "M4": dict(key="M4", title=MASK_T, retail="79", price="29.9",
               spec="零外舒缓保湿面膜 28ml×10片 + 试用 2 片",
               l1="起皮紧绷 敷完清润", l2="服帖不闷 揭下不粘",
               mech="入门装｜买 1 盒 免费试用 2 片 到手 12 片",
               bg="山野背景_05_2048x2048.jpg",
               items=[dict(B, h=292, cx=430, bottom=484),
                      dict(SA, h=156, cx=306, bottom=498, alpha=130),
                      dict(SA, h=162, cx=560, bottom=500)]),
    "M5": dict(key="M5", title=MASK_T, retail="249", price="69.9",
               spec="零外舒缓保湿面膜 28ml×10片 × 3 盒 + 试用 2 片",
               l1="三盒管季 慢慢敷够", l2="换季囤货 一次配齐",
               mech="直播好价｜免费试用 2 片 到手共 32 片",
               bg="山野背景_03_2048x2048.jpg",
               items=[dict(B, h=240, cx=320, bottom=462, alpha=90),
                      dict(B, h=264, cx=400, bottom=474, alpha=120),
                      dict(B, h=280, cx=478, bottom=482),
                      dict(SA, h=146, cx=600, bottom=496, alpha=130),
                      dict(SA, h=152, cx=650, bottom=500)]),

    # ── 洁面 6 条
    "C1": dict(key="C1", title=CL_T, retail="89.9", price="29.9",
               spec="零外舒润氨基酸清透洁面乳 100g + 面膜 1 片",
               l1="洗完脸不紧绷", l2="泡沫绵密好冲洗",
               mech="入门装｜买 1 支 赠零外舒缓保湿面膜 1 片",
               bg="山野背景_04_2048x2048.jpg",
               items=[dict(T, h=320, cx=400, bottom=486),
                      dict(SA, h=150, cx=540, bottom=492, alpha=140)]),
    "C2": dict(key="C2", title=CL_T, retail="179", price="49",
               spec="零外舒润氨基酸清透洁面乳 100g × 2",
               l1="氨基酸复配植萃", l2="温和净透不紧绷",
               mech="买一送一｜赠零外舒润氨基酸洁面乳 1 支",
               bg="山野背景_03_2048x2048.jpg",
               items=[dict(T, h=300, cx=352, bottom=482, alpha=120),
                      dict(T, h=326, cx=432, bottom=486)]),
    "C3": dict(key="C3", title=CL_T, retail="179", price="49",
               spec="零外舒润氨基酸清透洁面乳 100g + 面膜 1 盒 10 片",
               l1="洗得干净 敷得水润", l2="一套配齐 早晚都够",
               mech="组合装｜买 1 支 赠零外舒缓保湿面膜 1 盒",
               bg="山野背景_05_2048x2048.jpg",
               items=[dict(T, h=312, cx=368, bottom=486),
                      dict(B, h=250, cx=518, bottom=482)]),
    "C4": dict(key="C4", title=CL_T, retail="89.9", price="29.9",
               spec="零外舒润氨基酸清透洁面乳 100g + 试用 2 片",
               l1="早晚一支 洗净不绷", l2="顺带两片 面膜试试",
               mech="入门装｜买 1 支 赠零外舒缓保湿面膜 2 片",
               bg="山野背景_01_2048x2048.jpg",
               items=[dict(T, h=316, cx=390, bottom=486),
                      dict(SA, h=148, cx=516, bottom=494, alpha=130),
                      dict(SA, h=154, cx=566, bottom=498)]),
    "C5": dict(key="C5", title=CL_T, retail="179", price="49",
               spec="零外舒润氨基酸清透洁面乳 100g × 2 + 试用 2 片",
               l1="两支用久 家里常备", l2="洗敷一起 换季不慌",
               mech="买一送一｜再赠面膜 2 片试用 到手 2 支+2 片",
               bg="山野背景_02_2048x2048.jpg",
               items=[dict(T, h=286, cx=318, bottom=480, alpha=120),
                      dict(T, h=310, cx=392, bottom=486),
                      dict(SA, h=146, cx=520, bottom=494, alpha=130),
                      dict(SA, h=152, cx=568, bottom=498)]),
    "C6": dict(key="C6", title=CL_T, retail="179", price="49",
               spec="零外舒润氨基酸清透洁面乳 100g + 面膜 1 盒 + 试用 2 片",
               l1="一支一盒 洗敷配齐", l2="再送两片 先试后囤",
               mech="组合装｜买 1 支 赠面膜 1 盒 再赠 2 片试用 到手 13 件",
               bg="山野背景_03_2048x2048.jpg",
               items=[dict(B, h=236, cx=470, bottom=470, alpha=130),
                      dict(T, h=296, cx=340, bottom=486),
                      dict(SA, h=140, cx=560, bottom=492, alpha=130),
                      dict(SA, h=146, cx=608, bottom=496)]),
}


def main():
    keys = [a for a in sys.argv[1:] if a in SPECS] or list(SPECS)
    for k in keys:
        compose(SPECS[k], os.path.join(BASE, f"{k}_机制图_800.jpg"))

    made = [k for k in SPECS if os.path.exists(os.path.join(BASE, f"{k}_机制图_800.jpg"))]
    if len(made) >= 11:
        tw, gap, cols = 520, 14, 4
        rows = (len(made) + cols - 1) // cols
        board = Image.new("RGB", (tw * cols + gap * (cols + 1), tw * rows + gap * (rows + 1)), (238, 240, 238))
        for i, k in enumerate(made):
            t = Image.open(os.path.join(BASE, f"{k}_机制图_800.jpg")).resize((tw, tw), Image.LANCZOS)
            board.paste(t, (gap + (i % cols) * (tw + gap), gap + (i // cols) * (tw + gap)))
        bp = os.path.join(BASE, "_十一条拼版.jpg")
        board.save(bp, quality=90)
        print("board", bp, board.size)


if __name__ == "__main__":
    main()
