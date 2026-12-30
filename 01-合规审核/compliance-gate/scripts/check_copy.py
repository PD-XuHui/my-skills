# -*- coding: utf-8 -*-
"""批量扫描文案的禁用词（docx / md / txt），命中阻断词即退出码 1。

用法：
  py check_copy.py --paths 脚本/ 主图文案.md --config banned.json [--json out.json]
  py check_copy.py --paths . --config banned.json --include .docx,.md,.txt
"""
import argparse
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")


def load_config(path):
    with open(path, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    return {
        "block": cfg.get("block", []),
        "warn": cfg.get("warn", []),
        "negative_ok": cfg.get("negative_ok", []),
        "exempt": [re.compile(p) for p in cfg.get("exempt_regex", [])],
        "version": cfg.get("version", "?"),
    }


def mask_negative(text, negs):
    """把否定澄清片段替换成等长占位符，避免「不是临期」被「临期」误伤。"""
    masked = text
    for n in negs:
        if n and n in masked:
            masked = masked.replace(n, "□" * len(n))
    return masked


def scan_text(text, loc, cfg, hits):
    if not text or not text.strip():
        return
    masked = mask_negative(text, cfg["negative_ok"])
    for level in ("block", "warn"):
        for w in cfg[level]:
            if not w:
                continue
            start = 0
            while True:
                i = masked.find(w, start)
                if i < 0:
                    break
                start = i + len(w)
                seg_start = max(0, i - 18)
                seg_end = min(len(text), i + len(w) + 18)
                seg = text[seg_start:seg_end].replace("\n", " ")
                if any(p.search(seg) for p in cfg["exempt"]):
                    continue
                hits.append({"file": loc[0], "where": loc[1], "level": level,
                             "word": w, "context": seg.strip()})


def iter_docx(path, cfg, hits):
    from docx import Document
    doc = Document(path)
    for pi, p in enumerate(doc.paragraphs, 1):
        scan_text(p.text, (path, "段落%d" % pi), cfg, hits)
    for ti, t in enumerate(doc.tables, 1):
        for ri, row in enumerate(t.rows, 1):
            for ci, cell in enumerate(row.cells, 1):
                scan_text(cell.text, (path, "表%d 行%d 列%d" % (ti, ri, ci)), cfg, hits)


def iter_text(path, cfg, hits):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for li, line in enumerate(f, 1):
            scan_text(line, (path, "第%d行" % li), cfg, hits)


def collect(paths, include):
    files = []
    for p in paths:
        if os.path.isfile(p):
            files.append(p)
            continue
        for root, _, names in os.walk(p):
            for n in names:
                if os.path.splitext(n)[1].lower() in include:
                    files.append(os.path.join(root, n))
    return sorted(set(files))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", nargs="+", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--json", default="")
    ap.add_argument("--include", default=".docx,.md,.txt")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    cfg = load_config(a.config)
    include = {x.strip().lower() for x in a.include.split(",") if x.strip()}
    files = collect(a.paths, include)
    if not files:
        sys.exit("没有找到可扫描文件（扩展名：%s）" % ",".join(sorted(include)))

    hits, failed = [], []
    for fp in files:
        try:
            if fp.lower().endswith(".docx"):
                iter_docx(fp, cfg, hits)
            else:
                iter_text(fp, cfg, hits)
        except Exception as e:
            failed.append((fp, str(e)))

    nb = sum(1 for h in hits if h["level"] == "block")
    nw = sum(1 for h in hits if h["level"] == "warn")
    affected = len({h["file"] for h in hits})

    if not a.quiet:
        print("# 合规扫描｜词表 v%s｜%d 个文件\n" % (cfg["version"], len(files)))
        if hits:
            print("| 文件 | 位置 | 级别 | 命中 | 上下文 |")
            print("|---|---|---|---|---|")
            for h in hits:
                print("| %s | %s | %s | %s | %s |"
                      % (os.path.basename(h["file"]), h["where"],
                         "阻断" if h["level"] == "block" else "提醒",
                         h["word"], h["context"]))
            print("")
        print("汇总：阻断 %d 处 / 提醒 %d 处 / 涉及 %d 个文件（共 %d 个）"
              % (nb, nw, affected, len(files)))
        if failed:
            print("读取失败 %d 个：" % len(failed))
            for fp, err in failed[:5]:
                print("  - %s：%s" % (os.path.basename(fp), err[:80]))

    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"files": files, "hits": hits, "block": nb, "warn": nw,
                       "failed": failed}, f, ensure_ascii=False, indent=1)
        print("JSON ->", a.json)

    if failed:
        sys.exit("有文件读取失败，结果不完整")
    sys.exit(1 if nb else 0)


if __name__ == "__main__":
    main()
