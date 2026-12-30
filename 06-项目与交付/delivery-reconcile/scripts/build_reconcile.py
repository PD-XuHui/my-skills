# -*- coding: utf-8 -*-
"""由 probe.json + 任务表生成对账表（md + 可选 xlsx）。

用法：
  py build_reconcile.py --probe probe.json --tasks tasks.csv --out 对账表.md [--xlsx 对账表.xlsx]
                        [--stale-words stale.json] [--tolerance 1.5]

任务表列：任务ID, 目标时长, 类型（可选）, 成片文件（可选，指定则不做文件名推断）
"""
import argparse
import csv
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

STATUS_OK = "✅ 有片"
STATUS_SHORT = "⚠ 时长不符"
STATUS_STALE = "⚠ 需重剪"
STATUS_MISSING = "❌ 无片"
STATUS_DUP = "❓ 重复导出"


def load_stale(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig") as f:
        raw = f.read()
    return [w.strip() for w in re.split(r"[\n,，、]", raw) if w.strip()]


def guess_task(name):
    """从文件名前缀推断任务号：1-1.mp4 → 1；任务7_xxx.mp4 → 7。"""
    m = re.match(r"^\D*?(\d+)", name)
    return int(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--xlsx", default="")
    ap.add_argument("--stale-words", default="")
    ap.add_argument("--tolerance", type=float, default=1.5)
    ap.add_argument("--big-gap", type=float, default=10.0)
    a = ap.parse_args()

    with open(a.probe, encoding="utf-8-sig") as f:
        probe = json.load(f)
    files = probe.get("files", probe if isinstance(probe, list) else [])
    with open(a.tasks, encoding="utf-8-sig", newline="") as f:
        tasks = list(csv.DictReader(f))
    stale = load_stale(a.stale_words)

    # 建立任务 → 成片列表
    by_task = {}
    for fp in files:
        name = fp.get("name", "")
        if a.stale_words is None:
            pass
        tid = guess_task(name)
        if tid is None:
            continue
        by_task.setdefault(tid, []).append(fp)

    rows = []
    for t in tasks:
        tid = int(re.sub(r"\D", "", str(t["任务ID"])) or 0)
        target = float(str(t["目标时长"]).replace("s", "") or 0)
        kind = t.get("类型", "")
        explicit = (t.get("成片文件") or "").strip()

        cands = by_task.get(tid, [])
        if explicit:
            cands = [c for c in cands if c["name"] == explicit] or cands

        if not cands:
            rows.append({"id": tid, "target": target, "kind": kind, "files": "—",
                         "dur": None, "dev": None, "status": STATUS_MISSING,
                         "note": "任务表有、目录里无片"})
            continue

        dur = cands[0].get("dur")
        dev = (dur - target) if dur is not None else None
        note = []
        status = STATUS_OK

        if len(cands) > 1:
            names = " / ".join(c["name"] for c in cands)
            note.append("候选 %d 个：%s" % (len(cands), names))
            if any(re.search(r"(新|v2|final|终版)", c["name"], re.I) for c in cands):
                status = STATUS_OK
                note.append("含新版，保留新版")
            else:
                status = STATUS_DUP
                note.append("疑似重复导出，只留一个")

        if dev is not None:
            if abs(dev) > a.tolerance:
                if status == STATUS_OK:
                    status = STATUS_SHORT
                note.append("偏差 %+.1fs" % dev)
            if abs(dev) > a.big_gap:
                note.append("缺口 %d 秒以上 → 需补齐" % int(a.big_gap))

        if stale:
            texts = " ".join(s.get("text", "") for c in cands for s in c.get("ocr", []))
            hit = [w for w in stale if w and w in texts]
            if hit:
                status = STATUS_STALE
                note.append("片内仍含作废表述：%s" % "、".join(hit[:4]))

        rows.append({"id": tid, "target": target, "kind": kind,
                     "files": " / ".join(c["name"] for c in cands),
                     "dur": dur, "dev": dev, "status": status, "note": "；".join(note)})

    rows.sort(key=lambda r: r["id"])
    n_missing = sum(1 for r in rows if r["status"] == STATUS_MISSING)
    n_short = sum(1 for r in rows if r["status"] == STATUS_SHORT)
    n_stale = sum(1 for r in rows if r["status"] == STATUS_STALE)
    n_ok = sum(1 for r in rows if r["status"] == STATUS_OK)

    L = ["# 成片对账\n",
         "> 共 %d 条任务｜有片 %d｜无片 %d｜需补齐 %d｜需重剪 %d\n" % (len(rows), n_ok, n_missing, n_short, n_stale),
         "| 任务 | 目标 | 类型 | 成片 | 实测 | 偏差 | 状态 | 说明 |",
         "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| %d | %ss | %s | %s | %s | %s | %s | %s |" % (
            r["id"], int(r["target"]) if r["target"] else "-", r["kind"], r["files"],
            ("%.1fs" % r["dur"]) if r["dur"] is not None else "—",
            ("%+.1fs" % r["dev"]) if r["dev"] is not None else "—",
            r["status"], r["note"]))

    L.append("\n## 缺口\n")
    miss = [str(r["id"]) for r in rows if r["status"] == STATUS_MISSING]
    short = ["%s(%+.1fs)" % (r["id"], r["dev"]) for r in rows if r["status"] == STATUS_SHORT]
    stale = [str(r["id"]) for r in rows if r["status"] == STATUS_STALE]
    L.append("- 无片 %d 条：%s" % (len(miss), "、".join(miss) or "无"))
    L.append("- 需补齐 %d 条：%s" % (len(short), "、".join(short) or "无"))
    L.append("- 需重剪 %d 条：%s" % (len(stale), "、".join(stale) or "无"))
    L.append("")
    L.append("派活顺序：先补齐（已有素材）→ 再重剪（换文案）→ 最后从零剪（无片）。")

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("对账 ->", a.out)
    print("有片 %d / 无片 %d / 需补齐 %d / 需重剪 %d" % (n_ok, n_missing, n_short, n_stale))

    if a.xlsx:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        wb = Workbook()
        ws = wb.active
        ws.title = "对账"
        heads = ["任务", "目标时长", "类型", "成片", "实测时长", "偏差", "状态", "说明"]
        ws.append(heads)
        thin = Side(style="thin", color="C8CDD4")
        bd = Border(left=thin, right=thin, top=thin, bottom=thin)
        for c in ws[1]:
            c.fill = PatternFill("solid", fgColor="1F4E79")
            c.font = Font(name="微软雅黑", size=9, bold=True, color="FFFFFF")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = bd
        fill_ok = PatternFill("solid", fgColor="E2EFDA")
        fill_bad = PatternFill("solid", fgColor="FCE4D6")
        for r in rows:
            ws.append([r["id"], r["target"], r["kind"], r["files"], r["dur"], r["dev"],
                       r["status"], r["note"]])
            for c in ws[ws.max_row]:
                c.font = Font(name="微软雅黑", size=9)
                c.border = bd
                c.alignment = Alignment(vertical="center", wrap_text=True)
                c.fill = fill_ok if r["status"] == STATUS_OK else fill_bad
        for i, w in enumerate([7, 10, 16, 34, 11, 10, 14, 40], 1):
            ws.column_dimensions[chr(64 + i)].width = w
        ws.freeze_panes = "A2"
        wb.save(a.xlsx)
        print("xlsx ->", a.xlsx)


if __name__ == "__main__":
    main()
