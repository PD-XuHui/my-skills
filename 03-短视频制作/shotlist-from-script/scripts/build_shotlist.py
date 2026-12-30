# -*- coding: utf-8 -*-
"""脚本/镜头清单 → 拍摄镜头表（xlsx 3 sheet + 执行版 txt + json）。

用法 A（从骨架+任务表派生）：
  py build_shotlist.py --skeletons skeletons.json --tasks tasks.csv --config scene-groups.json --outdir 镜头表
用法 B（给定镜头清单）：
  py build_shotlist.py --shots shots.json --config scene-groups.json --outdir 镜头表
"""
import argparse
import csv
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")


def alloc(weights, target):
    tot = sum(weights) or 1
    durs = [max(1.0, round(target * w / tot * 2) / 2) for w in weights]
    for _ in range(60):
        drift = round((sum(durs) - target) * 2) / 2
        if abs(drift) < 0.01:
            break
        i = durs.index(max(durs))
        durs[i] = max(1.0, round((durs[i] - drift) * 2) / 2)
    return durs


def load_rows_from_skeletons(sk_path, tasks_path):
    with open(sk_path, encoding="utf-8-sig") as f:
        SK = json.load(f)
    with open(tasks_path, encoding="utf-8-sig", newline="") as f:
        TASKS = list(csv.DictReader(f))
    rows = []
    for t in TASKS:
        key = (t.get("骨架") or "").strip()
        if key not in SK:
            continue
        lines = SK[key]["lines"]
        durs = alloc([float(l.get("w", 1.0)) for l in lines], float(t["秒数"]))
        for i, line in enumerate(lines):
            shot = line.get("shot") or ["", ""]
            rows.append({"task": t["任务ID"].strip(), "code": "S%d" % (i + 1),
                         "dur": durs[i], "jx": shot[0], "hs": shot[1],
                         "scene": t.get("素材类型", ""),
                         "skeleton": "%s · %s" % (key, SK[key]["name"])})
    return rows


def classify(text, cfg):
    for g in cfg["groups"]:
        if any(k in text for k in g.get("keywords", [])):
            return g["name"]
    return cfg.get("default", "G9 通用·其余")


