# -*- coding: utf-8 -*-
"""按 zones.json 生成三色标注图 + 可裁切帧 + manifest.json。

用法：
  py annotate.py --zones zones.json --pages pages_200 --outdir out [--pages-hi pages_400]

坐标约定：zones.json 里的 box 是 200dpi 页面坐标；页面条目 scale=2 表示用 400dpi 图，坐标乘 2。
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

LEVEL_COLOR = {"green": (34, 160, 96), "yellow": (222, 158, 20), "red": (208, 60, 52)}
LEVEL_FILL = {"green": (34, 160, 96), "yellow": (222, 158, 20), "red": (208, 60, 52)}
LEVEL_LABEL = {"green": "可直接用", "yellow": "可用·须处理", "red": "不要露出"}


def font(size):
    from PIL import ImageFont
    for p in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc",
              r"C:\Windows\Fonts\simhei.ttf", "/System/Library/Fonts/PingFang.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc"]:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    from PIL import ImageFont as F
    return F.load_default()


def draw_zone(img, box, level, label, lw):
    from PIL import ImageDraw
    d = ImageDraw.Draw(img, "RGBA")
    color, fill = LEVEL_COLOR[level], LEVEL_FILL[level]
    d.rectangle(list(box), fill=(*fill, 42), outline=(*color, 255), width=lw)
    fs = max(22, int(img.size[0] / 66))
    f = font(fs)
    tw = d.textlength(label, font=f)
    chip_h = int(fs * 1.5)
    cx, cy = box[0], box[1] - chip_h - 5
    if cy < 0:
        cy, cx = box[1] + 5, box[0] + 5
    cw = min(int(tw) + 20, img.size[0] - 4 - cx)
    d.rectangle([cx, cy, cx + cw, cy + chip_h], fill=(*color, 248))
    d.text((cx + 10, cy + int(fs * 0.20)), label, font=f, fill=(255, 255, 255))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zones", required=True)
    ap.add_argument("--pages", required=True)
    ap.add_argument("--pages-hi", default="")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--max-width", type=int, default=2400)
    ap.add_argument("--min-short", type=int, default=1080)
    a = ap.parse_args()

    from PIL import Image

    with open(a.zones, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    pages, zones = cfg["pages"], cfg["zones"]

    ann_dir = os.path.join(a.outdir, "01_标注图")
    crop_dir = os.path.join(a.outdir, "02_可用裁切帧")
    os.makedirs(ann_dir, exist_ok=True)
    os.makedirs(crop_dir, exist_ok=True)

    manifest = []
    for cert, meta in pages.items():
        scale = int(meta.get("scale", 1))
        src_dir = a.pages_hi if (scale == 2 and a.pages_hi) else a.pages
        path = os.path.join(src_dir, meta["file"])
        if not os.path.exists(path):
            path = os.path.join(a.pages, meta["file"])
            scale = 1
        if not os.path.exists(path):
            print("!! 缺页图:", meta["file"])
            continue

        base = Image.open(path).convert("RGB")
        W, H = base.size

        # ---- 标注图 ----
        img = Image.blend(base.copy(), Image.new("RGB", base.size, (255, 255, 255)), 0.30)
        zs = [z for z in zones if z["cert"] == cert]
        lw = max(4, int(W / 340))
        for z in zs:
            bx = [int(v * scale) for v in z["box"]]
            draw_zone(img, bx, z["level"], "%s %s" % (z["zid"], LEVEL_LABEL[z["level"]]), lw)

        from PIL import ImageDraw
        d = ImageDraw.Draw(img, "RGBA")
        fs = int(W / 48)
        hh = int(fs * 2.0)
        d.rectangle([0, 0, W, hh], fill=(22, 24, 30, 236))
        d.text((22, int(fs * 0.18)), "%s｜%s" % (meta.get("short", cert), meta.get("title", "")),
               font=font(fs), fill=(255, 255, 255))
        d.text((22, int(fs * 1.05)),
               "%s ｜ %s ｜ 授权 %s ｜ %s" % (meta.get("patent_no", ""), meta.get("pub_no", ""),
                                            meta.get("grant_date", ""), meta.get("cert_no", "")),
               font=font(int(fs * 0.60)), fill=(186, 197, 214))
        lx = W - int(W * 0.42)
        for i, lv in enumerate(("green", "yellow", "red")):
            bx = lx + i * int(W * 0.135)
            d.rectangle([bx, int(fs * 0.42), bx + int(fs * 0.7), int(fs * 0.42) + int(fs * 0.7)],
                        fill=(*LEVEL_FILL[lv], 255), outline=(*LEVEL_COLOR[lv], 255), width=3)
            d.text((bx + int(fs * 0.8), int(fs * 0.40)), LEVEL_LABEL[lv],
                   font=font(int(fs * 0.52)), fill=(255, 255, 255))
        if W > a.max_width:
            img = img.resize((a.max_width, int(H * a.max_width / W)), Image.LANCZOS)
        img.save(os.path.join(ann_dir, "%s_标注.png" % cert))
        print("标注", cert, img.size)

        # ---- 裁切帧（红框跳过）----
        for z in zs:
            if z["level"] == "red":
                continue
            pad = int(z.get("pad", 12)) * scale
            x0, y0, x1, y1 = [int(v * scale) for v in z["box"]]
            x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
            x1, y1 = min(W, x1 + pad), min(H, y1 + pad)
            c = base.crop((x0, y0, x1, y1))
            cw, ch = c.size
            s = min(a.min_short / max(1, min(cw, ch)), 2600.0 / max(1, max(cw, ch)))
            if abs(s - 1.0) > 0.02:
                c = c.resize((max(1, int(cw * s)), max(1, int(ch * s))), Image.LANCZOS)
            fn = "%s_%s_%s.png" % (cert, z["zid"], LEVEL_LABEL[z["level"]])
            c.save(os.path.join(crop_dir, fn))
            manifest.append({
                "cert": cert, "zid": z["zid"], "level": z["level"],
                "level_label": LEVEL_LABEL[z["level"]], "name": z.get("name", ""),
                "usage": z.get("usage", ""), "vo": z.get("vo", ""), "dur": z.get("dur", ""),
                "note": z.get("note", ""), "crop_file": fn, "crop_px": list(c.size),
                "box_200dpi": list(z["box"]), "page_file": meta["file"], "scale": scale,
                "patent_no": meta.get("patent_no", ""), "pub_no": meta.get("pub_no", ""),
                "owner": meta.get("owner", ""),
            })

    with open(os.path.join(a.outdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"pages": pages, "zones": manifest,
                   "insert_plans": cfg.get("insert_plans", []),
                   "risk_words": cfg.get("risk_words", {})},
                  f, ensure_ascii=False, indent=1)
    print("裁切帧:", len(manifest), "| manifest.json 已写出")


if __name__ == "__main__":
    main()
