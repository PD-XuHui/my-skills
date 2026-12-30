# -*- coding: utf-8 -*-
"""把抓到的竞品详情页分屏拼成对照长条（每屏 400px 宽，带编号），便于人工/模型通读结构。"""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, '_sheets')
os.makedirs(OUT, exist_ok=True)
W = 400
GAP = 10
LABEL_H = 26


def font(size):
    for p in (r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def is_main(w, h):
    return w == h and w >= 800


def build(brand_dir):
    files = sorted(f for f in os.listdir(brand_dir) if f.lower().endswith(('.jpg', '.png')))
    rows = []
    for f in files:
        p = os.path.join(brand_dir, f)
        try:
            im = Image.open(p).convert('RGB')
        except Exception:
            continue
        w, h = im.size
        if is_main(w, h):
            continue
        rows.append((f, im))
    if not rows:
        return None
    thumbs = []
    total = 0
    for f, im in rows:
        w, h = im.size
        nw = W
        nh = max(1, int(h * W / w))
        thumbs.append((f, im.resize((nw, nh), Image.LANCZOS), nh))
        total += nh + GAP + LABEL_H
    sheet = Image.new('RGB', (W + 20, total + 20), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    ft = font(18)
    y = 10
    for f, t, nh in thumbs:
        d.text((10, y), os.path.splitext(f)[0] + '  %dx%d' % (Image.open(os.path.join(brand_dir, f)).size), fill=(20, 20, 20), font=ft)
        y += LABEL_H
        sheet.paste(t, (10, y))
        d.rectangle([10, y, 10 + W - 1, y + nh - 1], outline=(180, 180, 180))
        y += nh + GAP
    out = os.path.join(OUT, brand_dir.replace(ROOT + os.sep, '').replace(os.sep, '_') + '.jpg')
    sheet.save(out, quality=88)
    return out, sheet.size, len(thumbs)


if __name__ == '__main__':
    for name in sorted(os.listdir(ROOT)):
        d = os.path.join(ROOT, name)
        if not os.path.isdir(d) or name == '_sheets':
            continue
        r = build(d)
        if r:
            print(r)
