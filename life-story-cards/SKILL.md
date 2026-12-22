---
name: life-story-cards
description: 【人物一生人生轨迹图文卡片】把一位人物的一生做成 1080×1440（3:4）小红书图文卡片：封面、章节页、事件页、整页引语、结尾页，最多 18 张，附总览图、发布文案、AI 生成标识清单。支持混合插画（AI 场景插画 + 原创矢量组件）。自带真实浏览器压字、越界、最小字号、字数密度、纯文字连页检查。触发词：人生轨迹、人物一生、人物时间线、人物生平卡片、人生卡片、小红书人物图文、人物故事卡片、life story cards。
---

# 人物一生 · 人生轨迹卡片

输入：人物名 + 新闻由头（去世、退休、获奖、周年等）。
输出：一组 1080×1440 PNG（封面 + 8~17 张内页，最多 18 张）+ 总览图 `sheet.jpg` + 发布文案 `publish.md` + 产出清单 `manifest.md`（含 AI 插画时）。
竖版视频模块已实现：`scripts/video/record.py` 用同一份 spec 输出 1080×1440 视频（见文末）。

`$SK` 指本 skill 所在目录。

## 一页一站

| 人生 | 画面 |
|---|---|
| 一生 | 封面底部一条分段色带，每段一个人生阶段 |
| 人生阶段 | `chapter` 章节页：整页阶段色 + 一格一年的生命格子 |
| 一个事件 | `event` 事件页：页头写阶段、年代、年龄，下面是标题与内容块 |
| 本人原话 | `quote` 整页引语 |
| 结尾 | `ending`：一句话 + 三个数字 + 生卒档案 + 来源 |

## 工作流（照做，不要跳步）

### 1. 查资料

读 `references/research.md`。先搜最近 30 天新闻确认由头和人物现状；每个日期、数字、引语有出处，数字至少两处对得上，对不上就写「约」。

### 2. 划阶段、排页

读 `references/story.md`。要点：

- 3~5 个人生阶段，每段一页 `chapter`
- 事件页一页只讲一件事，标题 10 字左右
- 总页数 12~18（硬上限 18，含封面和结尾）
- 纯文字事件页不能连着两页
- 至少一处「差点失败」的事件、一对首尾呼应

### 3. 写 spec

照 `references/schema.md` 写。最快的办法是复制 `examples/yuan-longping/` 整个目录改：

- `spec.json`：最终混合版（4 张 AI 插画 + 矢量组件）
- `spec.vector.json`：纯矢量版（无图片依赖）
- `spec.illustrated.json`：两图对比版

时间写十进制年份：9 月 7 日 ≈ 1930.68，5 月 22 日 ≈ 2021.39（当年第几天 ÷ 365）。

### 4. 生成 AI 插画（可选，混合方案）

读 `references/art.md`。推荐封面 + 3~5 个关键场景用 AI 插画，其余用矢量组件。

配置只放环境变量（不写进仓库）：`AGNES_API_KEY`（必填）、`AGNES_BASE_URL`（默认 `https://apihub.agnes-ai.com/v1`）、`AGNES_MODEL`（默认 `agnes-image-2.5-flash`）；本机直连不通时设置本地代理 `HTTPS_PROXY`（如 `http://127.0.0.1:7897`）。

```bash
# 先看会请求什么（不需要 Key）
python "$SK/scripts/generate_art.py" examples/yuan-longping/prompts --dry-run

# 直接调用官方 API 生成并压缩成 1800px JPEG
uv run --with pillow python "$SK/scripts/generate_art.py" examples/yuan-longping/prompts
```

提示词 JSON 写 `prompt / out / out_dir / size / ratio`；产物放进 `assets/` 后在 spec 里用 `cover.image` 或 `image` 块引用，并写 `"ai_generated": true`。

### 5. 生成

```bash
uv run --with playwright python "$SK/scripts/render.py" person.json -o out
```

（也可以先 `pip install playwright`，再用 `python` 运行；有系统 Chrome 会直接用，没有则 `python -m playwright install chromium`。）

产物：`out/cards.html`、`out/01.png`…、`out/sheet.jpg`、`out/publish.md`、`out/manifest.md`（含 AI 插画时）。

### 6. 修到没有错误

`render.py` 渲染完会自动调用 `check.py` 做真实浏览器检查；有「要改」必须改到 0 再交付：

| 提示 | 意思 | 怎么改 |
|---|---|---|
| 压字 | 两段文字重叠 | 缩短文字或加大间距 |
| 出界 | 文字超出画布 | 缩短或换行 |
| 字太小 | 小于 24px | 放大或删减 |
| DENSE | 一页超过 100 汉字（>115 报错） | 删到 100 以内或拆页 |
| SPARSE | 事件页内容不到 25% 可用高度 | 加内容块或换更高的块 |
| MONOTONE | 连着两页纯文字 | 中间换一页带图/数字/图表的 |
| 溢出 | 内容超出内容区 | 删减内容或拆页 |
| 页数 | 超过 18 页或少于 4 页 | 调整页数 |

### 7. 看图（必须）

先看 `out/sheet.jpg` 总览，再逐页打开 `out/01.png`…。看四件事：封面能不能一眼看懂；文字是否读得清、有没有孤字难看的断行；图表/图标一眼能认出；每页是不是只讲了一件事。

### 8. 写发布文案

读 `references/publish.md`。把标题（≤20 字）、正文（≤1000 字）、话题标签写进 spec 的 `publish`，重新生成 `out/publish.md`。

## 硬规矩

