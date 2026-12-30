# -*- coding: utf-8 -*-
"""Seedream 出图适配器（火山方舟 Ark）。

修复要点（2026-11-18 实测）：
1) 模型 ID 必须带日期快照，例如 doubao-seedream-5-5-261028；
   不带后缀的 doubao-seedream-4-0 会返回 InvalidEndpointOrModel.NotFound。
2) watermark 必须显式 False，否则输出图带 AI 水印。
3) 账号若未开通，会返回 ModelNotOpen —— 需在控制台「开通管理」开通。

凭据只从环境变量读，脚本内不写 key 或绝对路径：
    DSH_ARK_API_KEY  必填
    DSH_ARK_BASE     可选

用法：
    python seedream_gen.py "提示词" out.jpg --model doubao-seedream-5-5-261028 --size 1024x1024
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from PIL import Image

BASE = os.environ.get("DSH_ARK_BASE", "https://ark.cn-beijing.volces.com/api/v3")

# 2026-11-18 从 /models 拉到的本账号可见 Seedream 列表（新的在前）
MODELS = [
    "doubao-seedream-5-5-261028",
    "doubao-seedream-5-0-flash-260915",
    "doubao-seedream-5-0-pro-260628",
    "doubao-seedream-4-0-20260415",
]
DEFAULT_MODEL = MODELS[0]
FALLBACK_MODEL = "doubao-seedream-5-0-flash-260915"


def key() -> str:
    k = os.environ.get("DSH_ARK_API_KEY", "").strip()
    if not k:
        sys.exit("缺少 DSH_ARK_API_KEY 环境变量（不要把 key 写进脚本）")
    return k


def _post_once(body, timeout):
    req = urllib.request.Request(BASE + "/images/generations",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key(),
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            err = json.loads(raw)["error"]
            return e.code, {"code": err.get("code"), "message": err.get("message", "")}
        except Exception:
            return e.code, {"code": f"HTTP {e.code}", "message": raw[:200]}
    except Exception as e:
        return 0, {"code": "NetworkError", "message": str(e)[:200]}


def gen(prompt: str, out_path: str, model=DEFAULT_MODEL, size="1024x1024",
        watermark=False, timeout=300, retries=4, fallback=FALLBACK_MODEL) -> str:
    """带重试与降级：5.5 的开通状态偶尔没同步全，会间歇返回 ModelNotOpen。"""
    tried = []
    for attempt in range(1, retries + 1):
        body = {"model": model, "prompt": prompt, "size": size,
                "response_format": "b64_json", "watermark": watermark}
        st, pl = _post_once(body, timeout)
        if st == 200 and pl.get("data"):
            item = pl["data"][0]
            raw = (base64.b64decode(item["b64_json"]) if item.get("b64_json")
                   else urllib.request.urlopen(item["url"], timeout=180).read())
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.save(out_path, quality=95, subsampling=0)
            extra = f" (第 {attempt} 次尝试)" if attempt > 1 else ""
            print(f"saved {out_path} {im.size} model={model}{extra} usage={pl.get('usage')}")
            return out_path

        code, msg = pl.get("code"), pl.get("message", "")
        tried.append(f"{model}: {code}")
        if code == "ModelNotOpen":
            if attempt < retries:
                time.sleep(3 * attempt)
                continue
            if fallback and fallback != model:
                print(f"[warn] {model} 仍报未开通，自动降级到 {fallback}")
                return gen(prompt, out_path, model=fallback, size=size,
                           watermark=watermark, timeout=timeout,
                           retries=2, fallback=None)
            raise SystemExit(
                "模型未开通：" + msg.split(".")[0] +
                "\n去 https://console.volcengine.com/ark → 开通管理 → 视觉模型 → 开通该模型后重试。")
        if code in ("InternalServiceError", "NetworkError", "RateLimitExceeded") and attempt < retries:
            time.sleep(3 * attempt)
            continue
        raise SystemExit(f"出图失败 {code}: {msg[:300]}\n已尝试: {tried}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("out")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--size", default="1024x1024")
    a = ap.parse_args()
    t0 = time.time()
    gen(a.prompt, a.out, a.model, a.size)
    print(f"{time.time() - t0:.1f}s")
