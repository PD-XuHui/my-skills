# -*- coding: utf-8 -*-
"""零外洁面详情页 · 骨架渲染 v1

目的：把《分屏脚本》变成看得见的东西——验证 12 屏的节奏、信息层级、留白，
不追求画面完成度。缺素材的图位画成虚线框并标注「素材待补」。

用法：
  python render_detail.py            出全组 + 长条拼图
  python render_detail.py 05         只出第 5 屏

产物：
  骨架_分屏/01_首屏.png ... 12_收尾.png
  零外_洁面详情页_骨架_750.png      （12 屏竖拼，便于整体读）
  _spec/洁面详情页_12屏.json        （机读版，含每屏文案与素材状态）
"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(BASE)
W = 750

NOTO = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
Z01 = (31, 36, 33)        # 墨
Z02 = (201, 217, 205)     # 品牌绿
Z03 = (235, 242, 237)     # 雾绿
Z04 = (84, 114, 106)      # 深豆绿
Z05 = (189, 210, 198)     # 水波绿
RED = (232, 80, 58)       # 醒红（只给机制数字）
WHITE = (255, 255, 255)
GREY = (150, 158, 152)
LINE = (176, 190, 182)

CUT = os.path.join(WS, "零外_洁面_创意图_20261117", "_assets", "洁面_抠图_修边.png")
BOX = os.path.join(WS, "AI素材", "洁面", "产品图_Seedream", "零外_洁面_01_盒与管组合45_校色.jpg")
TUBE = os.path.join(WS, "AI素材", "洁面", "产品图_Seedream", "零外_洁面_02_软管正视悬浮_校色.jpg")
FOAM = os.path.join(WS, "AI素材", "泡沫素材", "透明底", "零外_泡沫_01_实拍_泡沫团_透明.png")
ING = os.path.join(WS, "AI素材", "成分插画", "零外_成分_06_氨基酸.jpg")


def F(size: int, weight: str = "Black") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(NOTO, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


# ---------------------------------------------------------------- 基础绘制
def bg_grad(w: int, h: int, top, bot) -> Image.Image:
    img = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.point((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return img.resize((w, h), Image.BILINEAR)


def bg_ripple(img: Image.Image, color=(255, 255, 255)):
    """极淡同心水波，和主图一套语言。"""
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = int(W * 0.78), int(img.height * 0.72)
    for i, r in enumerate(range(180, 1150, 58)):
        a = 26 - i * 2
        if a <= 0:
            break
        d.ellipse([cx - r, cy - int(r * 0.62), cx + r, cy + int(r * 0.62)],
                  outline=color + (a,), width=2)
    return img


def text(d, xy, s, size, weight="Black", fill=Z01, anchor="la", spacing=0):
    f = F(size, weight)
    if spacing:
        x, y = xy
        for ch in s:
            d.text((x, y), ch, font=f, fill=fill, anchor=anchor)
            x += d.textlength(ch, font=f) + spacing
        return x
    d.text(xy, s, font=f, fill=fill, anchor=anchor)
    return xy[0] + d.textlength(s, font=f)


NO_HEAD = "，。、；：！？）」』】…%·"   # 避头：不能出现在行首


def wrap(d, s, size, weight, max_w):
    f = F(size, weight)
    lines, cur = [], ""
    for ch in s:
        if d.textlength(cur + ch, font=f) <= max_w:
            cur += ch
            continue
        if ch in NO_HEAD and cur:          # 避头尾：标点跟着上一行走
            lines.append(cur + ch)
            cur = ""
            continue
        lines.append(cur)
        cur = ch
    if cur:
        lines.append(cur)
    return lines


def para(d, xy, s, size, max_w, weight="Medium", fill=Z01, lh=1.55):
    x, y = xy
    f = F(size, weight)
    for ln in wrap(d, s, size, weight, max_w):
        d.text((x, y), ln, font=f, fill=fill)
        y += int(size * lh)
    return y


def dashed(d, box, color=LINE, dash=10, gap=7, width=2):
    x0, y0, x1, y1 = box
    for x in range(x0, x1, dash + gap):
        d.line([x, y0, min(x + dash, x1), y0], fill=color, width=width)
        d.line([x, y1, min(x + dash, x1), y1], fill=color, width=width)
    for y in range(y0, y1, dash + gap):
        d.line([x0, y, x0, min(y + dash, y1)], fill=color, width=width)
        d.line([x1, y, x1, min(y + dash, y1)], fill=color, width=width)


def placeholder(d, box, label, sub=""):
    """素材待补的图位：虚线框 + 说明。"""
    dashed(d, box)
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.text((cx, cy - 14), "素材待补", font=F(22, "Medium"), fill=(196, 120, 100), anchor="mm")
    if label:
        d.text((cx, cy + 18), label, font=F(20, "Medium"), fill=GREY, anchor="mm")
    if sub:
        d.text((cx, cy + 44), sub, font=F(17, "Regular"), fill=GREY, anchor="mm")


def paste_fit(img: Image.Image, path: str, box, transparent=True):
    """按目标高度等比缩放后贴到 box 中心底部。"""
    if not os.path.exists(path):
        return
    src = Image.open(path).convert("RGBA")
    x0, y0, x1, y1 = box
    bh = y1 - y0
    r = bh / src.height
    nw, nh = int(src.width * r), bh
    if nw > (x1 - x0):
        r = (x1 - x0) / src.width
        nw, nh = x1 - x0, int(src.height * r)
    src = src.resize((nw, nh), Image.LANCZOS)
    px = x0 + (x1 - x0 - nw) // 2
    py = y1 - nh
    img.paste(src, (px, py), src if transparent else None)


def chip(d, xy, s, size=26, fg=Z01, bg=None, pad=(18, 10), radius=24, border=None):
    x, y = xy
    f = F(size, "Medium")
    tw = d.textlength(s, font=f)
    box = [x, y, x + tw + pad[0] * 2, y + size + pad[1] * 2]
    if bg:
        d.rounded_rectangle(box, radius=radius, fill=bg)
    if border:
        d.rounded_rectangle(box, radius=radius, outline=border, width=2)
    d.text((x + pad[0], y + pad[1] - 2), s, font=f, fill=fg)
    return box


def num(d, xy, s, size, fill=RED, anchor="la"):
    d.text(xy, s, font=F(size, "Black"), fill=fill, anchor=anchor)


# ---------------------------------------------------------------- 各屏
def s01():
    h = 1300
    img = bg_ripple(bg_grad(W, h, (252, 254, 252), Z05))
    d = ImageDraw.Draw(img)
    text(d, (48, 64), "零外 LINGWAI", 30, "Medium", Z04, spacing=2)
    text(d, (W // 2, 200), "洗完不紧绷", 96, "Black", Z01, anchor="ma")
    text(d, (W // 2, 330), "氨基酸表活 · 不含皂基", 42, "Medium", Z04, anchor="ma")
    text(d, (W // 2, 396), "净含量 100g", 30, "Regular", (110, 126, 118), anchor="ma")
    chip(d, (W - 48 - 112, 56), "100g", 26, Z01, Z03, border=Z05)
    paste_fit(img, CUT, (110, 560, 640, 1230))
    # 底部署名条
    d.rectangle([0, h - 54, W, h], fill=(226, 236, 230))
    text(d, (48, h - 40), "第 1 屏 · 首屏海报", 20, "Medium", (120, 138, 128))
    text(d, (W - 48, h - 40), "01 / 12", 20, "Medium", (120, 138, 128), anchor="ra")
    return img


def s02():
    h = 1100
    img = Image.new("RGB", (W, h), WHITE)
    d = ImageDraw.Draw(img)
    text(d, (48, 70), "洗脸这一步", 62, "Black", Z01)
    text(d, (48, 146), "你踩过哪个坑？", 62, "Black", Z01)
    items = [
        ("洗完就紧绷", "水一冲，脸就发紧"),
        ("假滑冲不净", "摸起来滑，总觉得没洗掉"),
        ("越洗越干", "冬天必须马上涂东西"),
        ("皂基洁面", "洗完发紧、偶尔发红"),
    ]
    cw, ch, gx, gy = 318, 340, 26, 26
    x0, y0 = 48, 280
    for i, (t, sub) in enumerate(items):
        cx = x0 + (i % 2) * (cw + gx)
        cy = y0 + (i // 2) * (ch + gy)
        placeholder(d, (cx, cy, cx + cw, cy + ch - 70), "线描插画", "")
        text(d, (cx, cy + ch - 58), t, 34, "Black", Z01)
        text(d, (cx, cy + ch - 14), sub, 22, "Regular", (108, 120, 112))
    text(d, (48, h - 40), "第 2 屏 · 痛点四宫格", 20, "Medium", (150, 158, 152))
    text(d, (W - 48, h - 40), "02 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s03():
    h = 1000
    img = bg_ripple(bg_grad(W, h, Z03, (246, 250, 247)))
    d = ImageDraw.Draw(img)
    text(d, (48, 74), "一支管三件事", 80, "Black", Z01)
    text(d, (48, 190), "清洁、肤感、起泡，都在这一支里", 30, "Regular", (104, 120, 110))
    rows = [
        ("洗得净", "三种氨基酸表活 + 甜菜碱复配"),
        ("不拔干", "甘油 · 泛醇 B5 · 神经酰胺 NP"),
        ("好冲洗", "泡沫绵密 冲干净不假滑"),
    ]
    y = 300
    for i, (t, sub) in enumerate(rows):
        cy = y + i * 190
        d.ellipse([48, cy, 148, cy + 100], outline=Z04, width=3, fill=WHITE)
        d.text((98, cy + 50), str(i + 1), font=F(40, "Black"), fill=Z04, anchor="mm")
        text(d, (176, cy + 6), t, 44, "Black", Z01)
        text(d, (176, cy + 62), sub, 26, "Regular", (100, 116, 106))
    text(d, (W - 48, h - 40), "03 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s04():
    h = 1300
    img = Image.new("RGB", (W, h), WHITE)
    d = ImageDraw.Draw(img)
    text(d, (48, 80), "不含皂基", 96, "Black", Z01)
    text(d, (48, 210), "没有「脂肪酸 + 碱」那套体系", 40, "Medium", Z04)
    names = ["椰油酰甘氨酸钠", "月桂酰谷氨酸钠", "棕榈酰甘氨酸"]
    for i, n in enumerate(names):
        cx = 130 + i * 245
        d.ellipse([cx - 66, 360, cx + 66, 492], outline=Z05, width=3, fill=(247, 251, 248))
        d.text((cx, 412), "表活", font=F(26, "Black"), fill=Z04, anchor="mm")
        d.text((cx, 440), str(i + 1), font=F(20, "Medium"), fill=GREY, anchor="mm")
        text(d, (cx, 512), n, 24, "Medium", Z01, anchor="ma")
    text(d, (48, 570), "辅助起泡：椰油酰胺丙基甜菜碱", 28, "Regular", (96, 112, 102))
    paste_fit(img, CUT, (170, 660, 580, 1250))
    text(d, (W - 48, h - 40), "04 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s05():
    h = 1200
    img = bg_grad(W, h, (110, 140, 130), Z04)
    # 泡沫图块：整幅通栏，避免「矩形贴图」的接缝
    if os.path.exists(FOAM):
        src = Image.open(FOAM).convert("RGB")
        tw, th = W, h - 300
        r = max(tw / src.width, th / src.height)
        src = src.resize((int(src.width * r) + 1, int(src.height * r) + 1), Image.LANCZOS)
        left = (src.width - tw) // 2
        top = int((src.height - th) * 0.12)
        img.paste(src.crop((left, top, left + tw, top + th)), (0, 300))
        # 顶部压一层渐隐，让标题和图片衔接
        scrim = Image.new("L", (1, 180))
        for y in range(180):
            scrim.putpixel((0, y), int(255 * (1 - y / 180)))
        scrim = scrim.resize((W, 180))
        img.paste(Image.new("RGB", (W, 180), (110, 140, 130)), (0, 300), scrim)
        # 底部压一层，保证页码可读
        bsc = Image.new("L", (1, 110))
        for y in range(110):
            bsc.putpixel((0, y), int(150 * (y / 110)))
        bsc = bsc.resize((W, 110))
        img.paste(Image.new("RGB", (W, 110), (56, 86, 76)), (0, h - 110), bsc)
    d = ImageDraw.Draw(img)
    text(d, (48, 76), "泡沫绵密 好冲洗", 76, "Black", WHITE)
    text(d, (48, 176), "少量水就能揉开，冲完不假滑", 30, "Regular", (222, 236, 228))
    text(d, (48, 230), "图位：泡沫特写（现用 AI 泡沫图，待实拍手搓泡）", 19, "Regular", (196, 214, 204))
    text(d, (W - 48, h - 40), "05 / 12", 20, "Medium", (240, 248, 243), anchor="ra")
    return img


def s06():
    h = 1200
    img = Image.new("RGB", (W, h), WHITE)
    d = ImageDraw.Draw(img)
    text(d, (48, 80), "洗完不紧绷", 84, "Black", Z01)
    text(d, (48, 196), "改善洁面后干燥紧绷", 38, "Medium", Z04)
    comps = [("甘油", "配方第二位"), ("泛醇 B5", "保湿舒缓"), ("神经酰胺 NP", "屏障呵护")]
    for i, (n, s) in enumerate(comps):
        cy = 330 + i * 200
        d.ellipse([48, cy, 148, cy + 100], outline=Z05, width=3, fill=(247, 251, 248))
        d.text((98, cy + 50), "成", font=F(30, "Black"), fill=Z04, anchor="mm")
        text(d, (176, cy + 10), n, 38, "Black", Z01)
        text(d, (176, cy + 60), s, 24, "Regular", (104, 120, 110))
    placeholder(d, (350, 300, 702, 1120), "水润质感大图", "水膜 / 水珠特写")
    text(d, (48, h - 40), "第 6 屏 · 洗后肤感", 20, "Medium", (150, 158, 152))
    text(d, (W - 48, h - 40), "06 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s07():
    h = 1050
    img = bg_ripple(bg_grad(W, h, Z03, (246, 250, 247)))
    d = ImageDraw.Draw(img)
    text(d, (48, 74), "早晚各一次", 80, "Black", Z01)
    steps = [("一泵", "掌心取量"), ("揉开", "加水起泡"), ("打圈", "清水冲净")]
    for i, (t, s) in enumerate(steps):
        x = 48 + i * 227
        placeholder(d, (x, 260, x + 200, 520), "步骤图", "")
        d.ellipse([x + 8, 268, x + 52, 312], fill=Z04)
        d.text((x + 30, 290), str(i + 1), font=F(24, "Black"), fill=WHITE, anchor="mm")
        d.text((x + 100, 528), t, font=F(34, "Black"), fill=Z01, anchor="ma")
        d.text((x + 100, 578), s, font=F(24, "Regular"), fill=(104, 120, 110), anchor="ma")
    d.rounded_rectangle([48, 700, W - 48, 790], radius=18, fill=WHITE, outline=Z05, width=2)
    text(d, (72, 726), "水温 30–35℃ 更舒服 · 妆后先卸妆，再做二次清洁", 26, "Medium", Z04)
    text(d, (W - 48, h - 40), "07 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s08():
    h = 1100
    img = Image.new("RGB", (W, h), WHITE)
    d = ImageDraw.Draw(img)
    text(d, (48, 74), "谁适合用这一支", 76, "Black", Z01)
    text(d, (48, 180), "干皮 · 混干 · 敏感倾向肌 · 洗完紧绷党", 32, "Medium", Z04)
    scenes = ["晨间清洁", "妆前打底", "卸妆后二次清洁", "换季干燥"]
    for i, s in enumerate(scenes):
        x = 48 + (i % 2) * 336
        y = 270 + (i // 2) * 340
        placeholder(d, (x, y, x + 318, y + 250), "场景图", "")
        text(d, (x, y + 268), s, 30, "Black", Z01)
    text(d, (48, h - 78), "合规：写「敏感倾向肌」，不写「敏感肌适用」（需检测报告）", 20, "Regular", (176, 120, 104))
    text(d, (W - 48, h - 40), "08 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s09():
    h = 1200
    img = Image.new("RGB", (W, h), Z02)
    d = ImageDraw.Draw(img)
    text(d, (48, 70), "产品信息", 72, "Black", Z01)
    rows = [
        ("产品名称", "零外 舒润清透氨基酸洁面乳"),
        ("净含量", "100g"),
        ("执行标准", "GB/T 29680（II 型）"),
        ("备案编号", "粤G妆网备字2026213188"),
        ("生产许可证", "粤妆20161558"),
        ("生产企业", "广州市莲娜姬化妆品有限公司"),
        ("主要成分", "水、甘油、椰油酰甘氨酸钠、椰油酰胺丙基甜菜碱…"),
        ("微量成分", "神经酰胺 NP、马齿苋提取物、积雪草…（含日用香精）"),
        ("储存", "常温避光，置于儿童不易触及处"),
    ]
    y = 210
    for i, (k, v) in enumerate(rows):
        d.line([48, y - 16, W - 48, y - 16], fill=(168, 190, 178), width=1)
        text(d, (48, y), k, 24, "Medium", (60, 78, 70))
        yy = para(d, (232, y), v, 24, W - 48 - 232, "Regular", Z01, 1.5)
        y = max(y + 46, yy + 24)
    d.line([48, y - 16, W - 48, y - 16], fill=(168, 190, 178), width=1)
    paste_fit(img, CUT, (500, 900, 680, 1105))
    text(d, (W - 48, h - 40), "09 / 12", 20, "Medium", (60, 78, 70), anchor="ra")
    return img


def s10():
    h = 1100
    img = Image.new("RGB", (W, h), WHITE)
    d = ImageDraw.Draw(img)
    text(d, (48, 74), "单支 还是 两支", 76, "Black", Z01)
    text(d, (48, 176), "机制只在这一屏出现，且必须与后台 SKU 一字不差", 24, "Regular", (104, 120, 110))
    cards = [("1", "支", "单支装"), ("2", "支", "买一送一"), ("4", "片", "1 支 + 4 片"), ("2", "片", "1 支 + 2 片")]
    for i, (n, u, t) in enumerate(cards):
        x = 48 + (i % 2) * 336
        y = 260 + (i // 2) * 360
        d.rounded_rectangle([x, y, x + 318, y + 320], radius=20, outline=Z05, width=2, fill=(250, 253, 251))
        nx = x + 28
        d.text((nx, y + 22), n, font=F(72, "Black"), fill=RED)
        nw = d.textlength(n, font=F(72, "Black"))
        d.text((nx + nw + 8, y + 60), u, font=F(28, "Medium"), fill=Z01)
        dashed(d, (x + 26, y + 116, x + 292, y + 252))
        d.text((x + 159, y + 184), "产品图位", font=F(20, "Regular"), fill=GREY, anchor="mm")
        d.text((x + 159, y + 284), t, font=F(30, "Black"), fill=Z01, anchor="ma")
    text(d, (48, h - 78), "不写：限时 / 直降 / 到手价 / 仅剩 N 件", 20, "Regular", (176, 120, 104))
    text(d, (W - 48, h - 40), "10 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s11():
    h = 1200
    img = Image.new("RGB", (W, h), Z03)
    d = ImageDraw.Draw(img)
    text(d, (48, 70), "常见问题", 72, "Black", Z01)
    qa = [
        ("敏感肌能用吗？", "以氨基酸表活为主的温和清洁配方；配方含（日用）香精，极敏感肌建议先在耳后试用。"),
        ("有没有香精？", "含（日用）香精，味道清淡不冲。"),
        ("泡沫多吗？", "氨基酸表活本身起泡偏细，配方用甜菜碱与增稠体系把泡沫做绵密。"),
        ("一支能用多久？", "100g，早晚各一泵，日常可用 1–2 个月。"),
    ]
    y = 200
    for q, a in qa:
        d.ellipse([48, y + 4, 84, y + 40], fill=Z04)
        d.text((66, y + 22), "Q", font=F(22, "Black"), fill=WHITE, anchor="mm")
        text(d, (100, y), q, 30, "Black", Z01)
        yy = para(d, (100, y + 52), a, 24, W - 148, "Regular", (72, 88, 80), 1.6)
        y = yy + 46
    d.rounded_rectangle([48, h - 210, W - 48, h - 96], radius=18, fill=WHITE, outline=Z05, width=2)
    text(d, (72, h - 186), "还有别的顾虑？", 28, "Black", Z01)
    text(d, (72, h - 142), "商品页右下角「客服」直接问，或在评价区看真实反馈", 22, "Regular", (104, 120, 110))
    text(d, (W - 48, h - 40), "11 / 12", 20, "Medium", (150, 158, 152), anchor="ra")
    return img


def s12():
    h = 1000
    img = bg_grad(W, h, (104, 134, 124), Z04)
    d = ImageDraw.Draw(img)
    text(d, (48, 80), "零外 · 一支日常洁面", 68, "Black", WHITE)
    lines = ["备案齐全　粤G妆网备字2026213188", "不含皂基　氨基酸表活 + 甜菜碱复配", "净含量 100g　早晚各一次"]
    for i, s in enumerate(lines):
        text(d, (48, 200 + i * 52), s, 26, "Regular", (222, 236, 228))
    paste_fit(img, CUT, (430, 380, 690, 900))
    text(d, (48, h - 92), "本页场景图由 AI 生成，商品主体与包装为实拍", 18, "Regular", (176, 198, 188))
    text(d, (W - 48, h - 44), "12 / 12", 20, "Medium", (190, 210, 200), anchor="ra")
    return img


SCREENS = [
    ("01_首屏", s01), ("02_痛点", s02), ("03_三卖点", s03), ("04_不含皂基", s04),
    ("05_泡沫", s05), ("06_洗后", s06), ("07_步骤", s07), ("08_人群", s08),
    ("09_信息卡", s09), ("10_机制", s10), ("11_QA", s11), ("12_收尾", s12),
]


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    outdir = os.path.join(BASE, "骨架_分屏")
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(os.path.join(BASE, "_spec"), exist_ok=True)
    imgs = []
    meta = []
    for i, (name, fn) in enumerate(SCREENS, 1):
        if only and not name.startswith(only.zfill(2)):
            continue
        im = fn()
        p = os.path.join(outdir, name + ".png")
        im.save(p)
        imgs.append(im)
        meta.append({"n": i, "name": name, "w": im.width, "h": im.height})
        print("ok", name, im.size)
    if imgs:
        gap = 24
        total = sum(im.height for im in imgs) + gap * (len(imgs) + 1)
        sheet = Image.new("RGB", (W + gap * 2, total), (238, 240, 238))
        y = gap
        for im in imgs:
            sheet.paste(im, (gap, y))
            y += im.height + gap
        out = os.path.join(BASE, "零外_洁面详情页_骨架_750.png")
        sheet.save(out)
        print("拼图", out, sheet.size)
        json.dump({"产品": "零外 舒润清透氨基酸洁面乳", "宽": W, "屏数": len(SCREENS), "屏": meta},
                  open(os.path.join(BASE, "_spec", "洁面详情页_12屏.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
