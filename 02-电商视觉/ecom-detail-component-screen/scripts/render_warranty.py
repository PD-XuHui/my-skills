# -*- coding: utf-8 -*-
"""零外 · 六重售后保障卡（800×920）

在运营那版「4重售后保障」的版式上加两条平台险种：
  正 正品保障 / 7 7天无理由 / 运 运费险 / 敏 敏敏险 / 试 免费试用 / 赔 假一赔十

用法：
  python render_warranty.py            出面膜 + 洁面两张
  python render_warranty.py mask       只出面膜
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
W, H = 800, 972

SANS = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
INK = (32, 34, 31)
GREY = (104, 118, 110)
BODY = (72, 86, 78)
Z04 = (83, 114, 106)
RED = (234, 79, 57)
WHITE = (255, 255, 255)
BORDER = (214, 228, 219)

PAD = 40
ROW_H = 112
GAP = 9


def font(size, weight="Black"):
    f = ImageFont.truetype(SANS, size)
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
    top, bot = np.array([223, 236, 229]), np.array([250, 252, 250])
    t = np.linspace(0, 1, H)[:, None, None]
    a = np.repeat(top * (1 - t) + bot * t, W, axis=1)
    return Image.fromarray(a.astype(np.uint8)).convert("RGBA")


PRODUCTS = {
    "mask": dict(
        out="保障卡_六重_面膜_800.jpg",
        reg="粤G妆网备字2026255966",
        quality_days="60",
        trial="下单送 2 片试用装，先试片装，不满意退回未拆封正装即可，一个 ID 限 1 次",
    ),
    "clean": dict(
        out="保障卡_六重_洁面_800.jpg",
        reg="粤G妆网备字2026213188",
        quality_days="15",
        trial="下单送 2 片试用装，先试小样，不满意退回未拆封正装与赠品即可，一个 ID 限 1 次",
    ),
}


def rows(p):
    return [
        ("正", "正品保障",
         f"品牌直营，备案号 {p['reg']} 可在药监局网站查验；签收 {p['quality_days']} 天内质量问题包退"),
        ("7", "7 天无理由",
         "签收 7 天内，商品完好、不影响二次销售即可申请退换；组合装按整套计价，部分退货按单品在售价折算"),
        ("运", "运费险",
         "赠送运费险，退货无需单独支付邮费（按平台规则赔付）"),
        ("敏", "敏敏险",
         "赠敏敏险，使用后出现过敏可按平台规则申请退货退款"),
        ("试", "免费试用", p["trial"]),
        ("赔", "假一赔十",
         "经平台核实为假冒商品，按订单实付金额 10 倍赔付；赔付基数不含运费与优惠券"),
    ]


def render(key):
    p = PRODUCTS[key]
    rows_ = rows(p)
    img = make_bg()
    d = ImageDraw.Draw(img, "RGBA")

    # 标题
    num = str(len(rows_))
    f_num, f_txt = font(62, "Black"), font(62, "Black")
    d.text((PAD, 26), num, font=f_num, fill=RED + (255,))
    nx = PAD + d.textlength(num, font=f_num) + 4
    d.text((nx, 26), "重售后保障", font=f_txt, fill=INK + (255,))
    d.text((PAD + 2, 106), f"从下单到用完，这 {num} 件事我们兜底",
           font=font(24, "Medium"), fill=(88, 102, 94, 255))

    y = 158
    for ch, title, desc in rows_:
        d.rounded_rectangle([PAD, y, W - PAD, y + ROW_H], radius=14, fill=WHITE + (255,))
        ic = 60
        cx0 = PAD + 22
        d.ellipse([cx0, y + (ROW_H - ic) // 2, cx0 + ic, y + (ROW_H - ic) // 2 + ic], fill=Z04 + (255,))
        f_ch = font(30 if len(ch) == 1 else 24, "Black")
        cw = d.textlength(ch, font=f_ch)
        d.text((cx0 + (ic - cw) / 2, y + (ROW_H - ic) // 2 + (ic - f_ch.size) / 2 - 4), ch,
               font=f_ch, fill=WHITE + (255,))

        tx = cx0 + ic + 20
        d.text((tx, y + 14), title, font=font(36, "Black"), fill=INK + (255,))
        max_w = W - PAD - tx - 20
        yy = y + 62
        for ln in wrap(d, desc, 19, "Regular", max_w)[:2]:
            d.text((tx, yy), ln, font=font(19, "Regular"), fill=BODY + (255,))
            yy += 27
        y += ROW_H + GAP

    fy = y - GAP + 16
    d.line([PAD, fy, W - PAD, fy], fill=BORDER + (255,), width=1)
    d.text((PAD, fy + 14), "以上承诺以商品页「服务说明」与客服答复为准；赔付与退换以平台介入结论为准。",
           font=font(15, "Regular"), fill=(112, 126, 118, 255))
    d.text((PAD, fy + 40), "咨询入口：商品页右下角「客服」", font=font(15, "Regular"), fill=(112, 126, 118, 255))

    out = os.path.join(BASE, p["out"])
    img.convert("RGB").save(out, quality=95)
    print("ok", out, (W, H))


def main():
    keys = os.sys.argv[1:] or ["mask", "clean"]
    for k in keys:
        render(k)


if __name__ == "__main__":
    main()
