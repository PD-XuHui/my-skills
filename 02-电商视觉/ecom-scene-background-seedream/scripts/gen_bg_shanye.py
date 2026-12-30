# -*- coding: utf-8 -*-
"""零外面膜 · 山野系电商主图背景（Seedream 批量）

参考：运营给的山野外景主图（苔石台面 + 层叠远山 + 晨雾 + 绿色虚化前景）。
本脚本只出**纯背景**：无产品、无文字、无水印，中部台面留出产品位，上方留出标题位。

用法：
  python gen_bg_shanye.py            # 全部 5 张
  python gen_bg_shanye.py 01 03      # 只跑指定编号
  python gen_bg_shanye.py --size 2048x2048
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(BASE)
spec = importlib.util.spec_from_file_location("sd", os.path.join(WS, "_tools", "seedream_gen.py"))
sd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sd)

OUTDIR = BASE
os.makedirs(OUTDIR, exist_ok=True)

# 统一尾巴：锁死"纯背景"这件事，避免模型自作主张加产品/文字
TAIL = (
    "，纯背景，画面里没有任何产品、包装、瓶罐、面膜袋，没有任何文字、字母、数字、logo、水印，"
    "没有人物、手、皮肤，中部与上方留出大面积干净留白供后期放产品与标题，"
    "1:1 正方形构图，商业化妆品广告摄影质感，浅景深，柔和高动态，超清晰细节，"
    "低饱和雾绿配色，只有苔绿、石灰青、雾白，不要暖黄、不要蓝紫"
)

SCENES = {
    "01": "清晨山野薄雾中的电商产品主图背景：远处层层叠叠的青灰色山峦被薄雾柔化，天光从左上斜射，"
          "下方是一块深色湿润的天然苔石台面（粗糙石纹、零星苔藓与蕨类边缘虚化），台面平整处留给产品摆放，"
          "晨雾在光里形成柔和光束",
    "02": "雨后山林中的产品主图背景：近景一块布满苔藓与地衣的青灰色石头，表面有细密水珠与浅浅水痕，"
          "背景是虚化的深绿竹林与雾气，侧逆光勾勒石头轮廓，空气湿润通透，石头顶部平整留出产品位",
    "03": "山涧溪流边的产品主图背景：浅浅的溪水漫过平整石板，水面有细碎涟漪与柔和高光，"
          "背景是虚化的湿润山谷与飘散水汽，晨光从右后方穿入，石板中央留给产品，氛围清凉补水",
    "04": "林间晨光的产品主图背景：阳光穿过树叶在青灰色石板台面上洒下斑驳光斑，"
          "前景是虚化的蕨类叶片，背景是深邃的墨绿树林与薄雾，石板平整处留出产品位，安静高级",
    "05": "东方审美的产品主图背景：一面青灰色石灰石墙，被竹叶的影子斑驳切割（影子来自画外竹枝），"
          "墙根处有一条浅色石台，墙与台面过渡柔和，整体像清晨的庭院一角，大面积留白",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("only", nargs="*")
    ap.add_argument("--size", default="2048x2048")
    ap.add_argument("--model", default=sd.DEFAULT_MODEL)
    a = ap.parse_args()

    keys = a.only or sorted(SCENES)
    for k in keys:
        prompt = SCENES[k] + TAIL
        out = os.path.join(OUTDIR, f"山野背景_{k}_{a.size.replace('x', 'x')}.jpg")
        try:
            sd.gen(prompt, out, model=a.model, size=a.size)
        except SystemExit as e:
            print(f"[fail] {k}: {e}")
            continue
    print("done ->", OUTDIR)


if __name__ == "__main__":
    main()
