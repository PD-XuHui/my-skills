# -*- coding: utf-8 -*-
"""洁面详情页 · 成分屏「仿写」渲染（750×726）

仿的版本结构：居中偏右一块躺着的玻璃盘 + 左侧两行主标 + 左侧一张小卡 +
右侧三条成分引线 + 底部三枚信任图标。
内容全部换成本品能自证的事实（不含皂基 / 氨基酸表活 / 甜菜碱 / 泛醇 B5 / 100g）。

用法：python render_science_screen.py
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
NOTO = "C:/Windows/Fonts/NotoSansSC-VF.ttf"

W, H = 750, 726
INK = (47, 60, 71)
GREY = (104, 117, 132)
LINE = (126, 139, 155)
WHITE = (255, 255, 255)


def font(size: int, weight: str = "Black"):
    f = ImageFont.truetype(NOTO, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def softstep(x, a=0.0, b=1.0):
    t = np.clip((x - a) / max(b - a, 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


def background():
    top, bot = np.array([221, 227, 237]), np.array([196, 205, 219])
    t = np.linspace(0, 1, H)[:, None, None]
    a = np.repeat(top * (1 - t) + bot * t, W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.18 * softstep(np.hypot((xx - W * 0.98) / W, (yy - H * 0.02) / H), 0.1, 0.95)
    a = np.clip(a * vig[..., None], 0, 255)
    return Image.fromarray(a.astype(np.uint8)).convert("RGBA")


def glass_disc(img, cx=492, cy=300, rx=218, ry=182):
    """躺着的玻璃盘：柔和填充 + 亮外圈 + 暗内圈 + 下缘厚度。"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx - cx) / rx, (yy - cy) / ry)

    fill = (softstep(1.0 - d) ** 0.42) * 78
    rim = np.exp(-((d - 0.985) / 0.020) ** 2) * 205
    rim2 = np.exp(-((d - 1.02) / 0.012) ** 2) * 90
    inner = np.exp(-((d - 0.86) / 0.016) ** 2) * 38

    ang = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
    hi = np.clip(np.cos(ang + 2.2), 0, 1) ** 1.6
    alpha = np.clip(fill + rim * (0.35 + 0.65 * hi) + rim2 * (0.4 + 0.6 * hi) - inner, 0, 255)

    layer = np.dstack([np.full((H, W), 255, np.float32), np.full((H, W), 255, np.float32),
                       np.full((H, W), 255, np.float32), alpha])
    img.alpha_composite(Image.fromarray(layer.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)))

    # 下缘厚度：一圈偏移的暗边
    th = np.exp(-((np.hypot((xx - cx) / rx, (yy - cy - 9) / ry) - 0.995) / 0.016) ** 2) * 46
    tl = np.dstack([np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W)), th])
    tl[..., 0:3] = np.array([150, 163, 180], dtype=np.float32)
    img.alpha_composite(Image.fromarray(tl.astype(np.uint8)))

    d2 = ImageDraw.Draw(img, "RGBA")
    # 盘面内部的焦散弧线（比白色光斑更像玻璃）
    for (k, a_) in [(0.62, 52), (0.74, 40), (0.88, 30)]:
        d2.arc([cx - rx * k, cy - ry * k, cx + rx * k, cy + ry * k],
               start=196, end=330, fill=(255, 255, 255, a_), width=3)
    for (k, a_) in [(0.42, 34), (0.55, 26)]:
        d2.arc([cx - rx * k, cy - ry * k + 6, cx + rx * k, cy + ry * k + 6],
               start=20, end=140, fill=(255, 255, 255, a_), width=2)
    return img