def props_of(text, cfg):
    out = []
    for rule in cfg.get("props", []):
        if any(k in text for k in rule.get("keywords", [])):
            for it in rule.get("items", []):
                if it not in out:
                    out.append(it)
    return "／".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    ap.add_argument("--skeletons", default="")
    ap.add_argument("--tasks", default="")
    ap.add_argument("--config", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--title", default="拍摄镜头表")
    a = ap.parse_args()

    with open(a.config, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    groups = [g["name"] for g in cfg["groups"]] + [cfg.get("default", "G9 通用·其余")]
    order = {g: i for i, g in enumerate(groups)}

    if a.shots:
        with open(a.shots, encoding="utf-8-sig") as f:
            rows = json.load(f)
        for r in rows:
            r.setdefault("code", "S1")
            r.setdefault("scene", "")
            r.setdefault("skeleton", "")
    elif a.skeletons and a.tasks:
        rows = load_rows_from_skeletons(a.skeletons, a.tasks)
    else:
        sys.exit("需要 --shots，或同时给 --skeletons 与 --tasks")

    if not rows:
        sys.exit("没有解析到任何镜头")

    for r in rows:
        text = (r.get("jx", "") + r.get("hs", ""))
        r["group"] = classify(text, cfg)
        r["prop"] = props_of(text, cfg)

    rows.sort(key=lambda r: (order.get(r["group"], 99), str(r["task"]),
                             int(str(r.get("code", "S1")).lstrip("Ss") or 1)))
    for i, r in enumerate(rows, 1):
        r["no"] = i

    seen, uniq = {}, 0
    for r in rows:
        key = (r.get("jx", "").strip(), r.get("hs", "").strip())
        if key in seen:
            r["reuse"] = seen[key]
        else:
            seen[key] = r["no"]
            r["reuse"] = None
            uniq += 1

    os.makedirs(a.outdir, exist_ok=True)
    total_dur = round(sum(float(r["dur"]) for r in rows), 1)
    reuse_n = len(rows) - uniq

    # ---------- xlsx ----------
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="C8CDD4")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    hdr_fill = PatternFill("solid", fgColor="1F4E79")
    hdr_font = Font(name="微软雅黑", size=9, bold=True, color="FFFFFF")
    cell_font = Font(name="微软雅黑", size=9)
    wrap = Alignment(wrap_text=True, vertical="center")
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    palette = ["FDF2E9", "EAF2FB", "EFF8EE", "E8F6F8", "F5EEF8", "FBF6E7", "FCEEF0", "F2F2F2"]
    colors = {g: palette[i % len(palette)] for i, g in enumerate(groups)}

    wb = Workbook()
    ws = wb.active
    ws.title = "镜头总表"
    heads = ["拍摄序", "场景组", "来源任务", "源镜号", "时长(s)", "景别/机位", "画面与动作", "需备道具", "复用标记", "完成"]
    ws.append(heads)
    for c in ws[1]:
        c.fill, c.font, c.alignment, c.border = hdr_fill, hdr_font, center, border
    for r in rows:
        ws.append([r["no"], r["group"], "任务%s" % r["task"], r.get("code", ""), float(r["dur"]),
                   r.get("jx", ""), r.get("hs", ""), r.get("prop", ""),
                   ("同 [%02d]" % r["reuse"]) if r.get("reuse") else "", ""])
        row = ws.max_row
        fill = PatternFill("solid", fgColor=colors.get(r["group"], "FFFFFF"))
        for ci in range(1, len(heads) + 1):
            c = ws.cell(row=row, column=ci)
            c.font, c.border = cell_font, border
            c.alignment = center if ci in (1, 2, 3, 4, 5, 9, 10) else wrap
            if ci <= 9:
                c.fill = fill
        if r.get("reuse"):
            ws.cell(row=row, column=9).font = Font(name="微软雅黑", size=9, bold=True, color="A04000")
    for i, w in enumerate([7, 22, 9, 8, 8, 15, 46, 18, 10, 7], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:J%d" % ws.max_row

    ws2 = wb.create_sheet("场景组汇总")
    ws2.append(["场景组", "布景/道具要点", "镜数", "其中可复用", "实际需拍", "合计时长(s)", "涉及任务", "顺序"])
    for c in ws2[1]:
        c.fill, c.font, c.alignment, c.border = hdr_fill, hdr_font, center, border
    desc = {g["name"]: g.get("desc", "") for g in cfg["groups"]}
    for i, g in enumerate(groups, 1):
        rs = [r for r in rows if r["group"] == g]
        if not rs:
            continue
        tasks = sorted({r["task"] for r in rs}, key=lambda x: int(x) if str(x).isdigit() else 0)
        rn = sum(1 for r in rs if r.get("reuse"))
        ws2.append([g, desc.get(g, ""), len(rs), rn, len(rs) - rn,
                    round(sum(float(r["dur"]) for r in rs), 1),
                    "、".join("任务%s" % x for x in tasks), i])
        for c in ws2[ws2.max_row]:
            c.font, c.border = cell_font, border
            c.alignment = center if c.column in (1, 3, 4, 5, 6, 8) else wrap
    ws2.append(["合计", "", len(rows), reuse_n, uniq, total_dur, "", ""])
    for c in ws2[ws2.max_row]:
        c.font = Font(name="微软雅黑", size=9, bold=True)
        c.border = border
        c.fill = PatternFill("solid", fgColor="DCE6F1")
        c.alignment = center
    for i, w in enumerate([24, 46, 8, 10, 10, 12, 28, 8], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    ws3 = wb.create_sheet("按任务对照")
    ws3.append(["任务", "镜数", "实际需拍", "合计时长(s)", "主要场景组"])
    for c in ws3[1]:
        c.fill, c.font, c.alignment, c.border = hdr_fill, hdr_font, center, border
    for t in sorted({r["task"] for r in rows}, key=lambda x: int(x) if str(x).isdigit() else 0):
        rs = [r for r in rows if r["task"] == t]
        gs = []
        for r in rs:
            if r["group"] not in gs:
                gs.append(r["group"])
        ws3.append(["任务%s" % t, len(rs), len(rs) - sum(1 for r in rs if r.get("reuse")),
                    round(sum(float(r["dur"]) for r in rs), 1), "、".join(gs)])
        for c in ws3[ws3.max_row]:
            c.font, c.border = cell_font, border
            c.alignment = wrap if c.column == 5 else center
    for i, w in enumerate([9, 8, 10, 14, 44], 1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    xlsx = os.path.join(a.outdir, "镜头表.xlsx")
    wb.save(xlsx)

    # ---------- txt ----------
    spec = cfg.get("spec", {})
    L = ["=" * 60,
         a.title,
         "合计 %d 镜／%.1f 秒；去重后实际需拍 %d 镜（%d 镜可复用）" % (len(rows), total_dur, uniq, reuse_n),
         "=" * 60, "",
         "拍摄顺序：按场景组，一组一次布景拍完", ""]
    cur = None
    for r in rows:
        if r["group"] != cur:
            cur = r["group"]
            L += ["", "=" * 60, "%s　（%d 镜）" % (cur, sum(1 for x in rows if x["group"] == cur)),
                  "=" * 60, "布景要点：%s" % desc.get(cur, ""), ""]
        L.append("[%02d] 任务%s/%s  %ss" % (r["no"], r["task"], r.get("code", ""), r["dur"]))
        L.append("     景别：%s" % r.get("jx", ""))
        L.append("     画面：%s" % r.get("hs", ""))
        if r.get("prop"):
            L.append("     道具：%s" % r["prop"])
        if r.get("reuse"):
            L.append("     ★可复用：不用重拍，用 [%02d] 即可" % r["reuse"])
    L += ["", "=" * 60,
          "统一规范：%s、%sfps；每条拍完留 %s 秒空镜做剪辑余量"
          % (spec.get("resolution", "1080×1920"), spec.get("fps", 25), spec.get("tail_seconds", 3)),
          "=" * 60]
    with open(os.path.join(a.outdir, "镜头表.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write("\n".join(L))

    with open(os.path.join(a.outdir, "镜头表.json"), "w", encoding="utf-8") as f:
        json.dump({"title": a.title, "total": len(rows), "duration": total_dur,
                   "unique": uniq, "reusable": reuse_n, "shots": rows}, f,
                  ensure_ascii=False, indent=1)

    print("镜头 %d｜时长 %.1fs｜去重后实拍 %d（可复用 %d）" % (len(rows), total_dur, uniq, reuse_n))
    print("输出:", a.outdir)


if __name__ == "__main__":
    main()
