# -*- coding: utf-8 -*-
"""主图版式体检 v2。

v1 有两处误判，v2 修掉：
  1. 产品盒上本身印有文字，被当成了「压产品」→ 先按绿色检出产品区，区内深色像素不计入文字
  2. 按连通域量字号会把每个字拆成一块 → 改用行投影找文本行，再量行高

v3（2026-12-01）加产品蒙版口径开关，解决「绿蒙版认不出浅米色/深色产品」的误判：
  --mask green（默认，行为与 v2 完全一致）｜ flex（背景色差分 + 边缘兜底）｜ auto（green 失效时自动退 flex）
  用法：python validate_layout.py <目录> [--mask flex]

检查 6 项：安全区 / 不压产品 / 字号层级≤3 / 红块 4.5–11.5% / 200px 可读 / 底色明度≥0.90
白底图单独跑另一套规则：无文字、纯 255 白、主体高 70–85%。
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageFilter

INK = 100
MARGIN = 40
# --template：按参考模板出的图。底色允许更暖/更蓝，强调色允许不是红色（参考图就有蓝调、青色系）
TEMPLATE_MODE = "--template" in sys.argv


def _parse_args(argv):
    """取 --mask 口径与剩下的位置参数（保持旧调用：python validate_layout.py <目录>）。"""
    mode, rest, i = "green", [], 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--mask="):
            mode = a.split("=", 1)[1]
        elif a == "--mask" and i + 1 < len(argv):
            i += 1
            mode = argv[i]
        else:
            rest.append(a)
        i += 1
    return (mode if mode in ("auto", "green", "flex") else "green"), rest


MASK_MODE, _REST = _parse_args(sys.argv[1:])


def load(p):
    im = Image.open(p).convert("RGB")
    return im, np.asarray(im, dtype=np.float32)


def corner_bg(a):
    h, w, _ = a.shape
    b = 36
    ring = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3),
                           a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    return np.median(ring, axis=0)


def red_mask(a):
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return (r > 185) & (g < 125) & (b < 110) & (r - g > 85)


def _green_raw(a):
    """green 口径（零外 v6 原口径，默认）：产品盒 = 浅豆绿，G 高于 R 且高于 B，明度中等。"""
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return (g > r + 3) & (g > b + 1) & (g > 150) & (g < 240) & (r < 225)


def _bg_surface(a):
    """背景面估计（给 flex 用）：行向取左右边带中值、列向取上下边带中值，两者平均。

    主图的背景通常是纵向渐变 + 偶发柔光，这种「边带中值」能把产品排除在样本之外，
    比中值滤波稳：中值滤波在 150px 宽的管身上会把管身自己当成背景，导致 mask 只剩轮廓。
    """
    h, w, _ = a.shape
    px, py = max(4, w // 12), max(4, h // 12)
    bgh = np.median(np.concatenate([a[:, :px], a[:, -px:]], axis=1), axis=1)[:, None, :]
    bgv = np.median(np.concatenate([a[:py], a[-py:]], axis=0), axis=0)[None, :, :]
    return (bgh + bgv) / 2


def _flex_raw(a):
    """flex 口径：背景色差分 + 边缘兜底。给绿蒙版认不出的浅米色/深色产品用（如零外洁面管身）。

    1) 背景面：见 _bg_surface；
    2) 色差：原图与背景面逐像素最大通道差 > 24 → 前景；
    3) 边缘兜底：低反差轮廓按「原图 − 大核模糊」补回；
    4) 去细笔画：文字笔画在 800 画布上通常 ≤16px，产品本体几百 px，
       先按 16px 做开运算把字干掉再闭回来，避免主标/副标被当成产品。
    """
    bg = _bg_surface(a)
    diff = np.abs(a - bg).max(axis=2)
    m = diff > 24
    g = a.mean(axis=2)
    soft = np.asarray(Image.fromarray(g.astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)),
                      dtype=np.float32)
    edge = np.abs(g - soft) > 10
    m = m | (edge & (diff > 10))
    img = Image.fromarray((m * 255).astype(np.uint8))
    img = img.filter(ImageFilter.MinFilter(33)).filter(ImageFilter.MaxFilter(33))
    return np.asarray(img) > 128


def _clean_largest(m):
    """中值 + 闭运算去碎点，再只保留最大连通区（green 口径原本就这么做，flex 沿用）。"""
    img = Image.fromarray((m * 255).astype(np.uint8))
    img = img.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MaxFilter(5))
    m = np.asarray(img) > 128
    ys, xs = np.where(m)
    if len(ys) == 0:
        return m
    best_area, best = 0, None
    seen = np.zeros_like(m, dtype=bool)
    h, w = m.shape
    step = max(1, len(ys) // 4000)
    for sy, sx in zip(ys[::step], xs[::step]):
        if seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(pts) > best_area:
            best_area, best = len(pts), pts
    out = np.zeros_like(m)
    if best:
        pa = np.array(best)
        out[pa[:, 0], pa[:, 1]] = True
    return out


def product_mask(a, mode=None):
    """按口径取产品区：green（默认）/ flex / auto（green 检出面积 <3% 画布时自动退 flex）。"""
    mode = mode or MASK_MODE
    gmask = _clean_largest(_green_raw(a))
    if mode == "green":
        return gmask
    if mode == "flex":
        return _clean_largest(_flex_raw(a))
    b = bbox(gmask)
    if b is None or (b["x1"] - b["x0"]) * (b["y1"] - b["y0"]) < 0.03 * a.shape[0] * a.shape[1]:
        return _clean_largest(_flex_raw(a))
    return gmask


def bbox(m):
    ys, xs = np.where(m)
    if len(xs) == 0:
        return None
    return dict(x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max()))


def text_lines(a, exclude, pad_bbox=None):
    """在排除产品区后，按行投影找文本行。

    exclude 是产品 mask；pad_bbox 是产品外接框——外接框内部一律视为产品，
    因为盒面本身印字（LINGWAI、品名、净含量），不排除会把包装印刷
    当成我们加的文字（v1 的误判就出在这）。
    """
    m = (a.mean(axis=2) < INK) & ~exclude
    if pad_bbox:
        p = 10
        m[max(0, pad_bbox["y0"] - p):pad_bbox["y1"] + p,
          max(0, pad_bbox["x0"] - p):pad_bbox["x1"] + p] = False
    rows = m.sum(axis=1)
    thr = max(6, int(m.shape[1] * 0.004))
    on = rows > thr
    lines, start = [], None
    for y, v in enumerate(on):
        if v and start is None:
            start = y
        elif not v and start is not None:
            if y - start >= 8:
                ys, xs = np.where(m[start:y])
                lines.append(dict(y0=start, y1=y - 1, h=y - start,
                                  x0=int(xs.min()), x1=int(xs.max())))
            start = None
    if start is not None:
        ys, xs = np.where(m[start:])
        lines.append(dict(y0=start, y1=len(on) - 1, h=len(on) - start,
                          x0=int(xs.min()), x1=int(xs.max())))
    return lines


def tiers_of(heights):
    ts = []
    for hh in sorted(heights, reverse=True):
        if not ts or hh < ts[-1] * 0.82:
            ts.append(hh)
    return ts


def check_main(path):
    im, a = load(path)
    h, w, _ = a.shape
    bg = corner_bg(a)
    ok = True
    print("\n" + "=" * 64)
    print(os.path.basename(path), f"{w}x{h}")
    print(f"  [诊断] 底色 #%02X%02X%02X" % tuple(int(v) for v in bg))

    v = float(bg.mean() / 255)
    need_v = 0.85 if TEMPLATE_MODE else 0.90
    s = v >= need_v
    print(f"  6 底色明度 {v:.3f}（阈值 {need_v}）  {'✓' if s else '✗'}")
    ok &= s

    # 底部通栏是一条满宽色块，会被当成文本行，安全区检查要排除它
    pmask = product_mask(a)
    pb = bbox(pmask)
    if MASK_MODE != "green":
        print(f"  [诊断] 产品蒙版 {MASK_MODE}")
    lines = text_lines(a, pmask, pb)
    lines = [ln for ln in lines
             if not (ln["y0"] > h * 0.85 and (ln["x1"] - ln["x0"]) > w * 0.8)]
    print(f"  [诊断] 产品 {pb} ；文本行 {len(lines)} 条")
    for ln in lines:
        print(f"      h={ln['h']:3d}  x:{ln['x0']}-{ln['x1']}  y:{ln['y0']}-{ln['y1']}")

    ts = tiers_of([ln["h"] for ln in lines])
    s = len(ts) <= 3
    print(f"  3 字号层级 {len(ts)} 级 {[int(t) for t in ts]}  {'✓' if s else '✗ >3'}")
    ok &= s

    bad = [ln for ln in lines
           if ln["x0"] < MARGIN or ln["y0"] < MARGIN
           or ln["x1"] > w - MARGIN or ln["y1"] > h - MARGIN]
    s = not bad
    print(f"  1 安全区 越界 {len(bad)} 条  {'✓' if s else '✗'}")
    ok &= s

    if pb:
        overl = 0
        for ln in lines:
            ix = min(ln["x1"], pb["x1"]) - max(ln["x0"], pb["x0"])
            iy = min(ln["y1"], pb["y1"]) - max(ln["y0"], pb["y0"])
            if ix > 6 and iy > 6:
                overl += 1
        s = overl == 0
        print(f"  2 不压产品 重叠 {overl} 条  {'✓' if s else '✗'}")
        ok &= s
    else:
        print("  2 不压产品 未检出产品  ✗")
        ok = False

    if TEMPLATE_MODE:
        # 模板版不一定用红色强调（参考图就有蓝调/青色系），改为检查「高饱和强调色面积」
        r_, g_, b_ = a[:, :, 0], a[:, :, 1], a[:, :, 2]
        mx = np.maximum(np.maximum(r_, g_), b_)
        accent = ((mx - np.minimum(np.minimum(r_, g_), b_)) / np.maximum(mx, 1)) > 0.28
        ar = float(accent.mean())
        s = ar >= 0.02
        print(f"  4 强调色面积 {ar*100:.1f}%（模板模式，目标 ≥2%）  {'✓' if s else '✗'}")
    else:
        ra = float(red_mask(a).mean())
        s = 0.045 <= ra <= 0.115
        print(f"  4 红块面积 {ra*100:.1f}%  {'✓' if s else '✗'}")
    ok &= s

    t = np.asarray(im.resize((200, 200), Image.LANCZOS).convert("L"), dtype=np.float32)
    contrast = float(np.percentile(t, 98) - np.percentile(t, 2))
    s = contrast > 110
    print(f"  5 200px 对比 {contrast:.0f}  {'✓' if s else '✗'}")
    ok &= s

    print("  →", "全部通过" if ok else "有项目未通过")
    return ok


def check_white(path):
    im, a = load(path)
    h, w, _ = a.shape
    ok = True
    print("\n" + "=" * 64)
    print(os.path.basename(path), f"{w}x{h}  [白底规则]")

    pure = float((a > 250).all(axis=2).mean())
    s = pure > 0.55
    print(f"  W1 纯白占比 {pure*100:.1f}%  {'✓' if s else '✗'}")
    ok &= s

    ink = float((a.mean(axis=2) < 120).mean())
    pmask = product_mask(a)
    pb = bbox(pmask)
    if MASK_MODE == "green":
        # 包装自带印刷字会占一部分，超过 4% 才算「图上加了字」
        s = ink < 0.04
        print(f"  W2 深色像素 {ink*100:.2f}%（包装印刷本身 ~1%）  {'✓' if s else '✗ 疑似加了文字'}")
    else:
        # flex 口径：产品区已经识别出来了，就看「产品区以外的深色像素」——那才是后加的字
        out_ink = float(((a.mean(axis=2) < 120) & ~pmask).mean())
        s = out_ink < 0.01
        print(f"  W2 深色像素 {ink*100:.2f}%（其中产品区外 {out_ink*100:.2f}%，flex 口径）  "
              f"{'✓' if s else '✗ 疑似加了文字'}")
    ok &= s

    if pb:
        ratio = (pb["y1"] - pb["y0"]) / h
        s = 0.68 <= ratio <= 0.88
        print(f"  W3 主体高度占比 {ratio*100:.0f}%  {'✓' if s else '✗'}")
        ok &= s
        cx = (pb["x0"] + pb["x1"]) / 2
        s = abs(cx - w / 2) < w * 0.05
        print(f"  W4 是否居中 中心x={cx:.0f}（画布 {w/2:.0f}）  {'✓' if s else '✗'}")
        ok &= s
    else:
        print("  W3/W4 未检出主体  ✗")
        ok = False

    print("  →", "全部通过" if ok else "有项目未通过")
    return ok


if __name__ == "__main__":
    d = _REST[0] if _REST else \
        r"D:\Projet with ZHAOYUAN\电商图片工作区\零外主图_v5"
    files = [os.path.join(d, f) for f in sorted(os.listdir(d))
             if f.endswith(".png") and not f.startswith("_")]
    res = {}
    for f in files:
        res[os.path.basename(f)] = check_white(f) if "白底" in f else check_main(f)
    print("\n" + "=" * 64)
    for k, v in res.items():
        print(("通过  " if v else "待修  ") + k)

