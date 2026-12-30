# -*- coding: utf-8 -*-
"""把竞品详情页每一屏丢给豆包视觉模型，抽出「这一屏在干什么」，结果落 _vision.json。"""
import importlib.util, json, os, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(ROOT)
spec = importlib.util.spec_from_file_location('vr', os.path.join(WS, '_tools', 'vision_review.py'))
vr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vr)

Q = """这是拼多多化妆品详情页里的一屏。请只输出下面 4 行，不要客套：
类型：<从这些里选一个最贴近的：首屏海报/品牌背书/痛点场景/核心卖点/成分解析/质地泡沫/清洁力实测/对比图/使用步骤/规格参数/包装外盒/人群说明/售后承诺/机制促销/注意事项/其他>
主标题原文：<照抄这一屏最大的那句字，没有就写"无">
文字要点：<最多5条，用 / 分隔，每条≤14字，照抄原图上的字>
画面：<一句话，说明产品/人物/背景/道具怎么摆>"""


def brand_dirs():
    for name in sorted(os.listdir(ROOT)):
        d = os.path.join(ROOT, name)
        if os.path.isdir(d) and not name.startswith('_'):
            yield name, d


def work(item):
    brand, path = item
    ans, size, usage = vr.ask(path, Q)
    n = os.path.splitext(os.path.basename(path))[0]
    return {'brand': brand, 'n': n, 'size': size, 'ans': ans}


def main():
    items = []
    for brand, d in brand_dirs():
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith(('.jpg', '.png')):
                continue
            p = os.path.join(d, f)
            from PIL import Image
            w, h = Image.open(p).size
            if w == h and w >= 800:
                continue  # 主图，不是详情页模块
            items.append((brand, p))
    print('待分析屏数:', len(items))
    out = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, r in enumerate(ex.map(work, items), 1):
            out.append(r)
            print(i, r['brand'], r['n'], (r['ans'] or '').replace('\n', ' | ')[:160], flush=True)
    json.dump(out, open(os.path.join(ROOT, '_vision.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('done', len(out))


if __name__ == '__main__':
    main()
