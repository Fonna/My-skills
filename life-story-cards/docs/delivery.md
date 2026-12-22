# 客户交付说明

## 交付内容

- 技能包目录 `life-story-cards/`（脚本、文档、主题样式、示例、测试）
- 示例成品：`examples/yuan-longping/output/`（15 张 1080×1440 PNG + 总览图 + HTML + 发布文案 + AI 标识清单）
- 竖版视频：`scripts/video/record.py` + 示例成品 `examples/yuan-longping/output/video/`（mp4 + 封面 + 卡点表）
- 说明：示例 mp4（约 18.3MB）默认不入 Git，随客户交付包附带或上传到 GitHub Release；封面、卡点表与说明已入库
- 说明文档：`README.md`（使用）、`SKILL.md`（Agent 工作流）、`references/`（字段 / 故事 / 查证 / 文案 / 生图 / 视频）
- 设计记录：`docs/design-notes.md`

## 客户侧环境

- Python 3.10+；Chrome/Chromium；Playwright；Pillow（可选）；ffmpeg / ffprobe（视频导出用）；Noto Serif SC / Noto Sans SC 字体
- 若使用 AI 插画：需配置 `AGNES_API_KEY`（以及可访问的网络 / 本地代理 `HTTPS_PROXY`；也可用 `AGNES_BASE_URL` 指向兼容网关）

## 验收方式

1. 运行 `uv run --with playwright python scripts/render.py examples/yuan-longping/spec.json -o out`
2. 确认生成 15 张 PNG、`sheet.jpg`、`cards.html`、`publish.md`、`manifest.md`，检查输出 0 错误 0 提醒
3. 查看 `examples/yuan-longping/output/` 作为参考成品
4. （可选）导出视频：`uv run --with playwright --with pillow python scripts/video/record.py examples/yuan-longping/spec.json -o out.mp4`（默认 smooth 丝滑动效；加 `--motion static` 用快速静态页方案）
5. 运行测试：`uv run --with playwright --with pillow python -m unittest discover -s tests`

## 定制与改版

- 换人物：复制 `examples/yuan-longping/` 目录，改 `spec.json` / `spec.vector.json` 与 `assets/`
- 换主题：`spec.json` 的 `theme`（ink / night / rose / forest）
- 换版式：`assets/style.css`、`scripts/scenes.py`、`scripts/blocks.py`
- 换视频节奏：`scripts/video/record.py` 的 `--motion smooth|static` / `--glide` / `--hold-scale` / `--crf`，或页面 `hold`

## 授权与售后（交付前请按实际销售条款补充）

- 授权范围：待填写（个人 / 团队 / 商用 / 再分发）
- 价格与付款方式：待填写
- 售后与更新：待填写
- 联系方式：待填写
