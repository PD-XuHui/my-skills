# -*- coding: utf-8 -*-
"""交付前完整性检查：图像非空白、尺寸合理、命名齐全。

用法：
  py integrity.py --outdir out [--min-short 150]
"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")


def stat(path):
    import numpy as np
    from PIL import Image
    im = Image.open(path).convert("L")
    arr = np.asarray(im).astype(np.float32)
    return im.size, float(arr.mean()), float(arr.std())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--min-short", type=int, default=150)
    ap.add_argument("--min-std", type=float, default=6.0, help="低于此标准差视为可能空白；窄条区域可调到 4")
    a = ap.parse_args()

    ann = os.path.join(a.outdir, "01_标注图")
    crop = os.path.join(a.outdir, "02_可用裁切帧")
    bad = 0

    if not os.path.isdir(ann) or not os.path.isdir(crop):
        sys.exit("缺目录：01_标注图 或 02_可用裁切帧")

    print("=== 标注图 ===")
    for f in sorted(os.listdir(ann)):
        if not f.lower().endswith(".png"):
            continue
        size, m, s = stat(os.path.join(ann, f))
        ok = s > 8
        print("  %-20s %-12s mean=%6.1f std=%5.1f %s" % (f, "%dx%d" % size, m, s, "OK" if ok else "!! 可能空白"))
        bad += 0 if ok else 1

    print("=== 裁切帧 ===")
    for f in sorted(os.listdir(crop)):
        if not f.lower().endswith(".png"):
            continue
        size, m, s = stat(os.path.join(crop, f))
        short = min(size)
        ok = (s > a.min_std) and (short >= a.min_short)
        print("  %-34s %-12s mean=%6.1f std=%5.1f %s"
              % (f, "%dx%d" % size, m, s, "OK" if ok else "!! 检查（空白或过小）"))
        bad += 0 if ok else 1

    # 命名与数量一致性（对照 manifest）
    mf = os.path.join(a.outdir, "manifest.json")
    if os.path.exists(mf):
        import json
        with open(mf, encoding="utf-8") as f:
            man = json.load(f)["zones"]
        missing = [z["crop_file"] for z in man if not os.path.exists(os.path.join(crop, z["crop_file"]))]
        print("=== manifest 一致性 ===")
        print("  登记 %d 帧 / 缺失 %d" % (len(man), len(missing)))
        for x in missing[:8]:
            print("   缺:", x)
        bad += len(missing)

    print("\n异常数:", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
