# -*- coding: utf-8 -*-
"""证书 B-roll 交付前的安全校验（三道）。

用法：
  py safety_check.py --zones zones.json --outdir out --manifest out/manifest.json [--ocr-dir ocr]

校验项：
1. 绿/黄框不得与红框相交（相交即降级）
2. 有 OCR 时：绿框文字不得含第三方名称与功效词
3. 有 OCR 时：黄框必须确实含风险词（否则说明标错位置）
4. 元数据：绿框的用途/口播文案里不得出现功效词
任一项不过 → 退出码 1
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")


def inter(a, b):
    return (min(a[2], b[2]) - max(a[0], b[0]) > 0) and (min(a[3], b[3]) - max(a[1], b[1]) > 0)


def area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def load_ocr_text(ocr_dir):
    """读取裁切帧 OCR 结果，返回 {cert_zid: text}。兼容多种 JSON 结构。"""
    out = {}
    if not ocr_dir or not os.path.isdir(ocr_dir):
        return out
    for fn in os.listdir(ocr_dir):
        if not fn.lower().endswith(".json"):
            continue
        key = fn.split("_可直接用")[0].split("_可用")[0].split(".")[0]
        try:
            with open(os.path.join(ocr_dir, fn), encoding="utf-8-sig") as f:
                raw = json.load(f)
        except Exception:
            continue
        text = "".join(_walk(raw))
        out[key] = text
    return out


def _walk(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for x in node:
            yield from _walk(x)
    elif isinstance(node, dict):
        for k in ("text", "t", "content", "lines", "words"):
            if k in node:
                yield from _walk(node[k])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zones", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--manifest", default="")
    ap.add_argument("--ocr-dir", default="")
    a = ap.parse_args()

    with open(a.zones, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    zones = cfg["zones"]
    risk = cfg.get("risk_words", {})
    names = risk.get("third_party_names", [])
    efficacy = risk.get("efficacy", [])
    ocr = load_ocr_text(a.ocr_dir)

    bad = 0

    print("=== 1) 绿/黄框 vs 红框 相交检查 ===")
    n1 = 0
    for z in zones:
        if z["level"] == "red":
            continue
        for r in zones:
            if r["cert"] != z["cert"] or r["level"] != "red":
                continue
            if inter(z["box"], r["box"]):
                ov = ((min(z["box"][2], r["box"][2]) - max(z["box"][0], r["box"][0])) *
                      (min(z["box"][3], r["box"][3]) - max(z["box"][1], r["box"][1])))
                pct = 100.0 * ov / max(1, area(z["box"]))
                print("  冲突: %s(%s) × %s(red) 重叠 %.1f%% → 必须降级为红或重新框"
                      % (z["zid"], z["level"], r["zid"], pct))
                n1 += 1
    print("  冲突数:", n1)
    bad += n1

    print("\n=== 2) 绿框文字红线检查 ===")
    if not ocr:
        print("  （未提供 --ocr-dir，跳过；建议用 OCR 对裁切帧做文字级校验）")
    n2 = 0
    for z in zones:
        if z["level"] != "green":
            continue
        txt = ocr.get("%s_%s" % (z["cert"], z["zid"]), "")
        hits = [w for w in names if w in txt] + [w for w in efficacy if w in txt]
        if hits:
            print("  风险 %-10s -> %s | %s" % (z["zid"], hits, txt[:90]))
            n2 += 1
    print("  绿框风险数:", n2)
    bad += n2

    print("\n=== 3) 黄框是否确实含风险词 ===")
    n3 = 0
    for z in zones:
        if z["level"] != "yellow":
            continue
        txt = ocr.get("%s_%s" % (z["cert"], z["zid"]), "")
        if not ocr:
            print("  %-10s （无 OCR，未校验）" % z["zid"])
            continue
        hits = [w for w in names if w in txt] + [w for w in efficacy if w in txt]
        if not hits:
            print("  %-10s 未找到风险词 → 可能标错（漏了红框？）| %s" % (z["zid"], txt[:80]))
            n3 += 1
        else:
            print("  %-10s 含风险词 %s ✓" % (z["zid"], hits))
    if ocr:
        print("  黄框可疑数:", n3)
        bad += n3

    print("\n=== 4) 元数据文字检查（绿框口播/用途）===")
    n4 = 0
    for z in zones:
        if z["level"] != "green":
            continue
        meta = " ".join([z.get("name", ""), z.get("usage", ""), z.get("vo", ""), z.get("note", "")])
        hits = [w for w in efficacy if w in meta]
        if hits:
            print("  %-10s 口播/用途含疑似功效词 %s → 改写口播" % (z["zid"], hits))
            n4 += 1
    print("  元数据问题数:", n4)
    bad += n4

    print("\n=== 汇总 ===")
    print("问题总数:", bad)
    if bad:
        print("结论：不通过。修完再交付。")
        sys.exit(1)
    print("结论：通过。")


if __name__ == "__main__":
    main()
