---
name: video-transcript-crosscheck
description: 把带硬字幕的竖屏短视频转成可直接用于仿写的逐句文案表（时间码＋文案＋存疑标注）。当需要拆解对标视频、把口播视频转成文字、校对 ASR 转写结果、或要为「逐句仿写」准备母版时使用。核心做法是三源交叉：画面内嵌字幕 OCR 作主干，两个不同规模的 ASR 模型只用于补齐与校验，不一致处标注存疑而不是猜。
---

# 视频逐句文案三源交叉校对

## 这个 skill 解决什么

**输入**：一条竖屏短视频（通常本身烧了硬字幕）＋可选的产品词表。
**输出**：一份可仿写的逐句文案表——每句带 `起止时间码 / 文案 / 校对来源 / 存疑标记`，另附连读全文与存疑清单。

不做整段转录就交付。没有时间码的文案不能用来仿写，因为对不上画面。

## 什么时候用

- 要拆解 1–3 支对标视频，提取它的句子顺序和节奏。
- 手里只有视频、没有原始文案，但要做成脚本母版。
- ASR 转写结果读起来通顺但个别词明显错了（人名、品牌名、成分名、数字）。
- 需要判断某句到底是字幕写的还是旁白说的。

## 什么时候不用

- 视频没有硬字幕、且音质很差 → 只能出 ASR 单源稿，**不要声称已校对**，并在输出里写明「单源，未交叉」。
- 只要一句大意、不需要逐句时间码 → 直接听/看，不必跑这条流水线。
- 需要翻译或改写 → 本 skill 只负责「还原原文」，改写是下游脚本环节的事。

## 三步走，顺序不能反

### 1. 抽帧（为 OCR 准备）

```powershell
py scripts/frames_extract.py --video "输入.mp4" --outdir frames --fps 2 --width 1080
```

- 字幕是每 1–2 秒换一次的，**2fps 足够**；再高只是浪费 OCR 时间。
- 命名固定为 `t{秒*10:05d}.jpg`，后续所有脚本靠这个文件名反解时间码，不要改。
- 宽度压到 1080 即可，字幕字号在 OCR 下仍然清晰，再大不提升识别率。

### 2. 两条路并行取文本

**路 A：字幕 OCR（主干）**

```powershell
pwsh -File scripts/ocr_run.ps1 -InDir frames -OutFile ocr.json -Lang zh-Hans-CN -Pattern "t*.jpg"
```

用 Windows 内置 OCR（WinRT `Windows.Media.Ocr`），不联网、不装第三方。它会把每帧识别成若干行，带坐标。

**路 B：ASR 转写（校验）**

先用 ffmpeg 抽出 16k 单声道 wav，再跑两个规模：

```powershell
py scripts/asr_transcribe.py --audio audio16k.wav --model small    --glossary glossary.txt --out asr_small.json
py scripts/asr_transcribe.py --audio audio16k.wav --model large-v3 --glossary glossary.txt --out asr_large.json
```

- 两个模型的用途不同：`small` 快、用来找「和字幕不一致的段落」；`large-v3` 准、用来补字幕被遮挡的句子。
- `--glossary` 传产品专有词（成分名、品牌名、规格词），能显著降低同音错字。没有词表就传空。

### 3. 合成逐句表

```powershell
py scripts/caption_timeline.py --ocr ocr.json --asr-lib asr_large.json --asr-check asr_small.json --video-height 1920 --out 逐句文案.md
```

输出结构：时间码表 → 连读全文 → 存疑清单。

`--video-height` 传画面真实高度（竖屏常见 1920）。不传时脚本用文字位置反推，**画面角上有 logo/水印时会估错字幕带**；这类视频请显式传高度，或直接用 `--band 0.60,0.92` 指定区间。

## 判断标准（这是本 skill 的核心）

1. **字幕优先于 ASR。** 画面内嵌字幕就是原始文案，ASR 听错很正常。只有字幕缺失、遮挡、明显断句时，才用 ASR 补。
2. **两个 ASR 不一致，不猜。** 在表里标 `⚠存疑`，并在存疑清单里写「ASR-large 听成 X / ASR-small 听成 Y / 字幕为 Z」，交给人定。
3. **同一句在不同帧重复识别，取最完整的一次。** 字幕滚入滚出会截断，用「字符数最多且包含关系成立」的那帧。
4. **数字、规格、成分名必须过词表。** 出现词表外的疑似专有词，一律进存疑清单。
5. **语气词保留，用词统一。** 字幕里的「啊/吧/呢」保留（影响节奏）；同一概念的多种写法（如「道尔顿/达尔顿」）按词表归一并在表里注明。
6. **不美化、不补写。** 视频里没有的信息不出现；不是「整理成通顺的话」，是「还原它到底说了什么」。

## 输出格式

```markdown
# 逐句文案｜{视频文件名}｜{时长}s

| # | 时间码 | 文案 | 来源 | 标记 |
|---|---|---|---|---|
| 1 | 0.0–1.6 | …… | 字幕 | |
| 2 | 1.6–2.6 | …… | 字幕+ASR | |

## 连读全文
（按顺序拼成一整段，供直接念）

## 存疑清单
- 第 7 句：「清货链接」ASR-large 听成「左上角」，字幕为「左下角」→ 以字幕为准，标记已消解
```

## 环境事实

- **Windows 专用**：`ocr_run.ps1` 依赖 WinRT OCR，需已安装中文语言包；非 Windows 不可用，改用云端 OCR。
- ASR 用 `faster-whisper`（CPU，`compute_type=int8`）即可，不需要 GPU；首次跑会下载模型，建议先手工放好模型目录。
- ffmpeg 通过 `imageio-ffmpeg` 提供，不必单独装。
- 依赖：`Pillow`、`numpy`、`faster-whisper`、`imageio-ffmpeg`。缺依赖时脚本应显式报错，**不要静默降级成单源**。

## 细节

- 三源校对的具体判例与错字模式 → `references/crosscheck-rules.md`
- 抽帧密度、OCR 语言、ASR 模型选择的取舍 → `references/env-setup.md`
