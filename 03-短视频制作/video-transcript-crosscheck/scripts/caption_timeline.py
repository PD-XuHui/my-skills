# -*- coding: utf-8 -*-
"""把 OCR 字幕与两路 ASR 合成逐句文案表（三源交叉）。

用法：
  py caption_timeline.py --ocr ocr.json --asr-lib asr_large.json \
      --asr-check asr_small.json --out 逐句文案.md [--band 0.60,0.92] [--min-dur 0.3]

判定（与 SKILL.md 一致）：
1. 字幕是主干；ASR 只用于「补缺」与「比对」。
2. 两路 ASR 与字幕不一致 → 标 ⚠存疑，不猜。
3. 同一句重复出现取最完整（字符最多）的识别。
4. ASR 有、字幕完全没有的段落 → 单列为「字幕缺失」，需人工听校。
"""
import argparse
import difflib
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")


def norm(s):
    return re.sub(r"[\s，。、！？：；,.!?:;\"'“”‘’（）()\[\]【】]", "", s or "")


def load_ocr(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def load_asr(path):
    if not path or not os.path.exists(path):
        return None
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def auto_band(frames):
    """用 y 中心直方图估字幕带：取覆盖行数最多的 0.16 宽窗口。"""
    ys = []
    for fr in frames:
        H = fr.get("H") or max([ln.get("y", 0) + ln.get("h", 0) for ln in fr.get("lines", [])] or [1])
        for ln in fr.get("lines", []):
            if ln.get("h", 0) < 10 or ln.get("w", 0) < 20:
                continue
            ys.append((ln["y"] + ln["h"] / 2) / max(H, 1))
    if not ys:
        return (0.0, 1.0)
    bins = [0] * 50
    for y in ys:
        if 0 <= y <= 1:
            bins[min(49, int(y * 50))] += 1
    win = 8  # 16% 高度
    best, best_i = -1, 0
    for i in range(50 - win):
        s = sum(bins[i:i + win])
        if s > best:
            best, best_i = s, i
    return (best_i / 50.0, (best_i + win) / 50.0)


def pick_caption(fr, band):
    H = fr.get("H") or max([ln.get("y", 0) + ln.get("h", 0) for ln in fr.get("lines", [])] or [1])
    sel = []
    for ln in fr.get("lines", []):
        cy = (ln["y"] + ln["h"] / 2) / max(H, 1)
        if band[0] - 0.02 <= cy <= band[1] + 0.02 and ln.get("h", 0) >= 10:
            sel.append(ln)
    sel.sort(key=lambda z: (z["y"], z["x"]))
    return "｜".join(z["text"] for z in sel).strip()


def build_episodes(frames, band):
    eps = []
    prev = None
    for fr in sorted(frames, key=lambda z: z["t"]):
        txt = pick_caption(fr, band)
        key = norm(txt)
        if not key:
            continue
        if prev is not None and key == prev:
            eps[-1]["t_end"] = fr["t"]
            if len(norm(txt)) > len(norm(eps[-1]["text"])):
                eps[-1]["text"] = txt  # 取更完整的一次
            continue
        eps.append({"t": fr["t"], "t_end": fr["t"], "text": txt, "src": "字幕"})
        prev = key
    # 用下一句起点回填结束时间，最后一句用末尾帧
    for i, e in enumerate(eps):
        if i + 1 < len(eps):
            e["t_end"] = eps[i + 1]["t"]
    return eps


def asr_in(seg, t0, t1):
    a, b = seg["start"], seg["end"]
    return min(b, t1) - max(a, t0) > 0


def segs_for(segs, t0, t1):
    return [s for s in segs if asr_in(s, t0, t1)] if segs else []


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ocr", required=True)
    ap.add_argument("--asr-lib", default="")
    ap.add_argument("--asr-check", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--band", default="")
    ap.add_argument("--video-height", type=int, default=0,
                    help="画面高度像素；不传则由文字位置推断")
    ap.add_argument("--title", default="")
    ap.add_argument("--thresh", type=float, default=0.55)
    a = ap.parse_args()

    frames = load_ocr(a.ocr)
    if a.video_height:
        for fr in frames:
            fr["H"] = a.video_height
    if not frames:
        sys.exit("OCR 结果为空")
    lib = load_asr(a.asr_lib)
    chk = load_asr(a.asr_check)
    lib_segs = lib["segments"] if lib else []
    chk_segs = chk["segments"] if chk else []

    band = (0.0, 1.0)
    if a.band:
        lo, hi = [float(x) for x in a.band.split(",")]
        band = (lo, hi)
    else:
        band = auto_band(frames)
    print("字幕带估计: %.2f–%.2f" % band)

    eps = build_episodes(frames, band)
    dur = max(fr["t"] for fr in frames) if frames else 0

    rows, doubts = [], []
    for i, e in enumerate(eps, 1):
        t0, t1 = e["t"], max(e["t_end"], e["t"] + 0.1)
        l = " ".join(s["text"] for s in segs_for(lib_segs, t0, t1)).strip()
        c = " ".join(s["text"] for s in segs_for(chk_segs, t0, t1)).strip()
        src, flag = "字幕", ""

        if lib_segs:
            sl, sc = sim(e["text"], l), sim(e["text"], c)
            if l and sc < a.thresh and sl < a.thresh:
                flag = "⚠存疑"
                doubts.append("第 %d 句：「%s」｜ASR-large：%s｜ASR-small：%s → 以字幕为准，待人工确认"
                              % (i, e["text"], l or "（空）", c or "（空）"))
            elif not norm(e["text"]) and l:
                src, flag = "ASR-large", "⚠字幕缺失"
        rows.append({"i": i, "t0": t0, "t1": t1, "text": e["text"], "src": src, "flag": flag})

    # 字幕完全没有、ASR 有覆盖的段落
    if lib_segs:
        for s in lib_segs:
            if not any(asr_in({"start": s["start"], "end": s["end"]}, r["t0"], r["t1"]) for r in rows):
                if s["text"].strip():
                    rows.append({"i": len(rows) + 1, "t0": s["start"], "t1": s["end"],
                                 "text": s["text"].strip(), "src": "ASR-large", "flag": "⚠字幕缺失"})
                    doubts.append("ASR 有、字幕无（%.1f–%.1fs）：%s → 需人工听校"
                                  % (s["start"], s["end"], s["text"].strip()))
        rows.sort(key=lambda r: r["t0"])
        for i, r in enumerate(rows, 1):
            r["i"] = i

    L = []
    L.append("# 逐句文案｜%s｜%ds\n" % (a.title or os.path.basename(a.ocr), round(dur)))
    L.append("> 来源：画面内嵌字幕 OCR（主干）＋ ASR-large（补齐/校验）＋ ASR-small（比对）")
    if not lib_segs:
        L.append("> ⚠ 本次仅单源字幕，未做 ASR 交叉校对。")
    L.append("")
    L.append("| # | 时间码 | 文案 | 来源 | 标记 |")
    L.append("|---|---|---|---|---|")
    for r in rows:
        L.append("| %d | %.1f–%.1f | %s | %s | %s |"
                 % (r["i"], r["t0"], r["t1"], r["text"].replace("|", "／"), r["src"], r["flag"]))
    L.append("")
    L.append("## 连读全文\n")
    L.append("，".join(r["text"] for r in rows) + "。")
    L.append("")
    L.append("## 存疑清单\n")
    if doubts:
        L.extend("- " + d for d in doubts)
    else:
        L.append("- 无（三源一致）")
    L.append("")

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("句子数: %d | 存疑: %d | 输出: %s" % (len(rows), len(doubts), a.out))


if __name__ == "__main__":
    main()
