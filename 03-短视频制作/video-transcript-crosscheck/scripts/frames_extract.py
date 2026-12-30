# -*- coding: utf-8 -*-
"""按固定 fps 抽帧，文件名 t{秒*10:05d}.jpg，供 OCR 反解时间码。

用法：
  py frames_extract.py --video in.mp4 --outdir frames --fps 2 --width 1080
"""
import argparse
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def get_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--fps", type=float, default=2.0)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--keep", action="store_true", help="保留 outdir 里已有帧")
    a = ap.parse_args()

    if not os.path.exists(a.video):
        sys.exit("视频不存在: " + a.video)
    os.makedirs(a.outdir, exist_ok=True)

    if not a.keep:
        removed = 0
        for f in os.listdir(a.outdir):
            if f.lower().endswith((".jpg", ".png")):
                os.remove(os.path.join(a.outdir, f))
                removed += 1
        if removed:
            print("清理旧帧:", removed)

    ff = get_ffmpeg()
    raw = os.path.join(a.outdir, "raw_%05d.png")
    vf = "fps=%s,scale=%d:-1" % (a.fps, a.width)
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", a.video,
           "-vf", vf, "-start_number", "0", raw]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg 失败: " + (r.stderr or "")[:400])

    files = sorted(f for f in os.listdir(a.outdir) if f.startswith("raw_"))
    for i, fn in enumerate(files):
        t = i / a.fps
        new = "t%05d.png" % int(round(t * 10))
        os.replace(os.path.join(a.outdir, fn), os.path.join(a.outdir, new))
    print("帧数:", len(files), "| fps:", a.fps, "| 输出:", a.outdir)


if __name__ == "__main__":
    main()