- 画布固定 1080×1440；文字最小 24px；事件页汉字 ≤100（硬上限 115）；总页数 ≤18。
- 第一页必须 `cover`，最后一页必须 `ending`。
- 每个数字、日期、引语必须可归因；争议事件只写可归因的事实，措辞中性；不写与公共事件无关的私人个体姓名。
- 健康与去世原因只用官方或家属公开说法；去世题材语气克制。
- 封面姓名用正文大字；不加二维码、水印、夸张标题党词。
- 每页只讲一件事；标题 10 字左右；正文短句；数字优先画出来。
- 插画用混合方案：数据/图表/章节继续用内置原创矢量组件（`icons`、`people`、图表等）；封面主视觉写 `cover.image`，事件页场景写 `image` 块接本地图片（AI 生图或自有素材）。
- **AI 生成标识（硬规矩）**：凡是 AI 生成的插画，必须在 `cover.image` / `image` 块里写 `"ai_generated": true`；卡片会自动在图片右上角加「AI 生成」角标，`render.py` 自动生成 `manifest.md` 列出每页 AI 资产，并在 `publish.md` 末尾追加插画说明。不要用 AI 生成可辨认的真人肖像。示例见 `examples/yuan-longping/spec.json` 与 `examples/yuan-longping/output/`。
- 字体用系统里的 Noto Serif SC / Noto Sans SC（OFL 开源字体），不要依赖苹方等专有字体做确定性输出。

## 竖版视频（已实现）

入口：`scripts/video/record.py`（说明见 `scripts/video/README.md`，规则见 `references/video.md`）。与图片版共用同一份 spec、插画与质检，无音轨；配乐/配音在剪辑软件里加。

```bash
# 只听时间表（不渲染不编码）
python "$SK/scripts/video/record.py" person.json --plan

# 生成视频（需要 ffmpeg / ffprobe 在 PATH）
uv run --with playwright --with pillow python "$SK/scripts/video/record.py" person.json -o out.mp4
```

- 输出：`out.mp4`（1080×1440，30fps，H.264，yuv420p / tv，无音轨）、`out-cover.jpg`、`out-beats.txt`；原画超过 30MB 时自动补 `out-phone.mp4`
- 默认 `--motion smooth`：连续滚动长图镜头（`--glide` 默认 1.2s）+ 页内入场动画（标题/块 stagger、数字滚动、柱图生长、曲线描线、格子点亮、图片淡入）；一次演完停在最终态
- `--motion static`：旧方案（静态 PNG + xfade 整页滑动），页面内无动画、速度快
- 视频模式自动隐藏「左滑」提示，保留「AI 生成」角标
- 采集性能：smooth 101.9s 成片（3057 帧）约 150~165s；具体见 `scripts/video/README.md`
- 停留：按页面类型与汉字数估算，可用页面 `hold` 覆盖或 `--hold-scale` 统一缩放
- 质检：编码前先跑 `check.py`，有错误不编码

## 文件

```
SKILL.md                        Agent 工作流（本文件）
README.md                       客户使用说明
CHANGELOG.md                    版本记录
requirements.txt                Python 依赖
assets/style.css                版式与 4 套主题（ink / night / rose / forest）
scripts/render.py               生成 HTML + 截 PNG + 总览图 + publish.md + manifest.md + 自动检查
scripts/generate_art.py         本地直连 AI 生图 API（AGNES_API_KEY / AGNES_BASE_URL / 可选 HTTPS_PROXY）
scripts/check.py                单独跑浏览器检查：python check.py out/cards.html
scripts/spec.py                 校验与派生字段（纯 Python，不依赖 Playwright）
scripts/scenes.py               5 种页面：cover / chapter / event / quote / ending
scripts/blocks.py               16 种内容块
scripts/icons.py                17 个原创线性图标
scripts/browser.py              系统 Chrome / Chromium 启动兜底
scripts/video/record.py         竖版视频导出（smooth 连续滚动+页内动效 / static xfade）
scripts/video/README.md         竖版视频用法与选项
assets/video-motion.js          视频页内动效与确定性时间轴（WAAPI + __seek）
references/schema.md            spec 字段与内容块
references/story.md             阶段、页数、文字与节奏
references/research.md          查资料与事实核对
references/publish.md           小红书标题 / 正文 / 标签
references/art.md               AI 插画配置、提示词 JSON 与排错
references/video.md             竖版视频规则与验收
docs/design-notes.md            设计决策与对比记录
docs/delivery.md                客户交付说明
examples/yuan-longping/
  spec.json                     最终混合版（4 张 AI 插画 + 矢量）
  spec.vector.json              纯矢量版
  spec.illustrated.json         两图对比版
  assets/                       4 张 AI 插画（1800×771 JPEG）
  prompts/                      4 个生图提示词 JSON
  output/                       图片版最终定稿产物
  output/video/                 竖版视频产物（mp4 + cover + beats + README）
tests/                          42 项测试（test_core.py + test_video.py）
```

## 常用命令

```bash
# 生成 + 检查（推荐）
uv run --with playwright python "$SK/scripts/render.py" person.json -o out

# AI 插画：先 dry-run 看配置，再直接调用 API
python "$SK/scripts/generate_art.py" examples/yuan-longping/prompts --dry-run
uv run --with pillow python "$SK/scripts/generate_art.py" examples/yuan-longping/prompts

# 竖版视频：先看时间表，再出片
python "$SK/scripts/video/record.py" examples/yuan-longping/spec.json --plan
uv run --with playwright --with pillow python "$SK/scripts/video/record.py" examples/yuan-longping/spec.json -o examples/yuan-longping/output/video/yuan-longping.mp4

# 只生成 HTML 并校验（不需要 playwright）
python "$SK/scripts/render.py" person.json -o out --html-only

# 单独检查（有提醒也算失败）
uv run --with playwright python "$SK/scripts/check.py" out/cards.html --strict

# 跑测试
uv run --with playwright --with pillow python -m unittest discover -s "$SK/tests" -v
```
