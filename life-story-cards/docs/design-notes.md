# 设计记录

更新日期：2026-12-22

图片版状态：**已定稿（2026-12-22）**；竖版视频：**已实现（2026-12-22）**。

## 定位

- 题材：先只做「人物一生 · 人生轨迹」，其他题材后续再扩展
- 平台：小红书 3:4 图文（1080×1440），最多 18 张
- 输出：PNG 序列 + 总览图 + 发布文案（标题 / 正文 / 标签）

## 为什么重写

上游 `z-life-trajectory-v2` 仓库（`tjxj/z-skills`）根目录与其 skill 目录都没有 LICENSE，GitHub 识别为 `license: null`，按默认著作权保留全部权利，不能直接改造销售。本项目从第一性原理重写：

- 不使用上游任何代码、文案、主题色、图标路径、示例人物与数据
- 只保留抽象方法：一条主线贯穿多页、声明式 spec → 确定性渲染 → 质量门禁 → 派生文案
- 技术栈换成 HTML/CSS 组件 + Playwright 截图（上游是 Python 拼 SVG + SMIL 动画）
- 目标平台从公众号长图改成小红书图文，去掉公众号兼容层（SVG/SMIL lint、embed 等）

## 决策记录

### 1. 题材与输出形态（2026-12-22 已确认）

- 先做人物一生人生轨迹
- 输出形态评估：小红书图文笔记（12~18 张 1080×1440 PNG）为主，视频笔记作为后续可选衍生（需 BGM/剪辑，静音循环视频不如图文适合）

### 2. 插画来源（2026-12-22 对比实验完成，**已定稿：混合方案**）

用户 2026-12-22 要求：**先按混合方案实现并记录，等成品出来看效果再对比后做最后确认。**

原方案：HTML/CSS 原创矢量组件（`icons`、`people`、图表、格子等）为核心，schema 预留 `image` 块接口接本地图片。

**第一轮对比实验（2026-12-22）**

- 生成通道：实验时本机直连 Agnes 超时，临时经服务器 mihomo 代理调用 `agnes-image-2.5-flash`（2K，21:9，价格自检 free / 0¢）
- 提示词：`examples/yuan-longping/prompts/cover.json`、`examples/yuan-longping/prompts/single-plant.json`
- 产物（原图 3136×1344 PNG，已压缩为 1800×771 JPEG 供示例使用）：
  - 封面主视觉 `examples/yuan-longping/assets/cover-rice-field.jpg`（388KB）：晨光金色稻田 + 远处戴斗笠的背影
  - 事件页场景 `examples/yuan-longping/assets/single-rice-plant.jpg`（231KB）：一株稻穗立在稻田里
- 接入位置：
  - 封面新增 `cover.image`（`src / alt / height / caption`）
  - 事件页用 `image` 块（支持 `caption`）
- 对比规格：`examples/yuan-longping/spec.vector.json`（纯矢量）与 `spec.illustrated.json`（封面 + 第 6 页接入 AI 插画），均为 15 页、检查 0 错误 0 提醒

**最终混合版（2026-12-22 定稿）**

- 规格：`examples/yuan-longping/spec.json`，输出目录 `examples/yuan-longping/output/`
- AI 插画共 4 张（封面 + 第 4、6、8 页）：`cover-rice-field.jpg`、`school-hunan.jpg`、`single-rice-plant.jpg`、`wild-rice-hainan.jpg`；提示词对应 `examples/yuan-longping/prompts/` 下 `cover.json`、`school-hunan.json`、`single-plant.json`、`wild-rice-hainan.json`
- AI 标识机制：
  - 卡片内：AI 图片右上角「AI 生成」角标（`ai_generated: true`），下方 caption「场景示意」
  - 输出目录：自动生成 `manifest.md`，逐页列出 AI 生成资产与非 AI 元素
  - 发布文案：`publish.md` 自动附加插画说明（第 01、04、06、08 页含 AI 生成插画）
- 其余 11 页（章节页、数据图表、时间线、引语、结尾页）全部为原创 HTML/CSS/SVG 矢量组件

