# 袁隆平 · 人物一生 · 最终混合版（图片版定稿）

- 定稿日期：2026-12-22
- 规格文件：[../spec.json](../spec.json)
- 画布：1080×1440（3:4），共 15 页
- 插画方案：混合方案（4 张 AI 插画 + 原创 HTML/CSS/SVG 矢量组件）
- 检查结果：`check.py --strict` 15 页 0 错误 0 提醒；42 项测试通过

## 文件

| 文件 | 内容 |
|---|---|
| `01.png` … `15.png` | 逐页成图（1080×1440） |
| `sheet.jpg` | 15 页总览图 |
| `cards.html` | 全部页面（浏览器可直接打开） |
| `publish.md` | 小红书标题 / 正文 / 话题（末尾自动附插画说明） |
| `manifest.md` | 逐页列出 AI 生成资产与非 AI 元素 |
| `video/` | 竖版视频产物（封面/卡点表/README；mp4 本地生成，不入 Git，见 `video/README.md`） |

## AI 生成内容（4 页，卡片内均有「AI 生成」角标）

| 页 | 标题 | AI 资产 | 画面 |
|---|---|---|---|
| 01 | 封面 · 袁隆平 | `../assets/cover-rice-field.jpg` | 晨光金色稻田 + 远处戴斗笠的背影 |
| 04 | 去安江当老师 | `../assets/school-hunan.jpg` | 山脚农校校舍和试验田 + 远处背影 |
| 06 | 饥荒里的一株稻 | `../assets/single-rice-plant.jpg` | 一株稻穗立在稻田里 |
| 08 | 海南找到“野败” | `../assets/wild-rice-hainan.jpg` | 热带山谷溪流边的野生稻 + 两个背影 |

生成模型：`agnes-image-2.5-flash`（2K，21:9，2026-12-22）；提示词见 [../prompts/](../prompts/)。
第 04、06、08 页图下另标注「场景示意」。

**其余 11 页**（4 个章节页、事件页时间线、大数字、柱状图、图标排、整页引语、结尾页等）的图形、图标、图表、人生格子、色带与所有文字排版均为原创 HTML/CSS/SVG 矢量组件，**非 AI 生成**。

## 重新生成

```bash
# 在 skill 根目录运行（不需要联网，使用已落盘的插画资产）
uv run --with playwright python scripts/render.py examples/yuan-longping/spec.json -o examples/yuan-longping/output

# 需要重新生成 AI 插画时（本地直连 API，环境变量配置）
$env:AGNES_API_KEY = "<key>"
uv run --with pillow python scripts/generate_art.py examples/yuan-longping/prompts
```
