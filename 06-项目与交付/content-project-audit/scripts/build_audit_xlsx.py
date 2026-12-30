# -*- coding: utf-8 -*-
"""由 audit.json 生成盘点 xlsx（6 sheet）+ 可选 md。

用法：
  py build_audit_xlsx.py --input audit.json --xlsx 盘点.xlsx [--md 盘点.md]
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

NAVY = "2A2F6B"
LIGHT = "EDEFF7"
WARN = "FCE8E6"
OK = "E6F4EA"
MID = "FFF4CE"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--md", default="")
    a = ap.parse_args()

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    with open(a.input, encoding="utf-8-sig") as f:
        D = json.load(f)

    thin = Side(style="thin", color="BFBFBF")
    BD = Border(left=thin, right=thin, top=thin, bottom=thin)
    HDR_FILL = PatternFill("solid", fgColor=NAVY)
    FILL = {"ok": PatternFill("solid", fgColor=OK),
            "warn": PatternFill("solid", fgColor=WARN),
            "mid": PatternFill("solid", fgColor=MID)}

    wb = Workbook()

    def head(ws, row, ncol, widths):
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for c in range(1, ncol + 1):
            cell = ws.cell(row=row, column=c)
            cell.fill = HDR_FILL
            cell.font = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = BD
        ws.row_dimensions[row].height = 28

    def body(ws, r0, r1, ncol, center=()):
        for r in range(r0, r1 + 1):
            for c in range(1, ncol + 1):
                cell = ws.cell(row=r, column=c)
                cell.font = Font(name="微软雅黑", size=10)
                cell.alignment = Alignment(horizontal="center" if c in center else "left",
                                           vertical="center", wrap_text=True)
                cell.border = BD

    def status_fill(text):
        t = str(text)
        if "✅" in t or "完成" in t or "已交" in t:
            return FILL["ok"]
        if "❌" in t or "无片" in t or "未交" in t:
            return FILL["warn"]
        if "⚠" in t or "待" in t:
            return FILL["mid"]
        return None

    # ---- 1 一页看完 ----
    ws = wb.active
    ws.title = "1_一页看完"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws["B2"] = "项目盘点：%s" % D.get("project", "")
    ws["B2"].font = Font(name="微软雅黑", size=18, bold=True, color="1F2430")
    ws.merge_cells("B2:E2")
    ws["B3"] = "盘点时间：%s" % D.get("asof", "")
    ws["B3"].font = Font(name="微软雅黑", size=9, color="6B7280")

    ws["B5"] = "一句话结论"
    ws["B5"].font = Font(name="微软雅黑", size=11, bold=True, color=NAVY)
    ws["B6"] = D.get("headline", "")
    ws["B6"].font = Font(name="微软雅黑", size=11, bold=True, color="C0392B")
    ws["B6"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.merge_cells("B6:E6")
    ws.row_dimensions[6].height = 52

    r = 8
    for i, h in enumerate(["维度", "数字", "说明"], 1):
        ws.cell(row=r, column=1 + i, value=h)
    head(ws, r, 3, [3, 16, 30, 60])
    r += 1
    for m in D.get("metrics", []):
        ws.cell(row=r, column=2, value=m.get("k", ""))
        ws.cell(row=r, column=3, value=m.get("v", ""))
        ws.cell(row=r, column=4, value=m.get("note", ""))
        r += 1
    body(ws, 9, max(9, r - 1), 4, center=(2, 3))

    # ---- 2 成片对账 ----
    ws = wb.create_sheet("2_成片对账")
    heads = ["任务", "类型/时长", "成片文件", "实测时长", "状态"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads), [12, 18, 30, 12, 30])
    r = 2
    for x in D.get("reconcile", []):
        vals = [x.get("task", ""), x.get("type", ""), x.get("file", ""),
                ("%ss" % x["dur"]) if x.get("dur") is not None else "—", x.get("status", "")]
        for i, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=i, value=v)
            f = status_fill(v)
            if f and i == 5:
                c.fill = f
        r += 1
    body(ws, 2, max(2, r - 1), len(heads), center=(1, 4))

    # ---- 3 待你拍板 ----
    ws = wb.create_sheet("3_待你拍板")
    heads = ["#", "待拍板事项", "背景", "不定会卡住什么", "建议", "由谁定"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads), [6, 30, 44, 36, 40, 12])
    r = 2
    for d in D.get("decisions", []):
        vals = [d.get("id", ""), d.get("item", ""), d.get("background", ""),
                d.get("blocking", ""), d.get("suggestion", ""), d.get("owner", "决策人")]
        for i, v in enumerate(vals, 1):
            ws.cell(row=r, column=i, value=v)
        r += 1
    body(ws, 2, max(2, r - 1), len(heads), center=(1, 6))

    # ---- 4 排期清单 ----
    ws = wb.create_sheet("4_排期清单")
    heads = ["优先级", "事项", "谁做", "人天", "为什么这个顺序"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads), [10, 34, 14, 10, 50])
    r = 2
    for e in D.get("effort", []):
        vals = [e.get("p", ""), e.get("item", ""), e.get("who", ""),
                e.get("days", ""), e.get("why", "")]
        for i, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=i, value=v)
            if i == 1:
                f = FILL["warn"] if str(v) == "P0" else (FILL["mid"] if str(v) == "P1" else None)
                if f is not None:
                    c.fill = f
        r += 1
    body(ws, 2, max(2, r - 1), len(heads), center=(1, 4))
    total = sum(float(e.get("days", 0) or 0) for e in D.get("effort", []))
    ws.cell(row=r, column=2, value="合计").font = Font(name="微软雅黑", size=10, bold=True)
    ws.cell(row=r, column=4, value=total).font = Font(name="微软雅黑", size=10, bold=True)

    # ---- 5 交付物台账 ----
    ws = wb.create_sheet("5_交付物台账")
    heads = ["交付物", "状态", "备注"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads), [40, 12, 50])
    r = 2
    for x in D.get("deliverables", []):
        vals = [x.get("name", ""), x.get("status", ""), x.get("note", "")]
        for i, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=i, value=v)
            f = status_fill(v)
            if f and i == 2:
                c.fill = f
        r += 1
    body(ws, 2, max(2, r - 1), len(heads), center=(2,))

    # ---- 6 口径与红线 ----
    ws = wb.create_sheet("6_口径与红线")
    ws.cell(row=1, column=1, value="统一口径与红线（任何新素材不得违反）")
    ws.cell(row=1, column=1).font = Font(name="微软雅黑", size=12, bold=True, color=NAVY)
    head(ws, 2, 1, [90])
    r = 3
    for s in D.get("spec", []):
        ws.cell(row=r, column=1, value="· " + str(s))
        r += 1
    body(ws, 3, max(3, r - 1), 1)

    os.makedirs(os.path.dirname(os.path.abspath(a.xlsx)) or ".", exist_ok=True)
    wb.save(a.xlsx)
    print("xlsx ->", a.xlsx)

    # ---- md ----
    if a.md:
        L = ["# 项目盘点｜%s\n" % D.get("project", ""),
             "> 盘点时间：%s\n" % D.get("asof", ""),
             "## 一句话结论\n", D.get("headline", ""), "",
             "## 一页看完\n", "| 维度 | 数字 | 说明 |", "|---|---|---|"]
        for m in D.get("metrics", []):
            L.append("| %s | %s | %s |" % (m.get("k", ""), m.get("v", ""), m.get("note", "")))
        L += ["", "## 工作线现状\n", "| 工作线 | 状态 | 说明 |", "|---|---|---|"]
        for x in D.get("lines", []):
            L.append("| %s | %s | %s |" % (x.get("name", ""), x.get("status", ""), x.get("note", "")))
        L += ["", "## 成片对账\n", "| 任务 | 类型 | 成片 | 实测 | 状态 |", "|---|---|---|---|---|"]
        for x in D.get("reconcile", []):
            L.append("| %s | %s | %s | %s | %s |" % (
                x.get("task", ""), x.get("type", ""), x.get("file", ""),
                ("%ss" % x["dur"]) if x.get("dur") is not None else "—", x.get("status", "")))
        L += ["", "## 待拍板\n", "| # | 事项 | 卡住什么 | 建议 |", "|---|---|---|---|"]
        for d in D.get("decisions", []):
            L.append("| %s | %s | %s | %s |" % (d.get("id", ""), d.get("item", ""),
                                                d.get("blocking", ""), d.get("suggestion", "")))
        L += ["", "## 精力分配\n", "| 优先级 | 事项 | 谁做 | 人天 | 理由 |", "|---|---|---|---|---|"]
        for e in D.get("effort", []):
            L.append("| %s | %s | %s | %s | %s |" % (e.get("p", ""), e.get("item", ""),
                                                     e.get("who", ""), e.get("days", ""), e.get("why", "")))
        L.append("| | **合计** | | **%.2f** | |" % total)
        L += ["", "## 风险（按后果排序）\n", "| # | 风险 | 后果 | 对策 |", "|---|---|---|---|"]
        for x in D.get("risks", []):
            L.append("| %s | %s | %s | %s |" % (x.get("id", ""), x.get("risk", ""),
                                                x.get("consequence", ""), x.get("action", "")))
        L += ["", "## 交付物台账\n", "| 交付物 | 状态 | 备注 |", "|---|---|---|"]
        for x in D.get("deliverables", []):
            L.append("| %s | %s | %s |" % (x.get("name", ""), x.get("status", ""), x.get("note", "")))
        with open(a.md, "w", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")
        print("md ->", a.md)

    print("sheets:", wb.sheetnames)


if __name__ == "__main__":
    main()
