# 竖版视频模块

把同一份 spec 做成 1080×1440（3:4）H.264 无声视频，与图片版共用内容、插画与质检。

默认 `--motion smooth`：**连续滚动长图 + 页内入场动画**（滚动如长图、页内数字/柱图/格子/文字依次动）。
`--motion static` 保留旧方案：静态页 + xfade slideup 整页切换。

## 用法

```bash
# 只看时间表（不渲染不编码）
python scripts/video/record.py examples/yuan-longping/spec.json --plan

# 生成视频（推荐用 uv 带齐 playwright + pillow）
uv run --with playwright --with pillow python scripts/video/record.py \
  examples/yuan-longping/spec.json -o examples/yuan-longping/output/video/yuan-longping.mp4

# 旧方案兜底（快，无页内动画）
python scripts/video/record.py examples/yuan-longping/spec.json -o out.mp4 --motion static
```

## 两种模式

| 模式 | 说明 |
|---|---|
| `smooth`（默认） | 连续滚动相机 + 页内 WAAPI 入场动画；逐帧采集 → ffmpeg；最像「动态长图」 |
| `static` | 每页静态 PNG + xfade 整页滑动；页面内无动画，速度快 |

## 动画（smooth）

- **相机**：15 页竖排长页面，页间连续滚动（easeInOutCubic，`--glide` 默认 1.2s），不是整页硬切；
- **页内入场**（一次演完停在最终态，阅读时不再动）：
  - 封面：姓名/钩子/由头/主图淡入上移、阶段色带从左长出、大数字从 0 滚上去
  - 章节页：阶段号/标题/文案入场、生命格子逐格点亮
  - 事件页：标题→导语→内容块 stagger；大数字滚动、柱图/横条从 0 生长、曲线描线、时间线条目/列表依次出现、图标/标签弹出、图片淡入上移
  - 引语页：引号/正文/署名依次入场；结尾页：数字滚动 + 档案行依次入场
- 每页动画在上一页离开时即启动（首屏 0.15s 起），滑入时已经动起来；
- 视频模式自动隐藏「左滑」提示，保留「AI 生成」角标。

## 输出

| 文件 | 内容 |
|---|---|
| `<name>.mp4` | 1080×1440，30fps，H.264（libx264，yuv420p / tv range），无音轨 |
| `<name>-cover.jpg` | 封面图（第一页最终态） |
| `<name>-beats.txt` | 卡点表（每页到达 / 离开 / 停留） |
| `<name>-phone.mp4` | 当原画超过 `--phone-mb`（默认 30MB）时自动压缩 |

## 选项

| 选项 | 默认 | 说明 |
|---|---|---|
| `--motion` | smooth | `smooth` 连续滚动 + 页内动效；`static` 静态页 + xfade |
| `--glide` | 1.2 | 切屏滚动时长（秒） |
| `--fps` | 30 | 帧率 |
| `--width` | 1080 | 宽度，高度按 3:4 推导（1080→1440） |
| `--crf` | 18 | x264 画质（越小越清晰） |
| `--preset` | medium | x264 preset |
| `--hold-scale` | 1.0 | 统一缩放每页停留时间 |
| `--phone-mb` | 30 | 手机版阈值，0 关闭 |
| `--plan` | - | 只打印时间表 |
| `--work-dir` / `--keep-frames` | - | 保留中间 HTML/PNG |
| `--no-check` | - | 跳过浏览器质检 |

## 停留规则

按每页汉字数与页面类型估算（`default_hold`）：

- cover：`max(4.0, 1.4 + 0.06×汉字)`
- chapter：`max(3.2, 1.6 + 0.06×汉字)`
- event：`max(3.4, 1.4 + 0.07×汉字)`
- quote：`max(3.8, 1.8 + 0.08×汉字)`
- ending：`max(5.0, 1.8 + 0.07×汉字)`
- 单页上限 12s；最后一页额外 +1s；页面里写 `hold` 可精确覆盖

## 实现方式

- **smooth**：`scenes.build_document(..., video=True)` 注入 `assets/video-motion.js`（定义 `window.__initMotion` / `window.__seek`）→ `check.py` 质检 → Playwright 打开页面调用 `__initMotion(schedule)` → 按 30fps 逐帧 `__seek(t)` + CDP `Page.captureScreenshot`（JPEG）→ 管道喂 ffmpeg 编码（`scale=in_range=full:out_range=tv,format=yuv420p`）→ 封面 + 卡点表 + 可选手机版
- **static**：Playwright 逐页截 PNG → ffmpeg `xfade=transition=slideup` 合成
- 性能参考：本机 smooth 101.9s / 3057 帧约 150~165s（静态页模式约 10~20s）

## 依赖

- Playwright（+ Chrome/Chromium）
- Pillow（封面 JPEG，static 模式）
- ffmpeg / ffprobe（系统工具，需在 PATH）
