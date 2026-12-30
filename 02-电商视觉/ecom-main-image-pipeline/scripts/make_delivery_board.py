# -*- coding: utf-8 -*-
"""交付验收板 v6：面膜 4 张（机制块版）。"""
import os
from PIL import Image, ImageDraw, ImageFont

D = r"D:\Projet with ZHAOYUAN\电商图片工作区\零外主图_v6"
OUT = os.path.join(D, "_交付验收板.png")
FB = "C:/Windows/Fonts/msyhbd.ttc"
F = "C:/Windows/Fonts/msyh.ttc"

ITEMS = [
    ("① 白底搜索图", "面膜_01_白底搜索图_1200.png", "纯 255 白 · 主体占高 82% · 图上零文字"),
    ("② 主图 A · 补水向", "面膜_02_A_补水向_1200.png", "一敷水润 / 深层补水 · 15 片"),
    ("③ 主图 B · 舒缓向", "面膜_02_B_舒缓向_1200.png", "换季干皮 / 一片稳住 · 15 片"),
    ("④ 主图 C · 机制向", "面膜_02_C_机制向_1200.png", "换季囤货 / 买 2 送 1 · 30 片"),
]

CELL, PAD = 500, 24
LAB_H, THUMB = 96, 118
W = len(ITEMS) * (CELL + PAD) + PAD
H = 118 + CELL + LAB_H + THUMB + 42
board = Image.new("RGB", (W, H), "#FFFFFF")
d = ImageDraw.Draw(board)

d.text((PAD, 24), "零外舒缓保湿面膜 · 拼多多主图交付包 v6（机制块版）",
       font=ImageFont.truetype(FB, 35), fill="#222D2C")
d.text((PAD, 70), "定价暂不上图 → 红块改为机制块（到手份数）· 6 项版式体检全部通过 · 对标 23 张竞品",
       font=ImageFont.truetype(F, 20), fill="#7A847E")
d.text((PAD, 94), "机制：1盒(10片)+5片=15片 ｜ 2盒送1盒=30片",
       font=ImageFont.truetype(F, 19), fill="#A0825A")

f_lab = ImageFont.truetype(FB, 25)
f_sub = ImageFont.truetype(F, 19)
f_tiny = ImageFont.truetype(F, 17)

for i, (label, fn, sub) in enumerate(ITEMS):
    p = os.path.join(D, fn)
    x = PAD + i * (CELL + PAD)
    y = 118
    im = Image.open(p).convert("RGB").resize((CELL, CELL), Image.LANCZOS)
    board.paste(im, (x, y))
    d.rectangle([x, y, x + CELL, y + CELL], outline="#DCE4DE", width=2)

    d.text((x, y + CELL + 10), label, font=f_lab, fill="#2F4F3E")
    d.text((x, y + CELL + 46), sub, font=f_sub, fill="#5C645F")

    ty = y + CELL + LAB_H
    d.text((x, ty + 2), "搜索结果页实际大小（120px）→", font=f_tiny, fill="#8A938D")
    th = Image.open(p).convert("RGB").resize((THUMB, THUMB), Image.LANCZOS)
    board.paste(th, (x, ty + 24))
    d.rectangle([x, ty + 24, x + THUMB, ty + 24 + THUMB], outline="#C9D9CD")

board.save(OUT)
print("输出:", OUT, board.size)
