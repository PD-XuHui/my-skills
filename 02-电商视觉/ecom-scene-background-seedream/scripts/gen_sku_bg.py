# -*- coding: utf-8 -*-
"""六条链接 · 带产品数量的背景生成（Seedream 5.5）

与之前"纯背景 + 后期贴产品"不同：这一版把**产品数量与摆法写进提示词**，让模型连产品一起画。
风险见 `_带产品提示词.md`：AI 画的包装文字/logo 不可控，建议先把包装说成"哑光纯色、无任何文字"。

用法：
  python gen_sku_bg.py            # 全出（6 条，约 1 元）
  python gen_sku_bg.py L3 G2      # 只出指定几条
"""
from __future__ import annotations

import importlib.util
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(BASE)
spec = importlib.util.spec_from_file_location("sd", os.path.join(WS, "_tools", "seedream_gen.py"))
sd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sd)

OUT = os.path.join(BASE, "带产品底图")
os.makedirs(OUT, exist_ok=True)

# ── 商品描述（统一说法，模型对"哑光纯色无字"这类描述服从度最高）
BOX = "方形长方体面膜纸盒，哑光浅豆绿，正面朝前略微 15 度侧转，盒盖平齐，表面为纯色磨砂材质"
TUBE = "细长软管装洁面乳，哑光浅灰绿，黑色旋盖，管身平直无褶皱，表面为纯色磨砂材质"

# ── 统一尾巴（数量 + 禁用项 + 版式留白）
TAIL = (
    "；画面里只有上述数量的商品，不要多画也不要少画，商品之外没有任何其他瓶罐、袋子或道具；"
    "商品包装表面为哑光纯色，不出现任何文字、字母、数字、logo、条码、图案；"
    "画面中没有人物、没有手；顶部五分之一区域保持场景的自然延伸（后期会叠加品牌标题），画面里不要出现任何白色条带、白色色块或渐变蒙版，左下区域避免放主体商品（后期叠加信息面板）；"
    "商品稳稳立在平整石面上，底部有自然的接触阴影，不悬空；1:1 正方形构图，商业化妆品广告摄影质感，浅景深，柔和的自然侧光，"
    "低饱和雾绿配色，只有苔绿、石灰青、雾白，不要暖黄、不要蓝紫；无水印"
)

SCENES = {
    # 面膜 12 片：1 盒
    "L1": (f"清晨山野，远处层叠青灰山峦被薄雾柔化，天光从左上斜射；前景是一块深色湿润的天然苔石台面，"
           f"台面平整处竖立着 1 盒面膜 {BOX}") ,
    # 面膜 30 片：3 盒
    "L3": ("雨后竹林，背景是虚化的深绿竹竿与雾气，近景一块布满苔藓的青灰石头，石头湿漉并带细密水珠；"
           f"石面上并列着 3 盒同款面膜 {BOX}，前右后左递减错落，整体呈品字形"),
    # 洁面 1 支
    "G1": ("林间晨光，阳光穿过树叶在青灰色石板台面上洒下斑驳光斑，前景是虚化的蕨类叶片，背景是深邃墨绿的树林与薄雾；"
           f"石板平整处竖立着 1 支洁面乳 {TUBE}"),
    # 洁面 2 支
    "G2": ("山涧溪流边，浅浅溪水漫过平整石板，水面有细碎涟漪与柔和高光，背景是虚化的湿润山谷与水汽，晨光从右后方穿入；"
           f"石板上并排立着 2 支同款洁面乳 {TUBE}，左前右后略微错开，间距约一支宽"),
    # 洁面 1 支 + 面膜 1 盒
    "G3": ("清晨庭院一角，一面青灰石灰石墙，墙上有画外竹枝投下的斑驳叶影，墙根是一条浅色石台；"
           f"石台上放着 1 支洁面乳 {TUBE} 和 1 盒面膜 {BOX}，洁面在左、面膜盒在右并略微靠后"),
    # 面膜 15 片（主推已定稿，留着备选）
    "L2": ("晨雾中的山野，晨光在薄雾里形成柔和光束，前景苔石台面；"
           f"台面上放着 1 盒面膜 {BOX} 与 2 片同款单片面膜袋（薄片小袋，哑光浅豆绿），盒在右后、两片在左前斜靠"),
}


def main():
    only = [a for a in sys.argv[1:] if a in SCENES] or list(SCENES)
    size = "2048x2048"
    for k in only:
        prompt = SCENES[k] + TAIL
        out = os.path.join(OUT, f"{k}_带产品_{size}.jpg")
        try:
            sd.gen(prompt, out, size=size)
        except SystemExit as e:
            print(f"[fail] {k}: {e}")


if __name__ == "__main__":
    main()