def sphere(img, cx, cy, r, alpha=205):
    """玻璃珠：边缘压深、左上高光、细暗边；整体偏淡，避免金属感。"""
    x0, y0 = int(cx - r - 2), int(cy - r - 2)
    size = int(2 * r + 5)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dx, dy = (xx + x0 - cx) / r, (yy + y0 - cy) / r
    d = np.hypot(dx, dy)
    inside = 1.0 - softstep(d, 0.96, 1.005)

    shade = np.clip(0.72 + 0.30 * (1 - d ** 2), 0, 1.02)
    rgb = np.array([232, 239, 248], dtype=np.float32)[None, None, :] * shade[..., None]
    rgb -= (np.exp(-((d - 0.9) / 0.12) ** 2) * 34)[..., None]
    hl = np.exp(-(((dx + 0.34) ** 2 + (dy + 0.44) ** 2) / 0.06)) * 170
    rgb = np.clip(rgb + hl[..., None] * 0.8, 0, 255)

    a = np.clip(inside * alpha + hl * 0.35, 0, 255)
    arr = np.dstack([rgb, a]).astype(np.uint8)
    img.alpha_composite(Image.fromarray(arr), (x0, y0))


def table(img, y0=566):
    arr = np.asarray(img).astype(np.float32).copy()
    t = np.linspace(0, 1, H - y0)[:, None, None]
    band = np.array([165, 176, 194]) * (1 - t) + np.array([211, 218, 228]) * t
    arr[y0:, :, :3] = arr[y0:, :, :3] * 0.22 + band * 0.78

    src = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).crop((230, 130, 750, y0))
    src = src.transpose(Image.FLIP_TOP_BOTTOM).resize((520, 110), Image.LANCZOS).filter(ImageFilter.GaussianBlur(4))
    mask = Image.new("L", src.size, 0)
    dm = ImageDraw.Draw(mask)
    for i in range(110):
        dm.line([(0, i), (520, i)], fill=int(58 * (1 - i / 110)))
    img.paste(src, (230, y0), mask)

    d = ImageDraw.Draw(img, "RGBA")
    d.line([(0, y0), (W, y0)], fill=(255, 255, 255, 160), width=2)
    return img


def label_block(d, y, name, sup, sub, size=24):
    x0, x1 = 404, 448
    d.line([(x0, y + 15), (x1, y + 15)], fill=LINE + (190,), width=1)
    d.text((x1 + 8, y - 6), name, font=font(size, "Black"), fill=INK + (255,))
    tw = d.textlength(name, font=font(size, "Black"))
    d.text((x1 + 12 + tw, y - 2), sup, font=font(14, "Medium"), fill=INK + (185,))
    d.text((x1 + 8, y + 32), sub, font=font(19, "Regular"), fill=GREY + (255,))


def icon_flask(d, cx, cy, s=14, col=INK):
    d.line([(cx - s * 0.45, cy - s), (cx - s * 0.45, cy - s * 0.25)], fill=col + (255,), width=2)
    d.line([(cx + s * 0.45, cy - s), (cx + s * 0.45, cy - s * 0.25)], fill=col + (255,), width=2)
    d.line([(cx - s * 0.62, cy - s), (cx + s * 0.62, cy - s)], fill=col + (255,), width=2)
    d.polygon([(cx - s * 0.5, cy - s * 0.25), (cx + s * 0.5, cy - s * 0.25),
               (cx + s * 0.85, cy + s), (cx - s * 0.85, cy + s)], outline=col + (255,), width=2)
    d.line([(cx - s * 0.62, cy + s * 0.4), (cx + s * 0.62, cy + s * 0.4)], fill=col + (255,), width=2)


def icon_molecule(d, cx, cy, s=14, col=INK):
    pts = [(-1, 0), (1, 0), (0, -0.9), (0, 0.7)]
    for (dx, dy) in pts:
        d.ellipse([cx + dx * s - 3.2, cy + dy * s - 3.2, cx + dx * s + 3.2, cy + dy * s + 3.2], fill=col + (255,))
    d.line([(cx - s, cy), (cx + s, cy)], fill=col + (200,), width=1)
    d.line([(cx, cy - 0.9 * s), (cx, cy + 0.7 * s)], fill=col + (200,), width=1)