### 2.1 本地直连 API 改造（2026-12-22）

用户要求不要通过服务器转发，按正常方式在本机配置 AI 生图 API。核查与改造：

- 本地可达性实测：本机直连 `agnes-ai.com` 全部子域（`apihub` / `api` / `platform` / `wiki` / 主域）TCP 超时；多个公共 DNS（阿里 223.5.5.5 / DNSPod）解析出的 IP 直连同样超时；服务器直连也超时，走代理才通 → 结论是**网络可达性限制，不是脚本或 Key 问题**
- 本机已安装 Clash Verge（mixed-port `7897`，当前核心未运行）；启动本机 Clash Verge 并设置 `HTTPS_PROXY=http://127.0.0.1:7897`（或开启系统代理）即可本地直连，无需服务器
- 2026-12-22 用户确认：**先不启动本地代理**。AI 生图脚本保留直连配置（不内置服务器转发）；已生成的 4 张 AI 插画已落盘到 `examples/yuan-longping/assets/`，后续渲染、检查和修改版式均可离线完成
- 新增 `scripts/generate_art.py`：直接调用官方 `POST {AGNES_BASE_URL}/images/generations`，配置只从环境变量/命令行读取（`AGNES_API_KEY`、`AGNES_BASE_URL`、`AGNES_MODEL`，urllib 自动支持标准 `HTTPS_PROXY`），不含任何服务器地址或转发逻辑；支持 `--dry-run`、批量提示词、自动下载、1800px JPEG 压缩
- 新增 `references/art.md` 记录环境变量、提示词 JSON 字段、连通性检查与排错
- 验证：`--dry-run` 输出官方端点与 4 个提示词；完整调用链路（POST → 下载 → 缩放 JPEG）单张实测通过

**观察结果**

| 维度 | 纯矢量 | AI 生图（本轮实测） |
|---|---|---|
| 表现力 / 记忆点 | 图表、格子、图标清晰稳定；封面和情感场景偏信息图 | 封面与关键场景一眼入戏，小红书质感明显更强 |
| 跨页一致性 | 100% 可控 | 本轮四张色调/笔触很一致；跨 10+ 张仍需挑图并统一提示词 |
| 稳定性 / 可控性 | 确定、可复现 | 随机；图中不放文字，文字仍由 HTML 排版 |
| 成本 / 依赖 | 零外部依赖 | 需要 API / 网络；本轮限免 0¢，约 20~30 秒/张 |
| 版权 / 肖像 | 完全自有 | 需注意平台条款与素材授权；本轮不生成可辨认真人脸，只用背影/场景 |
| 体积 | HTML 44KB | 最终版嵌入后 HTML 1963KB（4 张 1800px JPEG，约 1.4MB） |

**最终方案（2026-12-22 定稿）**：混合方案——封面 + 3~5 个关键情感/转折场景用 AI 插画（`cover.image` / `image`，必须标 `ai_generated: true`），数据、图表、时间线、章节页继续用原创矢量组件；纯矢量作为无网络/无素材时的兜底。最终示例：`examples/yuan-longping/spec.json` → `examples/yuan-longping/output/`。

### 3. 字体与版权

- 使用 Noto Serif SC / Noto Sans SC（SIL OFL 1.1，可商用、可再分发）
- 不打包、不依赖苹方等系统专有字体
- 示例人物选用已公开报道的公众人物（袁隆平），事实来自公开报道并标注来源；正式商用内容需自行复核素材与人物肖像/名誉相关合规
- AI 插画只画场景与背影，不生成可辨认的真人肖像；商用前需确认所用生图平台条款与图片授权

## 技术方案

- Python 3 + HTML/CSS + Playwright（优先系统 Chrome）逐页截图 PNG
- `spec.py` 纯 Python 校验 + 派生（阶段、年龄、页码等），可单测
- `scenes.py` / `blocks.py` / `icons.py` 负责页面与内容块，全部原创
- `check.py` 在真实浏览器里测 DOM：尺寸、页数、最小字号、压字、出界、贴边、字数、填充率、纯文字连页、图片加载
- `render.py` 一条命令完成生成 + 截图 + 总览图 + 发布文案 + 自动检查
- `scripts/video/record.py` 复用同一份 spec 与 `scenes`：默认 smooth（`assets/video-motion.js` 页内动效 + 连续滚动，逐帧采集 → ffmpeg 编码）；`--motion static` 为静态页 + xfade 兜底（详见下文第 4 节）

