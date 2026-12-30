# -*- coding: utf-8 -*-
"""零外电商主图 · 生产脚本 v6

v6 相对 v5 的两处结构性变化（依据运营 2026-11-17 确认的机制）：
  1. **不放定价** → 原来的「价格块」改为「机制块」：
     大红数字 = 到手份数（15 片 / 30 片 / 2 支），下面一行是取得方式（1盒+5片 / 2盒送一盒 / 买1送1）
  2. **敏感肌适用可写**（已拿到依据），第 2 张的人群标签可以直接用这四个字

同时支持两个产品：
  面膜（有实拍，可出图）｜洁面（实拍待补，脚本会提示缺失并跳过）

用法：
  python produce_main.py              全部产品都出
  python produce_main.py 面膜          只出面膜
  python produce_main.py --measure     只跑指标
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = r"D:\Projet with ZHAOYUAN\电商图片工作区"
OUT = os.path.join(BASE, "零外主图_v6")
NOTO = "C:/Windows/Fonts/NotoSansSC-VF.ttf"

# ---------------- 色卡（与《零外电商货品主图色卡 v1》一致）
Z01 = (31, 36, 33)       # 墨
Z02 = (201, 217, 205)    # 品牌绿
Z03 = (235, 242, 237)    # 雾绿
Z04 = (84, 114, 106)     # 深豆绿
Z05 = (189, 210, 198)    # 水波绿
A01 = (232, 80, 58)      # 醒红（只给机制/角标）
WHITE = (255, 255, 255)

# ---------------- 产品配置
PRODUCTS = {
    "面膜": dict(
        photo=os.path.join(BASE, "产品素图", "零外舒缓保湿面膜",
                           "d9492575613f6dae2fc0b34e16228a5c.jpg"),
        spec="28ml×10片 · 舒缓保湿面膜",
        prefix="面膜",
    ),
    "洁面": dict(
        photo=os.path.join(BASE, "产品素图", "零外洁面乳", "洁面_正面.jpg"),
        spec="100g · 舒润清透氨基酸洁面乳",
        prefix="洁面",
    ),
}


def font(size: int, weight: str = "Black"):
    f = ImageFont.truetype(NOTO, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


# ---------------------------------------------------------------- 抠图
def cutout_product(photo: str, cache_tag: str) -> Image.Image | None:
    """从实拍白底图抠产品。返回 None 表示实拍还没到位。"""
    if not os.path.exists(photo):
        return None
    os.makedirs(OUT, exist_ok=True)
    cache = os.path.join(OUT, f"_cutout_{cache_tag}.png")
    if os.path.exists(cache):
        return Image.open(cache).convert("RGBA")

    im = Image.open(photo).convert("RGB")
    a = np.asarray(im, dtype=np.float32)
    L = a.mean(axis=2)
    green = a[:, :, 1] - (a[:, :, 0] + a[:, :, 2]) / 2
    mask = ((L < 242) | (green > 3.0)).astype(np.uint8) * 255
    m = Image.fromarray(mask).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(3))
    mm = np.asarray(m) > 128
    rows = mm.sum(axis=1) > mm.shape[1] * 0.06
    cols = mm.sum(axis=0) > mm.shape[0] * 0.06
    if not rows.any() or not cols.any():
        return None
    y0, y1 = int(np.argmax(rows)), int(len(rows) - np.argmax(rows[::-1]) - 1)
    x0, x1 = int(np.argmax(cols)), int(len(cols) - np.argmax(cols[::-1]) - 1)
    pad = 2
    box = (max(0, x0 - pad), max(0, y0 - pad),
           min(im.width, x1 + 1 + pad), min(im.height, y1 + 1 + pad))
    crop = im.crop(box)
    alpha = m.crop(box).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.9))
    al = np.asarray(alpha, dtype=np.float32)
    ca = np.asarray(crop, dtype=np.float32).mean(axis=2)
    al = al * np.clip((250 - ca) / 22, 0, 1)
    rgba = crop.convert("RGBA")
    rgba.putalpha(Image.fromarray(np.clip(al, 0, 255).astype(np.uint8)))
    rgba.save(cache)
    return rgba


# ---------------------------------------------------------------- 底
def make_bg(w: int, h: int, ripple: bool = True) -> Image.Image:
    """中性近白底 + 极淡同心水波。

    为什么不是雾绿底：产品盒本身是浅豆绿 #C9D9CD，绿底配绿盒产品会糊在背景里
    （实测主体占比只有 0.25，竞品中位 0.38）。中性底才立得住。
    """
    TOP = (248, 252, 248)
    BOT = (219, 234, 224)
    img = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.point((0, y), tuple(int(TOP[i] + (BOT[i] - TOP[i]) * t) for i in range(3)))
    img = img.resize((w, h), Image.BILINEAR)

    if ripple:
        d = ImageDraw.Draw(img)
        cx, cy = int(w * 0.74), int(h * 0.80)
        for i, r in enumerate(range(200, 1250, 52)):
            shade = 5 + (i % 3) * 5
            col = tuple(max(0, 232 - shade) for _ in range(3))
            d.ellipse([cx - r, cy - int(r * 0.74), cx + r, cy + int(r * 0.74)],
                      outline=(col[0], col[1] + 3, col[2] + 1), width=2)
    return img


def product_stack(img, prod, W, H, ph=640, base_x=0.665, base_y=292):
    """三角构图：主推件在前，左右各一件略小靠后。"""
    layers = [(0.90, 40, -86), (0.90, 40, 86), (1.00, 0, 0)]
    pw = int(prod.width * ph / prod.height)
    for sc, dyy, dx in layers:
        h_ = int(ph * sc)
        w_ = int(pw * sc)
        r = prod.resize((w_, h_), Image.LANCZOS)
        x = int(W * base_x) - w_ // 2 + dx
        y = base_y + dyy
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        ds.ellipse([x + w_ * 0.02, y + h_ - 34, x + w_ * 0.98, y + h_ + 46],
                   fill=(32, 44, 38, 62))
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        img.paste(sh, (0, 0), sh)
        refl = r.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, w_, 120))
        ra = np.asarray(refl.split()[3], dtype=np.float32)
        ramp = np.linspace(0.20, 0, ra.shape[0])[:, None]
        refl.putalpha(Image.fromarray(np.clip(ra * ramp, 0, 255).astype(np.uint8)))
        refl = refl.filter(ImageFilter.GaussianBlur(6))
        img.paste(refl, (x, y + h_ - 4), refl)
        img.paste(r, (x, y), r)


def pill(d, xy, text, fill, f, h=54, pad=18, tc=WHITE):
    x, y = xy
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([x, y, x + tw + pad * 2, y + h], radius=h // 2, fill=fill)
    d.text((x + pad, y + (h - f.size) / 2 + 2), text, font=f, fill=tc)
    return x + tw + pad * 2


# ---------------------------------------------------------------- 主版式
def render(cfg: dict, prod: Image.Image, spec: str, out_path: str) -> str:
    W = H = 1200
    img = make_bg(W, H, ripple=cfg.get("ripple", True))
    d = ImageDraw.Draw(img, "RGBA")

    # ① 左上品牌块（识别锚点）
    d.rounded_rectangle([40, 32, 232, 108], radius=10, fill=Z04 + (255,))
    d.text((58, 44), "零外", font=font(38, "Black"), fill=WHITE + (255,))
    d.text((58, 84), "LINGWAI", font=font(20, "Medium"), fill=WHITE + (205,))
    d.text((256, 52), cfg.get("topline", spec), font=font(27, "Medium"), fill=Z04 + (235,))

    # ② 右上角标
    for i, b in enumerate(cfg.get("badges", [])):
        f_b = font(28, "Black")
        tw = d.textlength(b["text"], font=f_b)
        bx2, by = W - 56, 44 + i * 66
        d.rounded_rectangle([bx2 - tw - 44, by, bx2, by + 56], radius=28,
                            fill=b["fill"] + (250,))
        d.text((bx2 - tw - 22, by + 11), b["text"], font=f_b, fill=b["color"] + (255,))

    # ③ 产品背后的托底阴影（浅盒配近白底，亮度差不足会糊）
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dh = ImageDraw.Draw(halo)
    dh.ellipse([int(W * 0.46), 240, W - 30, 1060], fill=(138, 158, 146, 26))
    halo = halo.filter(ImageFilter.GaussianBlur(90))
    img.paste(halo, (0, 0), halo)

    product_stack(img, prod, W, H, ph=cfg.get("ph", 640),
                  base_x=cfg.get("base_x", 0.665), base_y=cfg.get("base_y", 292))

    # ④ 主标两行
    f1 = font(cfg.get("h1", 108))
    d.text((52, 176), cfg["line1"], font=f1, fill=Z01 + (255,))
    y2 = 176 + int(cfg.get("h1", 108) * 1.10)
    t2 = cfg["line2"]
    w2 = d.textlength(t2, font=f1)
    d.rounded_rectangle([46, y2 - 8, 46 + w2 + 36, y2 + cfg.get("h1", 108) + 12],
                        radius=12, fill=Z04 + (250,))
    d.text((66, y2), t2, font=f1, fill=WHITE + (255,))

    # ⑤ 机制块（替代价格块）：到手份数 + 取得方式
    dl = cfg["deal"]
    bw, bh = dl.get("w", 476), dl.get("h", 212)
    bx, by = 56, dl.get("y", 700)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=18, fill=A01 + (255,))
    d.line([(bx + 12, by + bh - 16), (bx + bw - 12, by + bh - 16)],
           fill=(255, 255, 255, 55), width=3)
    f_num = font(dl.get("num", 116), "Black")
    d.text((bx + 28, by)) if False else d.text((bx + 28, by + 2), dl["num_text"],
                                              font=f_num, fill=WHITE + (255,))
    nx = bx + 28 + d.textlength(dl["num_text"], font=f_num) + 10
    d.text((nx, by + 56), dl["unit"], font=font(36, "Black"), fill=WHITE + (238,))
    d.text((bx + 30, by + 136), dl["note"], font=font(36, "Black"), fill=WHITE + (252,))

    # ⑥ 卖点胶囊（跟着主标下沿走，避免压标题）
    sf = font(28, "Black")
    x = 56
    ty = y2 + cfg.get("h1", 108) + 34
    for sp in cfg.get("tags", []):
        x = pill(d, (x, ty), sp, Z04 + (250,), sf) + 12

    # ⑦ 底部标签条
    f_st = font(34, "Black")
    strip = cfg["strip"]
    sw = d.textlength(strip, font=f_st)
    sy = cfg.get("strip_y", 1024)
    d.rounded_rectangle([56, sy, W - 56, sy + 62], radius=8, fill=Z04 + (245,))
    d.text(((W - sw) / 2, sy + 13), strip, font=f_st, fill=WHITE + (255,))

    # ⑧ 标题上方短红杠
    d.rectangle([56, 152, 168, 158], fill=A01 + (255,))

    img.convert("RGB").save(out_path)
    return out_path


def make_white_bg(prod: Image.Image, out_path: str, ratio=0.82) -> str:
    W = H = 1200
    target_h = int(H * ratio)
    sc = target_h / prod.height
    r = prod.resize((max(1, int(prod.width * sc)), target_h), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    canvas.paste(r, ((W - r.width) // 2, (H - r.height) // 2), r)
    canvas.save(out_path)
    return out_path


# ---------------------------------------------------------------- 指标
def measure(p: str, label: str = ""):
    im = Image.open(p).convert("RGB").resize((256, 256), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32)
    h, w, _ = a.shape
    corners = [a[:40, :40], a[:40, -40:], a[-40:, :40], a[-40:, -40:]]
    bg = max([np.median(c.reshape(-1, 3), axis=0) for c in corners], key=lambda c: c.mean())
    edge = (np.abs(np.diff(a.mean(axis=2), axis=1)).mean() +
            np.abs(np.diff(a.mean(axis=2), axis=0)).mean()) / 2
    sat = ((a.max(axis=2) - a.min(axis=2)) / np.maximum(a.max(axis=2), 1)).mean()
    subj = (np.linalg.norm(a - bg.reshape(1, 1, 3), axis=2) > 60).mean()
    print("  %-18s edge %5.2f | sat %.3f | subject %.2f" % (label, edge, sat, subj))


# ---------------------------------------------------------------- 变体
# 机制（运营确认 2026-11-17）：
#   面膜  ① 1盒(10片)+5片 = 到手15片   ② 2盒送一盒 = 到手30片
#   洁面  ① 1支   ② 买一送一=到手2支   ③ 1支+4片面膜   ④ 1支+2片面膜
# 定价：暂时不上图
VARIANTS = {
    "面膜": {
        "A_补水向": dict(
            line1="一敷水润", line2="深层补水", h1=108,
            topline="换季干皮 · 妆前打底",
            badges=[{"text": "28ml 精华", "fill": Z02, "color": Z01}],
            tags=["芦荟叶水打底", "三重舒缓"],
            deal=dict(num_text="15", unit="片", note="1 盒 + 赠 5 片"),
            strip="积雪草 + 马齿苋 + B5",
        ),
        "B_舒缓向": dict(
            line1="换季干皮", line2="一片稳住", h1=108,
            topline="空调房 · 晒后 · 熬夜",
            badges=[{"text": "敏感肌适用", "fill": Z02, "color": Z01}],
            tags=["无酒精", "无香精", "无色素"],
            deal=dict(num_text="15", unit="片", note="1 盒 + 赠 5 片"),
            strip="积雪草 + 马齿苋 + B5",
        ),
        "C_机制向": dict(
            line1="换季囤货", line2="买 2 送 1", h1=104,
            topline="日常维稳 · 天天敷不心疼",
            badges=[{"text": "到手 3 盒", "fill": A01, "color": WHITE}],
            tags=["囤货装", "单片更划算"],
            deal=dict(num_text="30", unit="片", note="共 3 盒 · 一盒 10 片"),
            strip="28ml×10片 · 舒缓保湿面膜",
        ),
    },
    "洁面": {
        "A_买一送一": dict(
            line1="买一送一", line2="到手 2 支", h1=100,
            badges=[{"text": "敏感肌适用", "fill": Z02, "color": Z01}],
            tags=["氨基酸表活", "不含皂基"],
            deal=dict(num_text="2", unit="支", note="买 1 支 送 1 支"),
            strip="泛醇 B5 · 神经酰胺 NP · 100g",
        ),
        "B_洁面加面膜": dict(
            line1="1 支 + 4 片", line2="洁面 + 面膜", h1=92,
            badges=[{"text": "组合装", "fill": A01, "color": WHITE}],
            tags=["温和清洁", "洗完不紧绷"],
            deal=dict(num_text="4", unit="片", note="买 1 支 送 4 片"),
            strip="氨基酸表活 · 含泛醇与神经酰胺",
        ),
        "C_加两片": dict(
            line1="1 支 + 2 片", line2="先试再说", h1=100,
            badges=[{"text": "低门槛试", "fill": A01, "color": WHITE}],
            tags=["绵密泡沫", "清润不拔干"],
            deal=dict(num_text="2", unit="片", note="买 1 支 送 2 片"),
            strip="100g · 早晚各一次 用得久",
        ),
    },
}


def main():
    want = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else None
    os.makedirs(OUT, exist_ok=True)

    for pname, pcfg in PRODUCTS.items():
        if want and want != pname:
            continue
        print(f"\n===== {pname} =====")
        prod = cutout_product(pcfg["photo"], pname)
        if prod is None:
            print(f"  ⚠ 缺少实拍图：{pcfg['photo']}")
            print(f"  → {pname}线暂时出不了图，把实拍放进该路径后重跑即可")
            continue

        wp = make_white_bg(prod, os.path.join(OUT, f"{pname}_01_白底搜索图_1200.png"))
        print("  白底图 →", os.path.basename(wp))
        measure(wp, "白底")

        for vname, vcfg in VARIANTS[pname].items():
            out = os.path.join(OUT, f"{pname}_02_{vname}_1200.png")
            render(vcfg, prod, pcfg["spec"], out)
            print("  →", os.path.basename(out))
            measure(out, vname)

    print("\n竞品中位参考：edge 10.50 | sat 0.168 | subject 0.38")


if __name__ == "__main__":
    if "--measure" in sys.argv:
        for f in sorted(os.listdir(OUT)):
            if f.endswith(".png") and not f.startswith("_"):
                measure(os.path.join(OUT, f), f.replace(".png", ""))
    else:
        main()






