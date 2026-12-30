# -*- coding: utf-8 -*-
"""faster-whisper 转写（CPU int8），带专有词表提示。

用法：
  py asr_transcribe.py --audio a16k.wav --model small --glossary glossary.txt --out asr_small.json

说明：
- 两个模型各跑一次（small 用于比对、large-v3 用于补缺），不要只跑一个就声称已校对。
- --glossary 传入产品专有词（一行一个或逗号分隔），显著降低同音错字。
"""
import argparse
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")


def load_glossary(path):
    if not path or not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    parts = [p.strip() for p in raw.replace("\n", ",").replace("、", ",").split(",")]
    words = [p for p in parts if p]
    if not words:
        return ""
    return "以下是普通话口播视频。常见词：" + "、".join(words) + "。"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--model", default="small")
    ap.add_argument("--glossary", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lang", default="zh")
    a = ap.parse_args()

    if not os.path.exists(a.audio):
        sys.exit("音频不存在: " + a.audio)

    from faster_whisper import WhisperModel

    model_dir = os.path.dirname(os.path.abspath(a.out))
    prompt = load_glossary(a.glossary)

    t0 = time.time()
    model = WhisperModel(a.model, device="cpu", compute_type="int8",
                         download_root=os.path.join(model_dir, "models"),
                         cpu_threads=os.cpu_count() or 4)
    print("模型就绪 %.1fs" % (time.time() - t0), flush=True)

    t1 = time.time()
    segments, info = model.transcribe(
        a.audio,
        language=a.lang,
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=300),
        initial_prompt=prompt or None,
        condition_on_previous_text=False,
    )
    segs = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
            for s in segments]
    print("转写完成 %.1fs，%d 段" % (time.time() - t1, len(segs)), flush=True)

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"model": a.model, "duration": info.duration, "language": info.language,
                   "glossary_used": bool(prompt), "segments": segs,
                   "text": "".join(x["text"] for x in segs)},
                  f, ensure_ascii=False, indent=1)
    print("输出:", a.out)


if __name__ == "__main__":
    main()
