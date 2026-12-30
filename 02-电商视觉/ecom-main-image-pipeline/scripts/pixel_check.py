# -*- coding: utf-8 -*-
"""像素级体检：记录每个产品贴图的真实 alpha 蒙版，检查文字模块盒子里落进了多少产品像素。

bbox 体检只看外框，会误判（产品外框大、实际形状窄）。
这里直接按贴图的 alpha 算：文字盒内产品 alpha 覆盖率 > 3% 判 FAIL。
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_layouts as R  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
_orig_product = R.product
placed = []


def spy_product(base, name, height, center, op=0.55, squash=0.09, sh=True):
    box = _orig_product(base, name, height, center, op=op, squash=squash, sh=sh)
    # 复算一次缩放后尺寸，重建 alpha
    src = R.load_product(name)
    w = int(src.width * height / src.height)
    cx = (box[0] + box[2]) / 2
    cy = (box[1] + box[3]) / 2
    alpha = src.split()[-1].resize((w, height), Image.LANCZOS)
    placed.append({"alpha": np.asarray(alpha) > 40, "x": int(box[0]), "y": int(box[1]),
                   "w": box[2] - box[0], "h": box[3] - box[1], "name": name})
    return box


R.product = spy_product

lines = []
bad = 0
for fn, title, func, note in R.LAYOUTS:
    placed.clear()
    mods = []
    func(mods)
    texts = [m for m in mods if "产品" not in m[4]]
    issues = []
    for m in texts:
        x0, y0, x1, y1 = (max(0, int(v)) for v in m[:4])
        area = max(1, (x1 - x0) * (y1 - y0))
        cov = 0
        for p in placed:
            ax0, ay0 = max(x0, p["x"]), max(y0, p["y"])
            ax1, ay1 = min(x1, p["x"] + p["w"]), min(y1, p["y"] + p["h"])
            if ax1 <= ax0 or ay1 <= ay0:
                continue
            sub = p["alpha"][ay0 - p["y"]:ay1 - p["y"], ax0 - p["x"]:ax1 - p["x"]]
            cov += int(sub.sum())
        ratio = cov / area
        if ratio > 0.03:
            issues.append(f"{m[4]} 被产品压住 {ratio:.1%}")
    if issues:
        bad += 1
        lines.append(f"[{fn}] FAIL " + "；".join(issues))
    else:
        lines.append(f"[{fn}] PASS（文字盒 {len(texts)} 个，产品 {len(placed)} 件）")

txt = "\n".join(lines) + f"\n\n压字版式 {bad} 套"
open(os.path.join(BASE, "pixel_check_report.txt"), "w", encoding="utf-8").write(txt)
print("written pixel_check_report.txt")
