# My Skills

个人可复用 skill 库 · 整理于 2026-12-30

**6 个分类 · 25 个 skill**，来自 3 个工作区的收件箱：品牌小红书图文制作工具 8 个、昂刻素材工作区 7 个、电商图片工作区 10 个。

> 浏览版网站：https://pd-xuhui.github.io/skills/ ｜ 仓库索引：[catalog.json](catalog.json)
> 改完 skill 后运行 `node scripts/build-catalog.mjs` 重新生成索引，网站会自动重建。

## 怎么用

- 一个 skill = 一个文件夹，入口是 `SKILL.md`。frontmatter 里的 `name` + `description` 就是「它解决什么、什么时候该用它」。
- 目录约定：`SKILL.md`（步骤 / 判据 / 输出）+ `references/`（细则与范例）+ `scripts/`（可执行脚本）+ `assets/`、`config/`（示例数据与词表）。
- 用之前先看 SKILL.md 的「什么时候用 / 什么时候不用」；看完再读步骤。
- 给 agent 用：把 skill 文件夹放进它的 skill 目录，或直接让它读 `SKILL.md`。

## 分类总览

### 01-合规审核（4）

| skill | 解决的工作流 |
|---|---|
| `lingwai-compliance-gate` | 零外内容放行判定：图文/口播/直播物料/投流素材三档判定（放行/打回/未验收），打回必须写清「改哪一处、改成什么」 |
| `compliance-gate` | 通用文案合规闸门：三档词表批量扫描 + 平台驳回拆成「可讲/不可讲」双清单（带扫描脚本） |
| `ecom-compliance-reject-fix` | 电商平台素材驳回整改：先证伪再动手，拆条款落点与 P0/P1，沉淀「禁用→替换」词表 |
| `lingwai-efficacy-evidence` | 功效证据裁定：对外依据是备案功效栏、不是检测报告；定哪些能讲、哪些只能留档 |

### 02-电商视觉（6）

| skill | 解决的工作流 |
|---|---|
| `ecom-main-image-pipeline` | 电商主图 800×800 流水线：事实 + 文案 + 素图 → 成品 + 三份体检 + 交付说明 |
| `ecom-detail-page-script` | 详情页 12 屏分屏脚本 → 750 宽骨架长图 + 12 项验收 |
| `ecom-detail-component-screen` | 详情页单屏组件（保障卡/成分板/检测板/机制图）：借结构、合规改写、脚本可重跑 |
| `ecom-scene-background-seedream` | 批量出场景底图：提示词尾巴锁死 + 数量三要素 + 出图六检 + 场景冷却台账 |
| `ecom-competitor-sampling` | 竞品素材采样：20 张起逐张拆解 → 归纳版式骨架 → 样稿验证（只借结构不借内容） |
| `lingwai-photo-carousel` | 实拍图 → 调色压字 → 1080×1440 小红书成图 + 机器可读验收报告 |

### 03-短视频制作（4）

| skill | 解决的工作流 |
|---|---|
| `video-transcript-crosscheck` | 带硬字幕短视频 → 逐句文案表（字幕 OCR 作主干 + 两个 ASR 交叉校验，不一致标存疑） |
| `infoflow-script-derive` | 母版骨架 + 任务表 → 批量派生信息流口播脚本，自动查字数与时长 |
| `shotlist-from-script` | 脚本 → 可执行拍摄镜头表：按场景组重排、按句权重分时长、跨任务去重 |
| `certificate-broll-extract` | 证书/资质 PDF → 视频 B-roll 素材包（三色标注、可裁切帧、拆解表 + 机器校验） |

### 04-文案策划（3）

| skill | 解决的工作流 |
|---|---|
| `ecom-copy-library` | 建并维护图上文案库：通用规则 + 分产品库 + 机读 json + 好成分清单 |
| `ecom-listing-copy-table` | 机制需求 → 6 字段事实表 → 链接文案（卖点标题/介绍条/价格/机制条）+ 8 条校验 |
| `lingwai-detail-page-brief` | 详情页多屏文案 → 可直接发设计师或外包的需求文档（先出缺件清单） |

### 05-直播与达人（3）

| skill | 解决的工作流 |
|---|---|
| `lingwai-live-room-kit` | 直播间三件物料（A 图 / 手持板 / 成分板）逐词判定 + 300dpi 印刷件 |
| `ecom-live-assist-package` | 助播 + 中控执行包：开播前核对、时段节奏、口播卡、逼单三连、弹幕问答、下播复盘 |
| `lingwai-kol-traffic` | 达人素材投流全链路：定 A/B 线 → 筛人 → 星图建单 → 拿授权 → 素材入库 |

