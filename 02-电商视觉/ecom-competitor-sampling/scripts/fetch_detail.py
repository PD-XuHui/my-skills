# -*- coding: utf-8 -*-
"""抓取 _参考详情页/_manifest.json 里的竞品详情页分屏图到本地，并输出尺寸清单。"""
import json, os, re, sys, urllib.request
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
MAN = os.path.join(ROOT, '_manifest.json')
UA = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 '
      '(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')

def fetch(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': 'https://mobile.yangkeduo.com/'})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, 'wb') as f:
        f.write(r.read())

def main():
    man = json.load(open(MAN, encoding='utf-8'))
    report = []
    for brand, info in man['竞品'].items():
        d = os.path.join(ROOT, brand)
        os.makedirs(d, exist_ok=True)
        for im in info['图']:
            ext = '.png' if '.png' in im['src'].lower() else '.jpg'
            dest = os.path.join(d, '%02d%s' % (im['n'], ext))
            if not os.path.exists(dest):
                try:
                    fetch(im['src'], dest)
                except Exception as e:
                    print('FAIL', brand, im['n'], e)
                    continue
            try:
                w, h = Image.open(dest).size
            except Exception:
                w, h = im['w'], im['h']
            report.append((brand, im['n'], w, h))
        print('[ok]', brand, len(info['图']))
    json.dump(report, open(os.path.join(ROOT, '_sizes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in report:
        print('%s\t%02d\t%dx%d\t%.2f' % (r[0], r[1], r[2], r[3], r[2] / r[3]))

if __name__ == '__main__':
    main()
