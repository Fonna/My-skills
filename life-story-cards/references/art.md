# AI 插画生成（本地直连 API）

`scripts/generate_art.py` 直接调用 Agnes 文生图 API（`POST {base_url}/images/generations`），不内置任何服务器转发。只需要配置好 API Key 与可访问的网络。

## 环境变量

| 变量 | 必填 | 说明 |
|---|---|---|
| `AGNES_API_KEY` | 是 | API Key（也可用 `AI_IMAGE_API_KEY`）。脚本不打印、不写进仓库 |
| `AGNES_BASE_URL` | 否 | 默认 `https://apihub.agnes-ai.com/v1`（也可用 `AI_IMAGE_BASE_URL`） |
| `AGNES_MODEL` | 否 | 默认 `agnes-image-2.5-flash`（也可用 `AI_IMAGE_MODEL`） |
| `HTTPS_PROXY` / `HTTP_PROXY` | 否 | 本机需要代理才能访问 Agnes 时设置，例如 `http://127.0.0.1:7897`；urllib 自动使用 |

配置示例（PowerShell，只影响当前窗口）：

```powershell
$env:AGNES_API_KEY = "<你的 Key，别贴进对话>"
# 本机网络直连不通时，启动本机 Clash Verge 后设置：
$env:HTTPS_PROXY = "http://127.0.0.1:7897"
```

> 2026-12-22 实测：本机直连所有 `agnes-ai.com` 域名 TCP 超时，属于网络可达性问题，不是脚本或 Key 问题；走本地/境外代理即可访问。先运行 `--dry-run` 和下面的连通性检查：
>
> ```powershell
> curl.exe -sS -m 10 -o NUL -w "%{http_code}`n" "$env:AGNES_BASE_URL/models"
> ```
>
> 返回 401 说明网络可达（只是没带 Key）；超时说明本机到该域名不通，需要设置 `HTTPS_PROXY` 或换网络。

## 提示词 JSON

放在 `examples/yuan-longping/prompts/` 这类目录，一个场景一个 JSON：

```json
{
  "prompt": "Editorial screen-print illustration, wide panoramic composition: ...",
  "size": "2K",
  "ratio": "21:9",
  "out": "cover-rice-field.jpg",
  "out_dir": "examples/yuan-longping/assets"
}
```

| 字段 | 说明 |
|---|---|
| `prompt` | 必填，英文提示词更稳定；不要要求画面里写字，中文都交给 HTML 排版 |
| `out` | 输出文件名，建议 `.jpg`（脚本会缩放到 `width` 并压缩，默认 1800px / quality 90） |
| `out_dir` | 输出目录（相对当前工作目录） |
| `size` / `ratio` | 默认 `2K` / `21:9`（卡片的 936×420 横幅插画用 21:9 最合适） |
| `width` / `jpg_quality` | 可选，默认 `1800` / `90` |
| `model` | 可选，覆盖 `AGNES_MODEL` |
| `image` | 可选，参考图 URL / data URI 数组（图生图、多图合成） |

## 用法

```bash
# 只看会请求什么（不需要 Key、不发请求）
python scripts/generate_art.py examples/yuan-longping/prompts --dry-run

# 生成全部提示词（转 JPEG 需要 Pillow）
uv run --with pillow python scripts/generate_art.py examples/yuan-longping/prompts

# 只生成一张，覆盖输出目录
uv run --with pillow python scripts/generate_art.py examples/yuan-longping/prompts/cover.json --out-dir examples/yuan-longping/assets

# 已存在则跳过
python scripts/generate_art.py examples/yuan-longping/prompts --skip-existing
```

脚本会打印 `SAVED=<绝对路径>`；把图片放进 spec 的 `cover.image` 或 `image` 块，并写 `"ai_generated": true`。

## 提示词要点

- 说明「Editorial screen-print illustration / gouache / woodcut」等风格词，统一色板（例如 ink green + harvest gold + terracotta + ivory paper）
- 画面要契合卡片主题和年代；不要出现文字、水印、logo
- 不生成可辨认的真人肖像：用背影、远景、戴斗笠的剪影代替
- 一次只画一个场景；横构图写清前景/中景/远景
- 生成后先看图，再决定是否接入；不合适的图宁可重抽，不要硬用

## 失败排查

| 现象 | 处理 |
|---|---|
| 连接超时 | 本机到 API 域名不通；启动本机代理并设置 `HTTPS_PROXY`，或配置 `AGNES_BASE_URL` 指向可访问的兼容网关 |
| HTTP 401 | Key 无效或未设置 `AGNES_API_KEY` |
| HTTP 402/欠费 | 转告用户，不要自动重试或换账号 |
| HTTP 429 | 限频，稍后再试（脚本不会自动重试） |
| 转 JPEG 报缺 Pillow | 用 `uv run --with pillow python ...`，或把 `out` 改成 `.png` |
