# -*- coding: utf-8 -*-
"""零外 · 面膜成分展示板（750×1000）

版式参考：左侧一块递进图形（含量排位），右侧「名称 + 竖线 + 短句」分组，
顶部一句铺垫 + 两行结论。配色全部走零外色卡 Z01–Z05。

合规改写（原稿里的词不能上）：
  "灭火双组合"      → 舒缓组合（药用隐喻，通用规则禁用）
  "安抚泛红/减轻刺感" → 舒缓干燥带来的不适（备案功效只有保湿、舒缓）
  "修护"            → 呵护/保湿（医疗暗示 §4.5.6）
  "黄金舒缓搭档"     → 舒缓搭档（绝对化）
  泛醇 B5 单独成组   → 归到微量成分脚注（不是亮点成分）

用法：python render_ingredient_board.py
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
W, H = 750, 1024

NOTO = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
Z01 = (31, 36, 33)      # 墨
Z02 = (201, 217, 205)   # 品牌绿
Z03 = (235, 242, 237)   # 雾绿
Z04 = (84, 114, 106)    # 深豆绿
Z05 = (189, 210, 198)   # 水波绿
GREY = (106, 120, 112)
WHITE = (255, 255, 255)

GROUPS = [
    dict(role="基底", name="库拉索芦荟叶水", tag="第 1 位",
         desc=["整支配方的基底", "肤感清透，不厚重不黏腻"]),
    dict(role="保湿", name="甘油 ＋ 1,2-己二醇", tag="第 2 / 4 位",
         desc=["甘油抓水保湿", "1,2-己二醇兼作防腐辅助"]),
    dict(role="舒缓", name="积雪草 ＋ 马齿苋", tag="第 7 / 8 位",
         desc=["经典的舒缓组合", "缓解干燥带来的不适感"]),
    dict(role="质地", name="卡波姆", tag="第 6 位",
         desc=["调出挂得住的质地", "精华挂在膜布上，敷着不滴"]),
]


def font(size, weight="Black"):
    f = ImageFont.truetype(NOTO, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def wrap(d, s, size, weight, max_w):
    f = font(size, weight)
    lines, cur = [], ""
    no_head = "，。、；：）】…"
    for ch in s:
        if d.textlength(cur + ch, font=f) <= max_w:
            cur += ch
            continue
        if ch in no_head and cur:
            lines.append(cur + ch)
            cur = ""
            continue
        lines.append(cur)
        cur = ch
    if cur:
        lines.append(cur)
    return lines


def make_bg():
    top, bot = np.array([252, 253, 251]), np.array([226, 238, 231])
    t = np.linspace(0, 1, H)[:, None, None]
    img = Image.fromarray(np.repeat(top * (1 - t) + bot * t, W, axis=1).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    cx, cy = int(W * 0.86), int(H * 0.88)
    for i, r in enumerate(range(200, 900, 90)):
        shade = 6 + (i % 3) * 5
        col = tuple(max(0, 234 - shade) for _ in range(3))
        d.ellipse([cx - r, cy - int(r * 0.9), cx + r, cy + int(r * 0.9)],
                  outline=(col[0], col[1] + 5, col[2] + 2), width=2)
    return img.convert("RGBA")


def parallelogram(d, x, y, w, h, skew, fill):
    d.polygon([(x + skew, y), (x + w + skew, y), (x + w, y + h), (x, y + h)], fill=fill)


def main():
    img = make_bg()
    d = ImageDraw.Draw(img, "RGBA")

    # ── 头部：眉标 + 铺垫句 + 两行结论
    d.rectangle([40, 44, 66, 54], fill=Z04 + (255,))
    d.text((80, 36), "成分拆解", font=font(20, "Medium"), fill=Z04 + (255,))

    d.text((40, 84), "成分表按含量降序排列，排位就是含量", font=font(21, "Regular"), fill=GREY + (255,))

    d.text((40, 126), "前八位成分", font=font(58, "Black"), fill=Z01 + (255,))
    d.text((40, 196), "撑起这支面膜", font=font(58, "Black"), fill=Z01 + (255,))
    d.text((40, 274), "保湿 · 舒缓（备案功效）", font=font(19, "Medium"), fill=Z04 + (240,))

    # ── 左侧：四段递进图形（宽度递减＝含量递减）
    gx, gy = 40, 330
    widths = [200, 168, 138, 112]
    colors = [Z04, (108, 136, 126), (144, 174, 162), (163, 190, 178)]
    seg_h, seg_gap = 142, 12
    for i, (w, col) in enumerate(zip(widths, colors)):
        y = gy + i * (seg_h + seg_gap)
        parallelogram(d, gx, y, w, seg_h, 14, col + (255,))
        d.text((gx + 22, y + seg_h / 2 - 14), GROUPS[i]["role"], font=font(22, "Black"), fill=WHITE + (250,))
        num = f"0{i + 1}"
        nw = d.textlength(num, font=font(15, "Black"))
        d.text((gx + w - nw + 2, y + 14), num, font=font(15, "Black"), fill=WHITE + (150,))

    # ── 右侧：四组「名称 + 竖线 + 短句」
    tx0, line_x = 280, 468
    for i, g in enumerate(GROUPS):
        y = gy + i * (seg_h + seg_gap)
        # 名称：按 ＋ 断行，第一行成分，第二行带 ＋
        parts = g["name"].split("＋")
        if len(parts) == 2:
            name_lines = [parts[0].strip(), "＋ " + parts[1].strip()]
        else:
            name_lines = [g["name"]]
        ny = y + 26
        for ln in name_lines[:2]:
            for sub in wrap(d, ln, 19, "Black", line_x - tx0 - 12)[:1]:
                d.text((tx0, ny), sub, font=font(19, "Black"), fill=Z01 + (255,))
            ny += 26
        d.text((tx0, ny + 6), g["tag"], font=font(13, "Medium"), fill=(142, 156, 148, 255))

        # 竖线
        d.line([(line_x, y + 24), (line_x, y + seg_h - 24)], fill=Z05 + (255,), width=2)

        # 短句
        yy = y + 28
        for txt in g["desc"]:
            for ln in wrap(d, txt, 16, "Regular", W - 40 - line_x - 16):
                d.text((line_x + 16, yy), ln, font=font(16, "Regular"), fill=(78, 92, 84, 255))
                yy += 23
            yy += 2

    # ── 脚注
    fy = gy + 4 * (seg_h + seg_gap) + 22
    d.line([40, fy, W - 40, fy], fill=Z05 + (220,), width=1)
    note = "微量成分：泛醇、精氨酸、甘草酸二钾、羧甲基脱乙酰壳多糖、白花春黄菊花油、雪松木油等"
    for ln in wrap(d, note, 13, "Regular", W - 80):
        d.text((40, fy + 14), ln, font=font(13, "Regular"), fill=(124, 138, 130, 255))
        fy += 19
    d.text((40, fy + 14), "零外 舒缓保湿面膜 · 粤G妆网备字2026255966 · 图只讲配方事实，不作功效承诺",
           font=font(12, "Regular"), fill=(140, 152, 144, 255))

    out = os.path.join(BASE, "成分展示板_面膜_750.png")
    img.convert("RGB").save(out)
    print("ok", out, img.size)


if __name__ == "__main__":
    main()