### 4. 竖版视频模块（2026-12-22 已实现；v1.2.0 升级为丝滑动效）

- 入口：`scripts/video/record.py`；规则：`references/video.md`；用法：`scripts/video/README.md`
- **v1.1.0（初版）**：同一份 spec → Playwright 逐页 1080×1440 PNG → ffmpeg `xfade=slideup` 整页切换（现保留为 `--motion static` 兜底，速度快、页面内无动画）
- **v1.2.0（当前默认 `--motion smooth`，方案 B）**：
  - 页面注入 `assets/video-motion.js`：WAAPI 注册页内入场动画 + `window.__initMotion(schedule)` / `window.__seek(t)` 确定性时间轴
  - 相机：整份长页面连续滚动（easeInOutCubic，`--glide` 默认 1.2s），像滑动态长图，不是整页硬切
  - 页内动效（一次演完停最终态）：封面数字滚动/色带长出/主图淡入；章节页生命格子逐格点亮；事件页标题→导语→块 stagger、大数字滚动、柱图/横条从 0 生长、曲线描线、时间线/列表逐项出现、图标/标签弹出、图片淡入；引语/结尾依次入场
  - 采集：Playwright + CDP `Page.captureScreenshot`（JPEG）逐帧 → ffmpeg `image2pipe` 编码；`scale=in_range=full:out_range=tv,format=yuv420p` 输出标准 yuv420p（tv range）
  - 动画在上一页离开时即启动（首屏 0.15s），滑入时已动起来；视频模式隐藏「左滑」提示，保留「AI 生成」角标
  - 停留规则不变：按页面类型与汉字数估算（单页上限 12s，末页 +1s）；`hold` 可覆盖，`--hold-scale` 统一缩放
  - 性能：101.9s / 3057 帧采集+编码约 150~165s（static 约 10~20s）
- 规格：1080×1440（3:4），30fps，H.264（libx264 / yuv420p），无音轨
- 输出：`<name>.mp4`、`<name>-cover.jpg`（第一页最终态）、`<name>-beats.txt`；原画超过 30MB 时自动补 `<name>-phone.mp4`
- 示例成品：`examples/yuan-longping/output/video/yuan-longping.mp4`（101.9s，约 18.3MB）；抽帧验证了入场中（0.8s）、滚动切屏中（5.7s）、章节格子（6.3s）、第 6 页、数据页柱子（78.3s）、结尾页

## 已实现

- 5 种页面：cover / chapter / event / quote / ending
- 16 种内容块：stat / timeline / text / bullets / chips / quote / life_grid / calendar / bars / compare / scale / curve / people / icons / image / spacer
- 17 个原创图标；4 套主题（ink / night / rose / forest）
- 15 页示例（袁隆平）自包含在 `examples/yuan-longping/`：`spec.json`（最终混合版）、`spec.vector.json`、`spec.illustrated.json`，最终产物在 `output/`
- 封面插画位 `cover.image` 与事件页 `image` 块（本地图片自动转 data URI）
- AI 生成标识：卡片内「AI 生成」角标 + 自动生成 `manifest.md` + `publish.md` 插画说明
- `scripts/generate_art.py`：本地直连文生图 API（环境变量配置 + 可选本地代理）
- `scripts/video/record.py` + `assets/video-motion.js`：丝滑动效竖版视频（连续滚动 + 页内动画；static 兜底）
- 42 项测试（`test_core.py` + `test_video.py`，含端到端浏览器检查）

## 未实现 / 后续

- 位图素材库与素材授权记录
- 更多题材（年度复盘、公司周年等）
- 视频配乐/配音（当前视频无声，在剪辑软件里加）
