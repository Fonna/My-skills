# 更新记录

## v1.2.1（2026-12-22）放慢滚动节奏

- `--glide` 默认从 0.6s 调整为 1.2s（速度减半，easeInOutCubic 缓动不变），页间滚动更从容
- 示例视频重录：101.9s、约 18.3MB（原 93.5s / 9.3MB），无音轨

## v1.2.0（2026-12-22）丝滑动效视频

- 视频默认改为 `--motion smooth`：连续滚动长图镜头 + 页内 WAAPI 入场动画（标题/块 stagger、数字滚动、柱图/横条生长、曲线描线、格子点亮、图片淡入）
- 新增 `assets/video-motion.js`（`__initMotion` / `__seek(t)` 确定性时间轴）
- Playwright + CDP 逐帧采集 JPEG → ffmpeg 编码，输出标准 yuv420p（tv range），无音轨
- 保留 `--motion static`（静态 PNG + xfade）兜底
- 示例视频重录：93.5s，约 9.3MB；采集+编码约 130s
- 测试增至 42 项

## v1.1.0（2026-12-22）竖版视频模块

- 新增 `scripts/video/record.py`：同一份 spec 输出 1080×1440（3:4）H.264 无声视频
- 输出视频、封面图、卡点表；超过 30MB 自动压手机版
- 按页面类型与字数估算停留时间，支持 `hold` 覆盖 / `--hold-scale` / `--glide` 等选项
- 视频模式自动隐藏「左滑」提示，保留「AI 生成」角标
- 示例成品：`examples/yuan-longping/output/video/yuan-longping.mp4`（93.5s，30fps，约 12.9MB）
- 测试增至 39 项（新增 `tests/test_video.py`）

## v1.0.0（2026-12-22）图片版定稿

- 人物一生人生轨迹卡片：5 种页面、16 种内容块、17 个原创图标、4 套主题
- 小红书 3:4（1080×1440）PNG 输出，最多 18 页
- 真实浏览器质检：压字 / 出界 / 字号 / 字数 / 密度 / 溢出 / 纯文字连页 / 字体提醒
- 混合插画方案：AI 场景插画 + 原创矢量组件；AI 图片带「AI 生成」角标；自动生成 `manifest.md` 与 `publish.md` 插画说明
- 本地直连 AI 生图脚本 `scripts/generate_art.py`（`AGNES_API_KEY` / `AGNES_BASE_URL` / 可选 `HTTPS_PROXY`）
- 示例：袁隆平（最终混合版 15 页，见 `examples/yuan-longping/output/`）
- 测试：31 项单元 + 端到端测试

## 后续计划

- 视频配乐/配音支持（当前无声）
- 更多人物示例与题材
