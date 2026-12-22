# 竖版视频规则

- 入口：`scripts/video/record.py`；用法见 `scripts/video/README.md`
- 同源：与图片版同一份 spec 与 `assets/`
- 规格：1080×1440（3:4），30fps，H.264，yuv420p（tv range），无音轨
- 默认 `--motion smooth`：
  - 相机：整份长页面连续滚动（easeInOutCubic，`--glide` 默认 1.2s），不是整页硬切
  - 页内：`assets/video-motion.js` 注册 WAAPI 入场动画（标题/块 stagger、数字滚动、柱图/横条生长、曲线描线、格子点亮、图片淡入），一次演完停在最终态
  - 动画起点：首屏 0.15s；后续页在上一页 `leave + 0.08s` 启动
  - 视频模式隐藏「左滑」提示，保留「AI 生成」角标
- `--motion static`：旧方案（静态 PNG + xfade slideup），页面内无动画，速度快
- 停留：按页面类型与汉字数估算，可用页面 `hold` 覆盖或 `--hold-scale` 统一缩放
- 产物：`<name>.mp4`、`<name>-cover.jpg`、`<name>-beats.txt`、可选 `<name>-phone.mp4`
- 质检：编码前先跑 `check.py`（检查的是最终静态态，即页面未初始化动效时的 DOM），有错误不编码
- 音频：当前无声；配乐/配音在剪辑软件里加

## 验收

```bash
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,pix_fmt,color_range:format=duration,size -of compact out.mp4
ffmpeg -y -hide_banner -loglevel error -ss 5.4 -i out.mp4 -frames:v 1 check_transition.jpg   # 切屏中
ffmpeg -y -hide_banner -loglevel error -ss 0.8 -i out.mp4 -frames:v 1 check_intro.jpg        # 入场中
```

抽帧看：开头入场中、切屏滚动中、章节页格子点亮、数据页柱子生长、引语页、结尾页；确认 1080×1440、30fps、yuv420p、无音轨、字幕清晰。
