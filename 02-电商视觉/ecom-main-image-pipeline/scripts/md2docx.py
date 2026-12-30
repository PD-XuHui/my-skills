# -*- coding: utf-8 -*-
"""把方案 Markdown 转成排版好的 DOCX（标题/表格/列表/代码块/引用都处理）。"""
import re
import sys
import os

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = sys.argv[1]
OUT = sys.argv[2]

doc = Document()
s = doc.sections[0]
s.page_width, s.page_height = Cm(21.0), Cm(29.7)
s.left_margin = s.right_margin = Cm(2.0)
s.top_margin = s.bottom_margin = Cm(1.9)
st = doc.styles["Normal"]
st.font.name = "微软雅黑"
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
st.paragraph_format.line_spacing = 1.45
st.paragraph_format.space_after = Pt(4)


def setf(run, size=10.5, bold=None, color=None, mono=False):
    name = "Consolas" if mono else "微软雅黑"
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = color


def shade(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def inline(p, text, size=10.5, base_color=None):
    """处理 **粗体** 与 `代码`。"""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            setf(p.add_run(part[2:-2]), size, True, base_color)
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            setf(r, size - 0.5, None, RGBColor(0x99, 0x44, 0x33), mono=True)
        else:
            setf(p.add_run(part), size, None, base_color)


def add_table(rows):
    header = [c.strip() for c in rows[0].strip("|").split("|")]
    body = []
    for line in rows[1:]:
        if re.match(r"^\|[\s:\-|]+\|$", line.strip()):
            continue
        body.append([c.strip() for c in line.strip().strip("|").split("|")])
    n = len(header)
    tb = doc.add_table(rows=1, cols=n)
    tb.style = "Table Grid"
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tb.autofit = True
    for i, h in enumerate(header):
        c = tb.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        setf(r, 9, True, RGBColor(0xFF, 0xFF, 0xFF))
        tcPr = c._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "2F4F3E")
        tcPr.append(shd)
    for row in body:
        cells = tb.add_row().cells
        trPr = tb.rows[-1]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for i in range(n):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.2
            inline(p, row[i] if i < len(row) else "", 8.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


lines = open(SRC, encoding="utf-8").read().splitlines()
BASE_DIR = os.path.dirname(os.path.abspath(SRC))
i = 0
while i < len(lines):
    ln = lines[i]
    s_ = ln.strip()

    m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s_)
    if m_img:
        rel = m_img.group(2)
        alt = m_img.group(1)
        p_img = rel if os.path.isabs(rel) else os.path.join(BASE_DIR, rel)
        m_w = re.search(r"w=([\d.]+)", alt)
        w_cm = float(m_w.group(1)) if m_w else 16.5
        if os.path.exists(p_img):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            try:
                p.add_run().add_picture(p_img, width=Cm(w_cm))
            except Exception:
                pass
        i += 1
        continue

    if s_.startswith("```"):
        i += 1
        buf = []
        while i < len(lines) and not lines[i].strip().startswith("```"):
            buf.append(lines[i])
            i += 1
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.3)
        for t in buf:
            r = p.add_run(t)
            setf(r, 9, None, RGBColor(0x33, 0x33, 0x33), mono=True)
            r.add_break()
        shade(p, "F4F6F5")
        i += 1
        continue

    if s_.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            rows.append(lines[i])
            i += 1
        add_table(rows)
        continue

    if s_.startswith("# "):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        setf(p.add_run(s_[2:]), 20, True)
        i += 1
        continue

    if s_.startswith("## "):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        setf(p.add_run(s_[3:]), 14, True, RGBColor(0x2F, 0x4F, 0x3E))
        pPr = p._p.get_or_add_pPr()
        bd = OxmlElement("w:pBdr")
        bt = OxmlElement("w:bottom")
        bt.set(qn("w:val"), "single")
        bt.set(qn("w:sz"), "8")
        bt.set(qn("w:space"), "2")
        bt.set(qn("w:color"), "A8C4A2")
        bd.append(bt)
        pPr.append(bd)
        i += 1
        continue

    if s_.startswith("### "):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        setf(p.add_run(s_[4:]), 11.5, True, RGBColor(0x2F, 0x4F, 0x3E))
        i += 1
        continue

    if s_.startswith("> "):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.35)
        inline(p, s_[2:], 10)
        shade(p, "FBF7EC")
        i += 1
        continue

    if s_ in ("---", "***", "___"):
        p = doc.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        bd = OxmlElement("w:pBdr")
        bt = OxmlElement("w:bottom")
        bt.set(qn("w:val"), "single")
        bt.set(qn("w:sz"), "4")
        bt.set(qn("w:space"), "1")
        bt.set(qn("w:color"), "DDE5DF")
        bd.append(bt)
        pPr.append(bd)
        i += 1
        continue

    m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", ln)
    if m:
        p = doc.add_paragraph(style="List Bullet" if m.group(2) in "-*" else "List Number")
        inline(p, m.group(3))
        i += 1
        continue

    if not s_:
        i += 1
        continue

    p = doc.add_paragraph()
    inline(p, s_)
    i += 1

doc.save(OUT)
print("输出:", OUT, os.path.getsize(OUT))
