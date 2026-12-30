# -*- coding: utf-8 -*-
"""零外 · 检测报告展示板 · PPTX（1248×2048）

3 页：
  1 面膜 · 检测报告（舒缓功效评价 + 厂内成品检验）
  2 洁面 · 检测报告（省中药所理化卫生 + 市微生物所苯酚）
  3 报告清单与使用口径（内部）

版式：暖纸 + 墨 + 铜，避开绿/蓝两套幕布色。
用法：python make_test_report_pptx.py
"""
from __future__ import annotations

import os

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

BASE = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(BASE, "_refs")
OUT = os.path.join(BASE, "零外_检测报告展示板_1248x2048.pptx")

PX = 9525
SANS = "微软雅黑"
SERIF = "宋体"

W, H = 1248, 2048

INK = RGBColor(0x2B, 0x27, 0x24)
INK_SOFT = RGBColor(0x6B, 0x61, 0x57)
GREY = RGBColor(0x96, 0x8C, 0x7E)
LINE = RGBColor(0xD8, 0xCB, 0xB8)
COPPER = RGBColor(0x92, 0x64, 0x42)
PAPER_TOP = RGBColor(0xFD, 0xF9, 0xF3)
PAPER_BOT = RGBColor(0xEE, 0xE6, 0xD7)
WHITE = RGBColor(0xFF, 0xFD, 0xF9)


def px(v):
    return Emu(int(v * PX))


def set_font(run, size, bold=False, color=INK, name=SANS):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = color
    f.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", name)


def textbox(slide, x, y, w, h, lines, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=None):
    box = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, (text, size, bold, color, fname) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.line_spacing = spacing
        r = p.add_run()
        r.text = text
        set_font(r, size, bold, color, fname)
    return box


def shape(slide, x, y, w, h, fill, shape_type=MSO_SHAPE.RECTANGLE, adj=None,
          grad_to=None, line=None, line_w=1.0):
    s = slide.shapes.add_shape(shape_type, px(x), px(y), px(w), px(h))
    if adj is not None:
        try:
            s.adjustments[0] = adj
        except Exception:
            pass
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        if grad_to is not None:
            s.fill.gradient()
            st = s.fill.gradient_stops
            st[0].color.rgb = fill
            st[0].position = 0.0
            st[1].color.rgb = grad_to
            st[1].position = 1.0
            s.fill.gradient_angle = 90
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    sp = s._element
    st = sp.find(qn("p:style"))
    if st is not None:
        sp.remove(st)
    s.shadow.inherit = False
    return s


def bg(slide):
    shape(slide, 0, 0, W, H, PAPER_TOP, grad_to=PAPER_BOT)


def add_page_image(slide, path, x, y, h, frame=True):
    """按高度放置报告页图片，并按比例算宽度。"""
    im = Image.open(path)
    w = int(h * im.width / im.height)
    if frame:
        shape(slide, x - 6, y - 6, w + 12, h + 12, WHITE, line=LINE, line_w=1.0)
    slide.shapes.add_picture(path, px(x), px(y), px(w), px(h))
    return w


def board(prs, product, summary, cards, pages, facts, note, footer):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)

    # 眉标 + 标题
    shape(s, 96, 84, 34, 12, COPPER)
    textbox(s, 148, 72, 500, 34, [("检测报告", 26, False, COPPER, SANS)])
    textbox(s, 96, 128, 1060, 96, [(product, 58, True, INK, SERIF)])

    # 结论条
    shape(s, 96, 250, W - 192, 128, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.10, line=LINE)
    textbox(s, 132, 272, 300, 36, [("检验结论", 19, False, INK_SOFT, SANS)])
    textbox(s, 132, 310, W - 264, 52, [(summary, 32, True, INK, SANS)])

    # 报告卡
    cy = 404
    for c in cards:
        shape(s, 96, cy, W - 192, 148, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.09, line=LINE)
        textbox(s, 130, cy + 20, 900, 30, [(c["name"], 20, True, INK, SANS)])
        textbox(s, 130, cy + 56, 920, 26, [(c["org"], 15, False, INK_SOFT, SANS)])
        textbox(s, 130, cy + 88, 920, 24, [(c["no"], 14, False, GREY, SANS)])
        textbox(s, 130, cy + 114, 920, 24, [(c["date"], 13, False, GREY, SANS)])
        cy += 162

    # 双页缩略：按可用宽度算尺寸
    n = len(pages)
    gap = 36
    avail = W - 192
    tw = (avail - gap * (n - 1)) / n
    im0 = Image.open(pages[0])
    th = tw * im0.height / im0.width
    max_h = 1880 - (cy + 24)
    if th > max_h:
        th = max_h
        tw = th * im0.width / im0.height
    total = tw * n + gap * (n - 1)
    x = (W - total) / 2
    py = cy + 24
    for p in pages:
        add_page_image(s, p, x, py, th)
        x += tw + gap

    # 要点说明
    ny = py + th + 36
    textbox(s, 96, ny, W - 192, 70,
            [(note, 16, False, INK_SOFT, SANS)], spacing=1.45)

    # 数据条
    fy = ny + 84
    fw = (avail - 24 * (len(facts) - 1)) / len(facts)
    for i, (k, v) in enumerate(facts):
        fx = 96 + i * (fw + 24)
        shape(s, fx, fy, fw, 116, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.10, line=LINE)
        textbox(s, fx + 18, fy + 20, fw - 36, 26, [(k, 13, False, GREY, SANS)])
        textbox(s, fx + 18, fy + 52, fw - 36, 44, [(v, 22, True, INK, SANS)])

    # 页脚
    textbox(s, 96, H - 96, W - 192, 26, [(footer, 14, False, GREY, SANS)])
    textbox(s, 96, H - 64, W - 192, 26,
            [("零外 LINGWAI · 结论以报告原件为准，完整报告可按需提供", 13, False, GREY, SANS)])
    return s


