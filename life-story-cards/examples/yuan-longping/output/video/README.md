# 袁隆平 · 竖版视频产物

由 `scripts/video/record.py` 从同一份 `../../spec.json` 生成（smooth 模式：连续滚动 + 页内动效），与图片版同源。

> `yuan-longping.mp4` 约 18.3MB，默认 **不入 Git**（见 skill 根目录 `.gitignore`），保留在本地交付包内；需要时用下面的命令重新生成，或作为 GitHub Release 附件分发。封面图、卡点表与本说明已入库。

| 文件 | 内容 |
|---|---|
| `yuan-longping.mp4` | 1080×1440（3:4），30fps，H.264（yuv420p / tv），无音轨，101.9 秒，约 18.3MB |
| `yuan-longping-cover.jpg` | 封面图（第一页最终态） |
| `yuan-longping-beats.txt` | 卡点表：15 页到达 / 离开 / 停留时间 |

说明：

- 15 页竖排长页面，页间连续滚动（easeInOutCubic，1.2s，约半速），不是整页硬切
- 页内入场动效：封面数字滚动/色带生长、章节页生命格子逐格点亮、事件页块 stagger/大数字滚动/柱图生长/图片淡入、引语与结尾依次入场；演完停在最终态
- 视频模式隐藏了「左滑」提示；4 张 AI 插画的「AI 生成」角标保留
- 原画约 18.3MB，未触发 30MB 手机版压缩阈值
- 本机采集 + 编码耗时约 158 秒（3057 帧）
- 旧静态页 + xfade 方案可用 `--motion static` 复现

## 重新生成

```bash
# 在 skill 根目录运行（需要 ffmpeg / ffprobe 在 PATH）
uv run --with playwright --with pillow python scripts/video/record.py \
  examples/yuan-longping/spec.json -o examples/yuan-longping/output/video/yuan-longping.mp4
```

先看时间表：`python scripts/video/record.py examples/yuan-longping/spec.json --plan`
