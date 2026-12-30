# -*- coding: utf-8 -*-
"""按骨架 + 任务表批量派生脚本（docx 一册一条 + 索引）。

用法：
  py build_scripts.py --skeletons skeletons.json --tasks tasks.csv --outdir 脚本 --index
可选：
  --bundle            产出按任务ID合并的合集 docx
  --txt               产出纯文案 txt（提词器用）
  --ban-config f.json 生成时跑红线自查（与 compliance-gate 共用词表）
  --cps 5.0           中文口播每秒字数
"""
import argparse
import csv
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PUNCT = "，。、—…？！：；「」（）()《》%+/·~ "
BAD_FILENAME = r'[\\/:*?"<>|\n\r\t]'


def safe_name(s, limit=24):
    s = re.sub(BAD_FILENAME, "", s or "")
    for a in "《》，。？！／/（）()\"'“”":
        s = s.replace(a, "")
    return s.strip()[:limit] or "未命名"


def clean_sentence(x):
    x = (x or "").replace("/", "，")
    x = re.sub(r"([？。！])，", r"\1", x)
    return re.sub(r"[，。]+$", "", x.strip())


def count_chars(vo):
    return len([c for c in vo if c not in PUNCT])


def alloc_durations(weights, target):
    """按权重分配时长：0.5s 取整、最小 1.0s、总偏差收敛到 <0.01s。"""
    tot = sum(weights) or 1
    durs = [max(1.0, round(target * w / tot * 2) / 2) for w in weights]
    for _ in range(60):
        drift = round((sum(durs) - target) * 2) / 2
        if abs(drift) < 0.01:
            break
        i = durs.index(max(durs))
        nv = round((durs[i] - drift) * 2) / 2
        durs[i] = max(1.0, nv)
        if all(d <= 1.0 for d in durs):
            break
    return durs


def parse_overrides(s):
    out = {}
    if not s:
        return out
    for part in s.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        try:
            out[int(k)] = v
        except ValueError:
            pass
    return out


