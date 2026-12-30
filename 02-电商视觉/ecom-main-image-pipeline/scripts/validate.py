# -*- coding: utf-8 -*-
"""版式体检：安全区 / 文字压产品 / 模块互压，全部按 manifest 的盒子算。

1200×1200；安全边距 40px；文字盒越界报警；
文字盒与产品盒重叠 > 6% 判「压产品」；文字盒之间重叠 > 15% 判「互压」。
报告写到 validate_report.txt（UTF-8）。
"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(BASE, "排版样稿", "manifest.json")
REPORT = os.path.join(BASE, "validate_report.txt")
W = H = 1200
SAFE = 40
EXEMPT = ("通栏", "撞色", "底字")


def area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def inter(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def main():
    data = json.load(open(MANIFEST, encoding="utf-8"))
    lines, total = [], 0
    for lay in data:
        issues = []
        mods = lay["modules"]
        for m in mods:
            b = m["box"]
            if b[0] < SAFE or b[1] < SAFE or b[2] > W - SAFE or b[3] > H - SAFE:
                if not any(k in m["label"] for k in EXEMPT):
                    issues.append(f"{m['no']} {m['label']} 越安全区 {b}")
        texts = [m for m in mods if "产品" not in m["label"]]
        prods = [m for m in mods if "产品" in m["label"]]
        for t in texts:
            for p in prods:
                ov = inter(t["box"], p["box"])
                if ov and ov / max(1, area(t["box"])) > 0.06:
                    issues.append(f"{t['no']} {t['label']} 压产品 {p['label']}（{ov / area(t['box']):.0%}）")
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                ov = inter(texts[i]["box"], texts[j]["box"])
                if ov and ov / max(1, min(area(texts[i]["box"]), area(texts[j]["box"]))) > 0.15:
                    issues.append(f"{texts[i]['no']} {texts[i]['label']} 与 {texts[j]['no']} {texts[j]['label']} 互压")
        status = "PASS" if not issues else f"FAIL ({len(issues)})"
        lines.append(f"[{lay['id']}] {lay['title']} — {status}  模块 {len(mods)} 个")
        lines += ["   ! " + s for s in issues]
        lines.append("")
        total += len(issues)
    lines.append(f"合计问题 {total} 条")
    open(REPORT, "w", encoding="utf-8").write("\n".join(lines))
    print("report ->", REPORT, "problems:", total)


if __name__ == "__main__":
    main()
