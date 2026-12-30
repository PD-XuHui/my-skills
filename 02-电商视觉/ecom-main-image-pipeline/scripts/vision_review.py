# -*- coding: utf-8 -*-
"""用视觉模型审图：把本地图片发给 VLM，拿回结构化意见。

凭据只从环境变量读，脚本内不写任何 key 或绝对路径：
    DSH_ARK_API_KEY  火山方舟 API Key（必填）
    DSH_ARK_BASE     可选，默认 https://ark.cn-beijing.volces.com/api/v3
    DSH_VLM_MODEL    可选，默认 doubao-seed-2-1-pro-260915

用法：
    python vision_review.py <图片路径> [问题文件/内联文本]
"""
import base64
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request

from PIL import Image

BASE = os.environ.get("DSH_ARK_BASE", "https://ark.cn-beijing.volces.com/api/v3")
MODEL = os.environ.get("DSH_VLM_MODEL", "doubao-seed-2-1-pro-260915")

DEFAULT_Q = """你是拼多多面膜类目的电商设计总监。请以货架竞争视角评审这张商品主图，回答五点：
1) 缩略到 120px 时最可能看不清/读错的是什么；
2) 信息层级是否清晰（主标、机制、卖点、规格谁是第一眼）；
3) 有没有违规或高风险表述（化妆品广告法 + 平台规则）；
4) 跟同屏竞品相比，最弱的一项是哪个；
5) 只给一条最该改的具体建议（要能直接执行）。
直接列点回答，不要客套。"""


def key():
    k = os.environ.get("DSH_ARK_API_KEY", "").strip()
    if not k:
        sys.exit("缺少 DSH_ARK_API_KEY 环境变量（不要把 key 写进脚本）")
    return k


def encode(path, max_side=1024):
    im = Image.open(path).convert("RGB")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode(), im.size


def ask(img_path, question):
    b64, size = encode(img_path)
    body = {
        "model": MODEL,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                {"type": "text", "text": question},
            ],
        }],
        "max_tokens": 1200,
    }
    req = urllib.request.Request(
        BASE + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            pl = json.loads(r.read().decode())
        return pl["choices"][0]["message"]["content"], size, pl.get("usage") or {}
    except urllib.error.HTTPError as e:
        return "HTTP %s: %s" % (e.code, e.read().decode()[:300]), size, {}
    except Exception as e:
        return f"ERR {e}", size, {}


if __name__ == "__main__":
    img = sys.argv[1]
    q = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_Q
    ans, size, usage = ask(img, q)
    print(f"图片：{img}  {size}")
    print("—" * 60)
    print(ans)
    if usage:
        print("—" * 60)
        print("usage:", {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens", "total_tokens")})
