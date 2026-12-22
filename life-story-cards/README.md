# life-story-cards · 人物一生人生轨迹卡片

把一位人物的一生做成一组 1080×1440（3:4）小红书图文卡片：封面、章节页、事件页、整页引语、结尾页，最多 18 张，附总览图、发布文案与 AI 生成标识清单。

- **适合**：人物去世、退休、获奖、周年等由头的生平回顾
- **输出**：PNG 序列 + `sheet.jpg` + `cards.html` + `publish.md` + `manifest.md`；可另出 1080×1440 竖版视频 + 封面 + 卡点表
- **插画**：混合方案（AI 场景插画 + 原创 HTML/CSS/SVG 矢量组件；AI 图片带「AI 生成」角标）
- **平台**：小红书图文（1080×1440，3:4）+ 竖版视频（1080×1440，30fps，H.264，无声）

完全独立重写的原创实现：只借鉴「声明式内容 → 确定性渲染 → 质量门禁」的抽象思路，不包含任何来自其他仓库的代码、文案、图标或素材。详见 [docs/design-notes.md](docs/design-notes.md)。

## 直接看成品

最终定稿：[examples/yuan-longping/output/](examples/yuan-longping/output/)

![最终混合版总览图](examples/yuan-longping/output/sheet.jpg)

成品包含：

- `01.png` … `15.png`：1080×1440 逐页成图
- `sheet.jpg`：总览图
- `cards.html`：全部页面（浏览器直接打开）
- `publish.md`：标题 / 正文 / 话题标签（末尾自动附 AI 插画说明）
- `manifest.md`：产出清单与 AI 生成标识
- `README.md`：本组成品说明

AI 标识：第 01、04、06、08 页的 AI 插画右上角有「AI 生成」角标，第 04/06/08 页图下标注「场景示意」；其余 11 页全部为原创矢量组件与文字排版（非 AI 生成）。

## 目录结构

```
life-story-cards/
├── SKILL.md                      Agent 工作流
├── README.md                     本说明
├── CHANGELOG.md                  版本记录
├── requirements.txt              Python 依赖
├── assets/                       style.css（版式与主题）+ video-motion.js（视频页内动效）
├── scripts/
│   ├── render.py                 生成 HTML + 截图 + 总览图 + publish.md + manifest.md + 检查
│   ├── generate_art.py           本地直连 AI 生图 API
│   ├── check.py                  真实浏览器质量检查
│   ├── spec.py / scenes.py / blocks.py / icons.py / browser.py
│   └── video/                    竖版视频模块（record.py + README）
├── references/                   schema / story / research / publish / art / video
├── docs/                         design-notes / delivery（客户交付说明）
├── examples/yuan-longping/       完整示例（自包含）
│   ├── spec.json                 最终混合版（4 张 AI 插画 + 矢量）
│   ├── spec.vector.json          纯矢量版
│   ├── spec.illustrated.json     两图对比版
│   ├── assets/                   4 张 AI 插画（1800×771 JPEG）
│   ├── prompts/                  4 个生图提示词 JSON
│   └── output/                   图片版定稿产物（含 video/ 视频产物）
└── tests/                        test_core.py + test_video.py（42 项测试）
```

## 快速开始

### 1. 环境

- Python 3.10+
- Playwright（渲染和检查用；优先使用系统 Chrome，没有则 `python -m playwright install chromium`）
- Pillow（可选，AI 生图结果转 1800px JPEG 用）
- 字体：Noto Serif SC / Noto Sans SC（SIL OFL 1.1 开源字体）。Windows 上一般已装 `NotoSansSC-VF.ttf` / `NotoSerifSC-VF.ttf`；Linux / macOS 可安装 Google Noto 或思源黑体 / 宋体

### 2. 渲染示例

```bash
# 在 skill 根目录运行
uv run --with playwright python scripts/render.py examples/yuan-longping/spec.json -o out

# 也可以只看校验、不截图（不需要 playwright）
python scripts/render.py examples/yuan-longping/spec.json -o out --html-only
```

`out/` 里会得到：

- `cards.html`：全部页面（可直接在浏览器打开）
- `01.png` … `15.png`：每页 1080×1440
- `sheet.jpg`：总览图
- `publish.md`：标题 / 正文 / 话题标签（spec 写了 `publish` 时）
- `manifest.md`：产出清单与 AI 生成标识（含 AI 插画时自动生成）

### 3. 做自己的卡片

1. 复制 `examples/yuan-longping/` 整个目录（只做矢量版可从 `spec.vector.json` 开始）
2. 按 [references/schema.md](references/schema.md)、[references/story.md](references/story.md)、[references/research.md](references/research.md) 改内容
3. 渲染并把「要改」修到 0
4. 按 [references/publish.md](references/publish.md) 写发布文案