def load_ban(path):
    if not path or not os.path.exists(path):
        return None, []
    with open(path, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    return cfg.get("block", []), cfg.get("negative_ok", [])


def scan_ban(text, block, neg_ok):
    chk = text
    for n in neg_ok:
        chk = chk.replace(n, "")
    return [w for w in block if w in chk]


# ---------------- docx ----------------
def build_docx(task, skel, rows, vo, nchars, est_sec, warn, ban_hits, path):
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "微软雅黑"
    st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

    h = doc.add_heading("任务 %s｜%ss｜%s" % (task["id"], task["dur"], skel["name"]), level=1)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x2E, 0x4A)

    p = doc.add_paragraph()
    p.add_run("素材类型：").bold = True
    p.add_run(task.get("kind", ""))
    p.add_run("　｜　仿写母版：").bold = True
    p.add_run(skel.get("source", skel["name"]))

    p = doc.add_paragraph()
    p.add_run("钩子（原句，不可改）：").bold = True
    p.add_run(task["hook"] or "【待确认 · 表格未填，勿编造】")

    doc.add_heading("口播连读版", level=2)
    doc.add_paragraph(vo)
    p = doc.add_paragraph()
    p.add_run("字数 %d ｜ 预计 %.1f 秒（按 %.1f 字/秒）" % (nchars, est_sec, task["cps"])).italic = True
    for w in warn:
        pw = doc.add_paragraph()
        run = pw.add_run("⚠ " + w)
        run.font.color.rgb = RGBColor(0xB3, 0x5C, 0x00)

    doc.add_heading("逐句对照表", level=2)
    t = doc.add_table(rows=1, cols=5)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, htext in enumerate(["#", "时长", "本片字幕", "母版原句", "改写说明"]):
        c = t.rows[0].cells[i]
        c.text = htext
        for run in c.paragraphs[0].runs:
            run.bold = True
    for r in rows:
        cells = t.add_row().cells
        cells[0].text = str(r["no"])
        cells[1].text = "%.1fs" % r["dur"]
        cells[2].text = r["text"]
        cells[3].text = r["ref"]
        cells[4].text = "" if r["no"] == 1 else ("沿用母版句式" if r["text"] == r["ref"] else "改写")

    doc.add_heading("分镜表", level=2)
    t2 = doc.add_table(rows=1, cols=4)
    t2.style = "Table Grid"
    for i, htext in enumerate(["镜号", "时长", "景别/机位", "画面与动作"]):
        c = t2.rows[0].cells[i]
        c.text = htext
        for run in c.paragraphs[0].runs:
            run.bold = True
    for r in rows:
        cells = t2.add_row().cells
        cells[0].text = "S%d" % r["no"]
        cells[1].text = "%.1fs" % r["dur"]
        cells[2].text = r["jx"]
        cells[3].text = r["hs"]

    doc.add_heading("红线自查", level=2)
    if ban_hits:
        for w in ban_hits:
            pw = doc.add_paragraph()
            run = pw.add_run("✗ 命中禁用词：" + w)
            run.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)
            run.bold = True
    elif task.get("ban_checked"):
        doc.add_paragraph("✓ 未命中禁用词表。")
    else:
        doc.add_paragraph("（未启用词表扫描）")

    doc.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skeletons", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--index", action="store_true")
    ap.add_argument("--bundle", action="store_true")
    ap.add_argument("--txt", action="store_true")
    ap.add_argument("--ban-config", default="")
    ap.add_argument("--cps", type=float, default=5.0)
    ap.add_argument("--tolerance", type=float, default=0.25)
    a = ap.parse_args()

    with open(a.skeletons, encoding="utf-8-sig") as f:
        SK = json.load(f)
    with open(a.tasks, encoding="utf-8-sig", newline="") as f:
        TASKS = list(csv.DictReader(f))
    if not TASKS:
        sys.exit("任务表为空")

    os.makedirs(a.outdir, exist_ok=True)
    block, neg = load_ban(a.ban_config)

    index_rows, skel_use, bundle = [], {}, []
    for t in TASKS:
        tid = t["任务ID"].strip()
        dur = float(t["秒数"])
        key = (t.get("骨架") or "").strip()
        if key not in SK:
            print("!! 任务 %s 的骨架 %r 不存在，跳过" % (tid, key))
            continue
        skel = SK[key]
        hook = (t.get("钩子") or "").strip()
        ov = parse_overrides(t.get("覆盖句", ""))
        weights = [float(l.get("w", 1.0)) for l in skel["lines"]]
        durs = alloc_durations(weights, dur)

        rows = []
        for i, line in enumerate(skel["lines"]):
            if i == 0:
                txt = hook if hook else "【钩子待确认】"
            else:
                txt = ov.get(i + 1, line.get("text", ""))
            shot = line.get("shot") or ["", ""]
            rows.append({"no": i + 1, "dur": durs[i], "text": clean_sentence(txt),
                         "ref": line.get("ref", ""), "jx": shot[0], "hs": shot[1]})

        vo = "，".join(r["text"] for r in rows) + "。"
        nchars = count_chars(vo)
        est = nchars / a.cps
        warn = []
        if not hook:
            warn.append("钩子未给，已留空，不得自行编造")
        if dur > 0 and abs(est - dur) / dur > a.tolerance:
            warn.append("字数与时长不匹配：预计 %.1fs vs 目标 %ss，建议增删句或调时长" % (est, dur))
        ban_hits = scan_ban(vo, block, neg) if block else []
        if ban_hits:
            warn.append("命中禁用词，先整改再交付")

        fname = "%02d_%ss_%s_%s.docx" % (int(re.sub(r"\D", "", tid) or 0), int(dur),
                                         safe_name(t.get("素材类型") or t.get("kind", ""), 8),
                                         safe_name(hook) if hook else "待确认钩子")
        path = os.path.join(a.outdir, fname)
        t2 = {"id": tid, "dur": int(dur), "kind": t.get("素材类型") or t.get("kind", ""),
              "hook": hook, "cps": a.cps, "ban_checked": bool(block)}
        build_docx(t2, skel, rows, vo, nchars, est, warn, ban_hits, path)
        bundle.append((tid, dur, skel, rows, vo))
        skel_use[key] = skel_use.get(key, 0) + 1

        index_rows.append({
            "id": tid, "dur": int(dur), "kind": t.get("素材类型") or t.get("kind", ""), "hook": hook or "待确认",
            "skel": "%s · %s" % (key, skel["name"]), "n": len(rows),
            "chars": nchars, "est": round(est, 1),
            "status": "需整改" if ban_hits else ("待确认" if not hook else "已出脚本"),
            "file": fname,
        })
        if a.txt:
            with open(os.path.join(a.outdir, fname.replace(".docx", ".txt")), "w", encoding="utf-8-sig") as f:
                f.write("任务 %s｜%ss｜%s\n钩子：%s\n\n%s\n" % (tid, int(dur), skel["name"], hook, vo))
        print("ok 任务%s  %d句  %d字  %.1fs  -> %s" % (tid, len(rows), nchars, est, fname))

    # 结构雷同告警
    dup = [k for k, v in skel_use.items() if v > 2]
    if a.index:
        L = ["# 任务索引（仿写母版版）\n",
             "> 规则：第 1 句＝表格钩子（原句不动），其余逐句仿写母版。\n",
             "| 任务ID | 秒数 | 素材类型 | 钩子 | 仿写母版 | 句数 | 字数 | 预计 | 状态 | 文件 |",
             "|---|---|---|---|---|---|---|---|---|---|"]
        for r in index_rows:
            L.append("| %s | %s | %s | %s | %s | %d | %d | %.1fs | %s | %s |"
                     % (r["id"], r["dur"], r["kind"], r["hook"], r["skel"], r["n"],
                        r["chars"], r["est"], r["status"], r["file"]))
        if dup:
            L.append("\n## ⚠ 结构重复\n")
            for k in dup:
                L.append("- 骨架 %s 被 %d 条任务复用（%s）→ 建议换骨架，避免同质化"
                         % (k, skel_use[k], SK[k]["name"]))
        with open(os.path.join(a.outdir, "00_任务索引.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(L) + "\n")
        print("索引 -> 00_任务索引.md")

    if a.bundle:
        from docx import Document
        doc = Document()
        doc.add_heading("脚本合集（按任务ID）", level=0)
        for tid, dur, skel, rows, vo in bundle:
            doc.add_page_break()
            doc.add_heading("任务 %s｜%ss｜%s" % (tid, int(dur), skel["name"]), level=1)
            doc.add_paragraph(vo)
            for r in rows:
                doc.add_paragraph("S%d（%.1fs）%s：%s" % (r["no"], r["dur"], r["jx"], r["hs"]), style="List Bullet")
        doc.save(os.path.join(a.outdir, "_合集_按任务ID.docx"))
        print("合集 -> _合集_按任务ID.docx")

    print("\n完成：%d 条" % len(index_rows))


if __name__ == "__main__":
    main()
