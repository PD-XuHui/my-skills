# -*- coding: utf-8 -*-
"""帧差分析：找出画面切换点，辅助判断「一句字幕对应几个镜头」。

用法：
  py frame_diff.py --dir frames --out diff.json [--top 25]

用途：
- 字幕与画面不对齐时，用画面切换点校正时间码。
- 抽帧密度是否够（切换点都落在一帧内 → 密度不足）。
"""
import argparse
import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()

    import numpy as np
    from PIL import Image

    files = sorted(glob.glob(os.path.join(a.dir, "t*.jpg")) + glob.glob(os.path.join(a.dir, "t*.png")))
    if not files:
        sys.exit("未找到帧文件（命名应为 t{秒*10:05d}）")

    series = []
    for f in files:
        t = int(os.path.basename(f)[1:6]) / 10.0
        im = Image.open(f).convert("RGB").resize((64, 114), Image.LANCZOS)
        series.append((t, np.asarray(im, dtype=np.float32)))

    diffs = []
    for i in range(1, len(series)):
        d = float(np.mean(np.abs(series[i][1] - series[i - 1][1])))
        diffs.append((series[i][0], round(d, 2)))

    vals = np.array([d for _, d in diffs]) if diffs else np.array([0.0])
    pct = {str(p): round(float(np.percentile(vals, p)), 2) for p in (50, 75, 90, 95, 98, 99)}
    peaks = sorted(sorted(diffs, key=lambda z: -z[1])[:a.top])

    print("帧数:", len(files), "| 分位数:", pct)
    out = {"frames": len(files), "percentiles": pct, "switches": peaks}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("输出:", a.out, "| 推荐阈值: p90 =", pct["90"])


if __name__ == "__main__":
    main()