## AI 插画（本地直连 API）

脚本 [scripts/generate_art.py](scripts/generate_art.py) 直接调用官方 `POST https://apihub.agnes-ai.com/v1/images/generations`，不内置任何服务器转发：

```powershell
$env:AGNES_API_KEY = "<你的 Key>"          # 不要贴进对话或写进仓库
# 本机网络直连不通时，启动本机代理后设置：
$env:HTTPS_PROXY = "http://127.0.0.1:7897"

python scripts/generate_art.py examples/yuan-longping/prompts --dry-run
uv run --with pillow python scripts/generate_art.py examples/yuan-longping/prompts
```

- `AGNES_BASE_URL`（默认官方地址）、`AGNES_MODEL`（默认 `agnes-image-2.5-flash`）均可通过环境变量覆盖
- 提示词 JSON 在 [examples/yuan-longping/prompts/](examples/yuan-longping/prompts/)，每张图写 `out` 文件名，自动压缩成 1800px JPEG
- 详细说明见 [references/art.md](references/art.md)

> 实测记录（2026-12-22）：本机直连所有 `agnes-ai.com` 域名 TCP 超时，属于网络可达性问题；启动本机代理设置 `HTTPS_PROXY` 后即可本地直连，不需要任何服务器中转。已生成的 4 张 AI 插画已落盘在 `examples/yuan-longping/assets/`，离线也能渲染。

## 质量门禁

`scripts/check.py` 在真实浏览器里按 DOM 测量：

- 每页尺寸 1080×1440、页数 4~18
- 文字最小 24px
- 文字两两碰撞（压字）、出界、贴边
- 每页汉字数（事件页 >100 提醒，>115 报错）
- 事件页内容填充率（<25% 提醒）、内容溢出
- 连续两页纯文字（MONOTONE）
- 图片未加载、字体缺失提醒

```bash
uv run --with playwright python scripts/check.py out/cards.html
uv run --with playwright python scripts/check.py out/cards.html --strict
```

## 竖版视频

用同一份 spec 输出 1080×1440（3:4）H.264 无声视频，与图片版共用内容、插画与质检。默认 `--motion smooth`：**连续滚动长图 + 页内入场动画**（标题/块 stagger、数字滚动、柱图生长、曲线描线、格子点亮、图片淡入），演完停在最终态；`--motion static` 保留旧的静态页 + xfade 方案。

```bash
# 只看时间表
python scripts/video/record.py examples/yuan-longping/spec.json --plan

# 生成视频（需要 ffmpeg / ffprobe 在 PATH）
uv run --with playwright --with pillow python scripts/video/record.py \
  examples/yuan-longping/spec.json -o examples/yuan-longping/output/video/yuan-longping.mp4
```

- 输出：`yuan-longping.mp4`（101.9s，30fps，yuv420p，约 18.3MB）、`yuan-longping-cover.jpg`、`yuan-longping-beats.txt`；原画超过 30MB 时自动补 `-phone.mp4`
- 示例成品在 [examples/yuan-longping/output/video/](examples/yuan-longping/output/video/)（说明见该目录 `README.md`）
- 说明：示例 mp4 约 18.3MB，默认不入 Git（`.gitignore` 已忽略），本地生成或作为客户交付包/Release 附件分发；封面与卡点表已入库
- 选项与停留规则见 [scripts/video/README.md](scripts/video/README.md)；规则与验收见 [references/video.md](references/video.md)
- smooth 采集 + 编码本机约 158 秒（3057 帧）；`--motion static` 约 10~20 秒但无页内动画
- 视频模式自动隐藏「左滑」提示；当前无音轨，配乐/配音在剪辑软件里加

## 测试

```bash
python -m unittest discover -s tests -v                                                # 纯逻辑测试
uv run --with playwright --with pillow python -m unittest discover -s tests -v         # 含端到端浏览器检查
```

## 交付与授权

- 客户交付说明见 [docs/delivery.md](docs/delivery.md)
- 版本记录见 [CHANGELOG.md](CHANGELOG.md)
- 正式售卖前请补充授权范围、价格与售后条款（`docs/delivery.md` 已留出位置）

## 局限

- 事实靠查资料，引擎只负责排版与检查
- 竖版视频当前无音轨（配乐/配音需在剪辑软件里加）；smooth 模式逐帧采集约 2 分钟（可用 `--motion static` 换速度）
- AI 生图需要可访问的 API 网络与 Key；本机网络不能直连时要设置本地代理 `HTTPS_PROXY`
- 读者设备没有 Noto 字体时字形会有差异，渲染前请确认本机已装上述字体