### 06-项目与交付（5）

| skill | 解决的工作流 |
|---|---|
| `lingwai-demand-intake` | 需求受理闭环：7 项最小信息 + 五步状态机 + 什么算「未交付」与返工口径 |
| `lingwai-final-version-judge` | 多版本文稿定稿判定：四级判据，不按时间新旧，结论落「已判记录」 |
| `content-project-audit` | 内容项目盘点：结论先行 + 成片对账 + 待拍板 + P0–P2 人天与三档方案 |
| `delivery-reconcile` | 成片对账：实测时长 + 首屏文字 → 有片/无片/时长不符/需重剪/只有旧版 + 缺口动作 |
| `ecom-delivery-hygiene` | 交付目录清算：逐张判「可投/待替换/建议归档/非我方产出」，MANIFEST 归档可回滚 |

## 常用串联

**电商出图（来自电商图片工作区清单）**

```
竞品采样(ecom-competitor-sampling)
  → 文案库(ecom-copy-library) / 链接文案表(ecom-listing-copy-table)
  → 主图流水线(ecom-main-image-pipeline) ← 场景底图(ecom-scene-background-seedream)
  → 详情页脚本(ecom-detail-page-script) → 组件屏(ecom-detail-component-screen)
  → 交付清算(ecom-delivery-hygiene)
驳回随时：ecom-compliance-reject-fix ｜ 直播开播前：ecom-live-assist-package
```

**小红书图文（来自品牌小红书图文制作工具清单）**

```
接需求(lingwai-demand-intake) → 定证据口径(lingwai-efficacy-evidence)
  → 写内容 → 出图/物料(lingwai-photo-carousel / lingwai-live-room-kit / lingwai-detail-page-brief)
  → 判合规(lingwai-compliance-gate) → 判版本(lingwai-final-version-judge)
  → 拿达人素材投流(lingwai-kol-traffic)
```

**短视频（来自昂刻素材工作区清单）**

```
video-transcript-crosscheck → infoflow-script-derive → shotlist-from-script
  →（拍摄/剪辑）→ delivery-reconcile → content-project-audit
素材侧：certificate-broll-extract
```

## 容易混的几组（都保留，按场景选）

| 要做的事 | 用哪个 |
|---|---|
| 单条内容/物料能不能发（要凭证原件，出三档判定） | `lingwai-compliance-gate` |
| 批量扫禁用词、驳回后拆「可讲/不可讲」口径（有脚本） | `compliance-gate` |
| 电商主图/创意图被平台驳回后的整改路径 | `ecom-compliance-reject-fix` |
| 多套版本里哪套是定稿 | `lingwai-final-version-judge` |
| 交付目录里哪些能投、哪些要归档 | `ecom-delivery-hygiene` |
| 详情页「给设计师的文案需求文档」 | `lingwai-detail-page-brief` |
| 详情页「12 屏脚本 + 骨架长图渲染」 | `ecom-detail-page-script`（单屏组件用 `ecom-detail-component-screen`） |

## 这次整理的合并说明

- 三个工作区交来 8 + 7 + 10 = 25 个 skill，已全部从 `_收件箱` 移到 6 个分类文件夹。
- 逐条比对 frontmatter 与正文后：**没有发现「同一工作流做两遍」的重复 skill，25 个全部保留，没有合并、没有删减**。上面那些近亲 skill 的边界已写清，按场景选，不要合并。
- 每个工作区原来的 `清单.md`（含来源文件、未封装条目、使用注意事项）移到了 `_来源/`。

## 已知依赖与维护提醒

- **lingwai-\*** 8 个 skill 的 `scripts/` 是空的，SKILL.md 里引用的脚本仍在原工作区 `D:\Projet with ZHAOYUAN\品牌小红书图文制作工具`（原地复用）。换机或换品牌前，要把脚本一并搬来或改基路径。
- 合规类 4 个 skill 的平台/法规口径，建议每 6 个月重核一次。
- references 里保留了原品牌示例（零外）和公开可查的备案信息；对外分享前再脱敏一次。
- 依赖：Python 3（Pillow / numpy / python-pptx）、PowerShell；个别脚本需要环境变量 `DSH_ARK_API_KEY` / `DSH_ARK_BASE`。