def icon_tube(d, cx, cy, s=14, col=INK):
    d.rounded_rectangle([cx - s * 0.5, cy - s * 0.95, cx + s * 0.5, cy + s * 0.62], radius=4,
                        outline=col + (255,), width=2)
    d.rectangle([cx - s * 0.42, cy + s * 0.62, cx + s * 0.42, cy + s], outline=col + (255,), width=2)
    d.line([(cx - s * 0.5, cy - s * 0.62), (cx + s * 0.5, cy - s * 0.62)], fill=col + (255,), width=1)


def base_image():
    img = background()
    img = glass_disc(img)
    for (x, y, r) in [(512, 150, 23), (596, 196, 13), (672, 244, 10), (712, 336, 8),
                      (386, 372, 10),
                      (60, 532, 26), (126, 546, 14)]:
        sphere(img, x, y, r)
    return table(img)


def build(line1, line2, sub_line, out_name):
    img = base_image().copy()
    d = ImageDraw.Draw(img, "RGBA")

    # 品牌
    d.text((30, 20), "零外", font=font(42, "Black"), fill=INK + (255,))
    d.text((112, 38), "LINGWAI", font=font(13, "Medium"), fill=GREY + (235,))

    # 主标两行
    d.text((46, 128), line1, font=font(64, "Black"), fill=INK + (255,))
    d.text((46, 212), line2, font=font(64, "Black"), fill=INK + (255,))

    # 副标
    d.text((48, 312), sub_line, font=font(21, "Medium"), fill=GREY + (255,))

    # 左侧小卡
    d.rounded_rectangle([46, 362, 366, 468], radius=12, fill=(255, 255, 255, 232))
    icon_flask(d, 90, 408, 13)
    d.text((126, 388), "不含皂基", font=font(24, "Black"), fill=INK + (255,))
    d.text((126, 426), "没有脂肪酸 + 碱那套体系", font=font(17, "Regular"), fill=GREY + (255,))

    # 右侧三条成分：三种表活家族的分工（都在主要成分里）
    label_block(d, 196, "椰油酰甘氨酸钠", "1", "甘氨酸系")
    label_block(d, 296, "月桂酰谷氨酸钠", "2", "谷氨酸系")
    label_block(d, 396, "椰油酰胺丙基甜菜碱", "3", "两性表活")

    # 底部三栏
    y_icon, y_t, y_s = 614, 642, 670
    cols = [188, 375, 562]
    icons = [icon_flask, icon_molecule, icon_tube]
    titles = ["不含皂基", "表活复配", "100g 一支"]
    subs = ["温和清洁", "泡沫绵密", "早晚各一次"]
    d.line([(40, 592), (W - 40, 592)], fill=(255, 255, 255, 180), width=1)
    for i, cx in enumerate(cols):
        icons[i](d, cx, y_icon)
        tw = d.textlength(titles[i], font=font(21, "Black"))
        d.text((cx - tw / 2, y_t), titles[i], font=font(21, "Black"), fill=INK + (255,))
        sw = d.textlength(subs[i], font=font(16, "Regular"))
        d.text((cx - sw / 2, y_s), subs[i], font=font(16, "Regular"), fill=GREY + (255,))
        if i < 2:
            d.line([(cols[i] + 94, 606), (cols[i] + 94, 698)], fill=LINE + (105,), width=1)

    # 成分脚注
    d.text((46, 700), "三种表活均列成分表前 7 位（>1% 成分按含量降序）  1 椰油酰甘氨酸钠 2 月桂酰谷氨酸钠 3 椰油酰胺丙基甜菜碱",
           font=font(12, "Regular"), fill=(96, 110, 126, 255))

    out = os.path.join(BASE, out_name)
    img.convert("RGB").save(out)
    print("ok", out, img.size)
    return out


def main():
    # A：主标保留"洗后不紧绷"（★ 已过审的一句）
    build("氨基酸净澈", "洗后不紧绷", "——  专研表活复配  温和清洁  ——", "成分屏_01_表活复配_750.png")
    # B：主标换成体系向（4+4，和三条成分一一咬合）
    build("三种表活", "复配净澈", "——  甘氨酸系 · 谷氨酸系 · 两性表活  ——", "成分屏_01B_表活体系_750.png")


if __name__ == "__main__":
    main()
