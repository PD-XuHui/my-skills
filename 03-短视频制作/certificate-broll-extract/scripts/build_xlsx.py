# -*- coding: utf-8 -*-
"""由 manifest.json 生成拆解表 xlsx（5 个 sheet）。

用法：
  py build_xlsx.py --manifest out/manifest.json --out out/拆解表.xlsx [--title "项目名"]
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

GREEN = "DFF3E8"
YELLOW = "FFF4DC"
RED = "FBE0DE"
HEAD = "1F2430"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="证书 B-roll 素材拆解表")
    a = ap.parse_args()

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    with open(a.manifest, encoding="utf-8") as f:
        man = json.load(f)
    pages = man.get("pages", {})
    zones = man.get("zones", [])
    plans = man.get("insert_plans", [])

    thin = Side(style="thin", color="D0D5DD")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    FILL = {"green": PatternFill("solid", fgColor=GREEN),
            "yellow": PatternFill("solid", fgColor=YELLOW),
            "red": PatternFill("solid", fgColor=RED)}
    SUB = PatternFill("solid", fgColor="EFF2F7")

    wb = Workbook()

    def head(ws, row, ncol):
        for c in range(1, ncol + 1):
            cell = ws.cell(row=row, column=c)
            cell.fill = PatternFill("solid", fgColor=HEAD)
            cell.font = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border
        ws.row_dimensions[row].height = 28

    def body(ws, r0, r1, ncol, size=9):
        for r in range(r0, r1 + 1):
            for c in range(1, ncol + 1):
                cell = ws.cell(row=r, column=c)
                cell.font = Font(name="微软雅黑", size=size)
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                cell.border = border

    # ---- 01 总览 ----
    ws = wb.active
    ws.title = "01 总览"
    ws.sheet_view.showGridLines = False
    ws["A1"] = a.title
    ws["A1"].font = Font(name="微软雅黑", size=16, bold=True, color=HEAD)
    ws["A2"] = "共 %d 份证书｜可裁切帧 %d 个（红框不产出）" % (len(pages), len(zones))
    ws["A2"].font = Font(name="微软雅黑", size=9, color="6B7280")

    heads = ["编号", "证书（专利号）", "发明名称", "专利权人（第三方，勿特写）",
             "授权公告号 / 授权日", "画质/水印", "绿框", "黄框", "红框"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=4, column=i, value=h)
    head(ws, 4, len(heads))
    r = 5
    for cert, meta in pages.items():
        g = len([z for z in zones if z["cert"] == cert and z["level"] == "green"])
        y = len([z for z in zones if z["cert"] == cert and z["level"] == "yellow"])
        rd = len([z for z in zones if z["cert"] == cert and z["level"] == "red"])
        vals = [cert, "%s %s" % (meta.get("short", ""), meta.get("patent_no", "")),
                meta.get("title", ""), meta.get("owner", ""),
                "%s / %s" % (meta.get("pub_no", ""), meta.get("grant_date", "")),
                meta.get("wm", ""), g, y, rd]
        for i, v in enumerate(vals, 1):
            ws.cell(row=r, column=i, value=v)
        r += 1
    body(ws, 5, max(5, r - 1), len(heads))
    for i, w in enumerate([7, 34, 40, 30, 26, 26, 7, 7, 7], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # ---- 02 区域清单 ----
    ws = wb.create_sheet("02 区域清单")
    heads = ["证书", "区域", "等级", "区域名", "用途", "口播", "建议时长", "坐标(200dpi)", "备注"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads))
    for i, z in enumerate(zones, 2):
        vals = [z["cert"], z["zid"], z["level_label"], z.get("name", ""), z.get("usage", ""),
                z.get("vo", ""), z.get("dur", ""), str(z["box_200dpi"]), z.get("note", "")]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=i, column=j, value=v)
            if z["level"] in FILL:
                c.fill = FILL[z["level"]]
    body(ws, 2, len(zones) + 1, len(heads))
    for i, w in enumerate([8, 8, 12, 24, 20, 24, 10, 26, 40], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:I%d" % (len(zones) + 1)

    # ---- 03 插入点位 ----
    ws = wb.create_sheet("03 插入点位")
    heads = ["镜头组", "适用档位", "镜数", "镜序（区域编号 → 等级）", "合计时长"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads))
    idx = {z["zid"]: z for z in zones}
    for i, p in enumerate(plans, 2):
        seq = []
        secs = 0.0
        for zid in p.get("seq", []):
            z = idx.get(zid)
            seq.append("%s(%s)" % (zid, z["level_label"] if z else "缺"))
            if z and z.get("dur"):
                try:
                    secs += float(str(z["dur"]).replace("s", "").replace("≤", ""))
                except ValueError:
                    pass
        vals = [p.get("name", ""), p.get("target", ""), len(p.get("seq", [])),
                " → ".join(seq), "%.1fs" % secs]
        for j, v in enumerate(vals, 1):
            ws.cell(row=i, column=j, value=v)
    body(ws, 2, len(plans) + 1, len(heads))
    for i, w in enumerate([26, 18, 8, 52, 12], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # ---- 04 素材台账 ----
    ws = wb.create_sheet("04 素材台账")
    heads = ["裁切文件", "证书", "区域", "等级", "内容", "用途", "口播", "时长", "像素", "专利号"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads))
    for i, z in enumerate(zones, 2):
        vals = [z.get("crop_file", ""), z["cert"], z["zid"], z["level_label"], z.get("name", ""),
                z.get("usage", ""), z.get("vo", ""), z.get("dur", ""),
                "%dx%d" % tuple(z.get("crop_px", [0, 0])), z.get("patent_no", "")]
        for j, v in enumerate(vals, 1):
            ws.cell(row=i, column=j, value=v)
    body(ws, 2, len(zones) + 1, len(heads))
    for i, w in enumerate([38, 8, 8, 12, 24, 20, 24, 10, 12, 22], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:J%d" % (len(zones) + 1)

    # ---- 05 禁区对照 ----
    ws = wb.create_sheet("05 禁区对照")
    heads = ["证书", "区域", "禁区内容", "为什么不能露", "处理方式"]
    for i, h in enumerate(heads, 1):
        ws.cell(row=1, column=i, value=h)
    head(ws, 1, len(heads))
    r = 2
    for z in [x for x in zones if x["level"] == "red"]:
        vals = [z["cert"], z["zid"], z.get("name", ""), z.get("note", ""),
                "不特写；必须经过时用景深虚化或手部遮挡"]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=j, value=v)
            c.fill = FILL["red"]
        r += 1
    body(ws, 2, max(2, r - 1), len(heads))
    for i, w in enumerate([8, 8, 30, 46, 38], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb.save(a.out)
    print("xlsx ->", a.out)
    print("sheets:", wb.sheetnames)


if __name__ == "__main__":
    main()
