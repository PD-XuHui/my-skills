# -*- coding: utf-8 -*-
"""把一次审核驳回原文拆成「可讲 / 不可讲 / 待确认」三栏草稿。

用法：
  py split_rules.py --rejection 驳回.txt --config banned.json --out 可讲不可讲.md

做法：
1. 从驳回原文里抽出被点名的问题表述（引号内文本优先，其次命中词表）。
2. 按固定功能桶归类：事实类放「可讲」，因果/功效/绝对化放「不可讲」，资质类放「待确认」。
3. 输出草稿 + 改写动作清单 + 「先小档验证」检查表。
注意：这是草稿生成器，不是结论。归类结果必须人工确认。
"""
import argparse
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

# 功能桶：判断「这类表述属于可讲还是不可讲」
CAN_TALK = {
    "日期": ["日期", "到期", "生产日期", "保质期", "批次"],
    "规格": ["规格", "毫升", "克数", "件数", "盒装", "净含量"],
    "口感": ["口感", "味道", "口味", "酸甜", "不齁"],
    "喝法": ["喝法", "摇匀", "冷藏", "一天一", "冲泡"],
    "渠道": ["渠道", "官方店", "旗舰店", "发货", "物流"],
    "价格": ["价格", "到手价", "券后", "折扣", "几折", "元"],
}
CANNOT_TALK = {
    "含量数值": ["毫克", "含量", "mg", "克/", "高浓度"],
    "分子量": ["分子量", "道尔顿", "小分子", "易吸收", "吸收率"],
    "专利资质": ["专利", "证书", "认证"],
    "功效": ["补水", "保湿", "修护", "提亮", "抗", "紧致", "淡纹", "祛", "美白"],
    "周期承诺": ["天见效", "周期", "疗程", "坚持用", "持续使用"],
    "绝对化": ["最", "第一", "唯一", "100%", "顶级", "史上"],
}
PENDING = ["进口", "专家", "临床", "检测报告", "销量", "榜单", "首发"]


def classify(term):
    for bucket, keys in CAN_TALK.items():
        if any(k in term for k in keys):
            return "可讲", bucket
    for bucket, keys in CANNOT_TALK.items():
        if any(k in term for k in keys):
            return "不可讲", bucket
    for k in PENDING:
        if k in term:
            return "待确认", "资质类"
    return "待确认", "未分类"


def extract_terms(text, block_words):
    """引号内文本按顿号/逗号/斜杠再切分，得到可逐条归类的短语。"""
    terms = set()
    for m in re.finditer(r"[「『\"“]([^」』\"”]{2,120})[」』\"”]", text):
        raw = m.group(1).strip()
        for part in re.split(r"[、，,；;/／]|以及|和", raw):
            part = part.strip(" 　.。")
            if len(part) >= 2:
                terms.add(part)
    for w in block_words:
        if w and w in text:
            terms.add(w)
    return sorted(terms, key=len, reverse=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rejection", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="驳回后的口径拆解")
    a = ap.parse_args()

    with open(a.rejection, encoding="utf-8-sig") as f:
        text = f.read().strip()
    if not text:
        sys.exit("驳回原文为空")
    with open(a.config, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    block_words = cfg.get("block", [])

    terms = extract_terms(text, block_words)
    buckets = {"可讲": [], "不可讲": [], "待确认": []}
    for t in terms:
        level, bucket = classify(t)
        buckets[level].append((t, bucket))

    L = ["# %s\n" % a.title,
         "> 来源：审核驳回原文（逐字拆解）｜本文件为**草稿**，归类需人工确认\n",
         "## 一、驳回原文要点\n", "```", text[:1200], "```\n",
         "## 二、三栏口径\n",
         "| 可讲 | 不可讲 | 待确认 |", "|---|---|---|"]
    rows = max(len(buckets["可讲"]), len(buckets["不可讲"]), len(buckets["待确认"]))
    for i in range(rows):
        cells = []
        for k in ("可讲", "不可讲", "待确认"):
            if i < len(buckets[k]):
                term, bucket = buckets[k][i]
                cells.append("**%s**（%s）" % (term, bucket))
            else:
                cells.append("")
        L.append("| %s | %s | %s |" % tuple(cells))
    L.append("")
    L.append("## 三、改写动作\n")
    for term, bucket in buckets["不可讲"]:
        L.append("- [ ] 删除或改写：`%s`（%s）→ 换成对应的事实陈述，或整句删掉" % (term, bucket))
    for term, bucket in buckets["待确认"]:
        L.append("- [ ] 先确认依据：`%s`（%s）→ 有证书/授权再保留，否则删" % (term, bucket))
    if not buckets["不可讲"] and not buckets["待确认"]:
        L.append("- [ ] 未识别到明确问题词，手动通读一遍驳回原文")
    L.append("")
    L.append("## 四、执行顺序（不要跳）\n")
    L.append("1. 先把上面两栏补完，形成**唯一口径**（同一批素材共用一套说法）。")
    L.append("2. 只改最小的那一档（例如时长最短的 3–5 条），跑一次审核。")
    L.append("3. 通过后，再批量改剩余全部；改完用 `check_copy.py` 全量扫一遍。")
    L.append("4. 记录本次口径，写进词表 `block`，下次直接拦。")
    L.append("")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("识别词条 %d 个｜可讲 %d / 不可讲 %d / 待确认 %d"
          % (len(terms), len(buckets["可讲"]), len(buckets["不可讲"]), len(buckets["待确认"])))
    print("输出:", a.out)


if __name__ == "__main__":
    main()