def notes_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    shape(s, 96, 84, 34, 12, COPPER)
    textbox(s, 148, 72, 500, 34, [("内部说明", 26, False, COPPER, SANS)])
    textbox(s, 96, 132, 1050, 80, [("报告清单与使用口径", 58, True, INK, SERIF)])

    rows = [
        ("面膜 · 舒缓功效评价", "赛斯检测 SS-SY-20260811081 · 2026-08-15 · 委托方 广东伊美生物科技"),
        ("面膜 · 成品检验", "广东伊美生物科技 · 批号 20260922A · 2026-09-30 · 结论 合格（pH 6.5、菌落 <10 CFU/g）"),
        ("洁面 · 理化卫生", "广东省中药研究所检测中心 2026070601C001-01 · 依据 GB/T 29680-2013 · 2026-07-29 · 所检项目符合标准规定"),
        ("洁面 · 苯酚", "广州市微生物研究所集团 RH2026007299 · 2026-08-01 · 苯酚 未检出"),
        ("洁面 · 其他（未上图）", "2026070601C001-02 / S002-02 / GF01102026312755，可按需补充"),
    ]
    y = 268
    for k, v in rows:
        shape(s, 96, y, W - 192, 150, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.06, line=LINE)
        textbox(s, 132, y + 26, 980, 32, [(k, 19, True, INK, SANS)])
        textbox(s, 132, y + 66, 1000, 64, [(v, 14, False, INK_SOFT, SANS)], spacing=1.35)
        y += 166

    y += 20
    textbox(s, 96, y, W - 192, 40, [("三条使用口径", 22, True, COPPER, SANS)])
    lines = [
        "① 图上只陈述「报告编号 + 检验结论 + 日期」，不写「权威认证」「官方指定」这类背书语。",
        "② 检测机构声明中普遍含「不得用于商业广告、评优及宣传」，展示时以「可查验」为口径，不做卖点放大。",
        "③ 报告仅对送检样品负责；样品名称、批号必须与所售商品一致，换批要换报告。",
    ]
    yy = y + 52
    for t in lines:
        textbox(s, 96, yy, W - 192, 40, [(t, 15, False, INK_SOFT, SANS)], spacing=1.4)
        yy += 46


def main():
    prs = Presentation()
    prs.slide_width = px(W)
    prs.slide_height = px(H)

    board(
        prs,
        product="零外 舒缓保湿面膜",
        summary="舒缓功效评价完成 · 成品检验合格",
        cards=[
            dict(name="舒缓功效评价", org="赛斯检测（广州赛斯检测技术有限公司）",
                 no="报告编号 SS-SY-20260811081", date="签发日期 2026-08-15"),
            dict(name="成品检验报告", org="广东伊美生物科技有限公司 品质部",
                 no="生产批号 20260922A · 规格 28ml×10 片", date="2026-09-25 检验 / 09-30 报告 · 结论 合格"),
        ],
        pages=[os.path.join(REFS, "面膜_舒缓功效_封面.png"),
               os.path.join(REFS, "面膜_成品检验_页1.png")],
        facts=[("pH（25℃）", "6.5"), ("菌落总数", "<10 CFU/g"), ("霉菌酵母", "<10 CFU/g"), ("耐热 / 耐寒", "通过")],
        note="第三方评价：舒缓功效评价由赛斯检测出具；厂内成品检验对 4021 盒同批产品取样 2 盒，感官、理化、卫生、净含量与标识全部合格。",
        footer="报告仅对送检样品负责；图中为报告原件页面，可核对编号与盖章",
    )

    board(
        prs,
        product="零外 舒润清透氨基酸洁面乳",
        summary="所检项目符合标准规定 · 苯酚未检出",
        cards=[
            dict(name="理化与卫生指标", org="广东省中药研究所检测中心",
                 no="报告编号 2026070601C001-01 · 依据 GB/T 29680-2013",
                 date="收样 2026-07-24 / 签发 2026-07-29 · 结论 符合标准规定"),
            dict(name="苯酚专项", org="广州市微生物研究所集团股份有限公司（CNAS L0823）",
                 no="报告编号 RH2026007299 · 苯酚 未检出（限值 不得检出）",
                 date="收样 2026-07-27 / 签发 2026-08-01"),
        ],
        pages=[os.path.join(REFS, "洁面_中药所_结论页.png"),
               os.path.join(REFS, "洁面_苯酚_数据页.png")],
        facts=[("苯酚", "未检出"), ("检验依据", "GB/T 29680"), ("感官 · 理化 · 卫生", "符合"), ("批号", "LCJG23LU23")],
        note="理化与卫生指标由广东省中药研究所检测中心按 GB/T 29680-2013 与《化妆品安全技术规范》判定；另由广州市微生物研究所集团出具苯酚专项，结果未检出。",
        footer="报告仅对送检样品负责；样品名称与批号（LCJG23LU23）须与所售批次一致",
    )

    notes_slide(prs)

    # 备注
    for i, s in enumerate(prs.slides, 1):
        if i <= 2:
            s.notes_slide.notes_text_frame.text = (
                "检测报告展示板\n"
                "1. 图片为报告原件页面，勿裁切掉报告编号与公章。\n"
                "2. 结论文字必须与报告原文一致，不要改写。\n"
                "3. 机构声明通常含「不得用于商业广告」，图上以「可查验」为口径。\n"
                "4. 换批次后需替换为对应批号的报告。"
            )

    prs.save(OUT)
    print("ok", OUT)


if __name__ == "__main__":
    main()
