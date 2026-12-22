# My-skills

个人技能（Skill）仓库。用于集中管理、版本化、备份自己编写或已安装后沉淀的可复用技能，方便在多台机器 / 多个会话间同步，并在 WorkBuddy 等兼容平台使用。

> 远程地址：`git@github.com:Fonna/My-skills.git`　|　默认分支：`main`

---

## 目录结构

每个技能是一个**独立文件夹**，里面至少包含一个 `SKILL.md`。遵循 [agentskills.io](https://agentskills.io) 规范。

```
My-skills/
├── README.md
├── .gitignore
├── chrome-reading-list/         # Chrome 阅读清单导出
│   ├── SKILL.md
│   ├── README.md                 # 使用说明与依赖
│   └── scripts/export_reading_list.py
├── dictation-pdf-generator/      # 一个技能 = 一个文件夹
│   └── SKILL.md                  # 技能主体（必含 frontmatter）
└── <your-skill-name>/
    ├── SKILL.md
    ├── scripts/                  # 可选：脚本
    ├── references/               # 可选：参考资料
    └── assets/                   # 可选：图片 / 模板等资源
```

- 文件夹名用小写中划线（`kebab-case`），如 `dictation-pdf-generator`。
- 技能的核心逻辑全部写在 `SKILL.md` 里，其余文件按需附属。

## SKILL.md 格式

`SKILL.md` 顶部是 YAML frontmatter，其后为正文（Markdown）：

```markdown
---
name: "技能的中文显示名"
description: "一句话说明触发场景与用途，并列出触发词。例如：当用户要求 XX 时触发。触发词：默写本、听写、dictation。"
---

# 技能标题

正文：工作流程、约束、模板、命令等……
```

- `name`：技能的展示名（中文即可）。
- `description`：越具体越好，WorkBuddy 靠它判断何时调用该技能；建议把**触发词**写进去。

## 已有技能

| 文件夹 | 名称 | 用途 |
| --- | --- | --- |
| [chrome-reading-list](chrome-reading-list/README.md) | Chrome 阅读清单导出 | 读取本机 Chrome 的 Reading List / 稍后阅读，导出 Markdown 和可选 JSON，统计已读 / 未读；支持指定 Profile 与 User Data 路径 |
| `dictation-pdf-generator` | 中译英默写本 PDF 生成 | 把单词书 / 词汇表图片转成可打印的一行两列 A4 默写本 PDF |
| `exam-paper-pdf` | 试卷整理与 PDF 制作 | 抓取公众号图片型试卷文章（mp.weixin.qq.com）或本地图片目录，下载 /0 高清原图、按需倾斜校正、区分试题/答案分别出两个 PDF（或拼单文档）；文件名优先用卷内正式名称；默认无损封装，可选 A4 打印版。已整合原 `wechat-article-pdf` 能力 |
| `gf-futures-settlement` | 广发期货结算单解析 | 解析 Outlook 广发期货每日结算邮件（GBK 附件）：实际盈亏 / 当日盯市 / 浮盈浮亏三分口径 + 权益勾稽自检，输出结构化 JSON 与累积 CSV（settlement_summary / trades）供账户趋势分析；配套 Outlook 收件箱自动归档规则 |
| `investment-review-pipeline` | 期货复盘与选品流水线 | 5 品种（FG/SA/PTA/MA/JD）信号 + 龙虎榜数据完整性检查与自动补全、全品种波动友好度排名、技术面与龙虎榜 HTML 看板；复盘前必跑 |
| [tencent-cloud-server-ops](tencent-cloud-server-ops/SKILL.md) | 腾讯云连接与运维 | 合并原两套腾讯云技能，统一 SSH 密钥登录、上传下载与 SHA256 核验，以及 GenericAgent / 飞书前端 / 定时任务 / mihomo 代理排障；OpenClaw 已下线，其资料仅用于历史分析 |
| `agnes-image` | Agnes AI 图片生成 | 通过 Agnes AI 网关（`apihub.agnes-ai.com/v1`，OpenAI 兼容）调用 `agnes-image-2.5-flash` 生图：文生图 / 图生图 / 多图合成，产物自动下载到本地；当前限免 `$0/张`。需环境变量 `AGNES_API_KEY`（勿与 `ARK_API_KEY` 混用，Key 禁止贴进对话） |
| [motion-sticker-pack](motion-sticker-pack/references/agnes-local.md) | 动态表情包制作 | 上游 kobingogo/motion-sticker-pack v0.3.1；本地接入 Agnes 生图，兼容 `agne_api_key`，默认关键姿势＋本地补间，生成独立 PNG/GIF/WebP 与 ZIP；先确认静图再制作动画 |
| `medium-fetch` | Medium 文章抓取 | 绕过 Cloudflare 抓取 Medium 系文章正文（medium.com / towardsai.net 等）：按 freedium 镜像回退链取回纯文本 / Markdown / HTML，含标题与失败原因诊断；附可选的零依赖 MCP server 变体 |
| [ima-mcp](ima-mcp/README.md) | ima 官方 MCP 接入 Codex | Windows 安装、授权、诊断与 stdio 适配；首次或续期通过 WorkBuddy 取得授权并以 DPAPI 加密缓存，日常使用可关闭 WorkBuddy；支持知识库检索、读取及按需入库 |
| [ima-duo-mcp](ima-duo-mcp/README.md) | ima-duo 的 Codex 移动扩展 | 基于 zeriehan/ima-duo 接口契约改写为独立 MCP；查库、列资料和同库移动，Windows 加密授权，无需 Obsidian 或 WorkBuddy；附来源与改动说明、[双 MCP 能力图谱](ima-duo-mcp/CAPABILITIES.md) |
| [yuanbao-search](yuanbao-search/SKILL.md) | 元宝搜索 | 腾讯云 SearchPro 通用网页检索，支持站点与时效筛选；TC3 签名、环境变量凭证、来源留存与离线测试 |
| [ontology-modeling](ontology-modeling/README.md) | 本体建模助手 | 按 YQN 订单本体建模规范评审、实施和校验类、关系、粒度、跨层语义与绑定变更；含本地检查、语义冲突核验脚本与规范快照 |
| `ai-blender-modeling` | AI 辅助 Blender 建模（新手全流程） | 面向零基础用户：需求澄清 → 设备探测与预算 → 方案 / AGENTS.md 基建 → 考据与共享资产库 → 自主建模 + 四视图/局部裁切自审 → 渐进渲染与费用闸门 → 缺帧/跨镜头去重/一致性检查与交付；含 5 个已实测脚本 |
| [life-story-cards](life-story-cards/README.md) | 人物一生 · 人生轨迹卡片 | 把一位人物的一生做成 1080×1440（3:4）小红书图文卡片：封面、章节页、事件页、整页引语、结尾页，最多 18 张，附总览图、发布文案与 AI 标识清单；支持封面插画与事件配图（`cover.image` / `image` 块，AI 图片带「AI 生成」角标）；真实浏览器压字 / 越界 / 字号 / 字数密度 / 纯文字连页检查；含丝滑动效竖版视频（连续滚动 + 页内动画，1080×1440 视频 + 封面 + 卡点表）；自包含示例在 `examples/yuan-longping/` |

> 新增技能后，请在此表格补一行。

腾讯云技能已统一更名为 `tencent-cloud-server-ops`。已安装旧版 `tencent-server-ops` 的机器，请改用新目录，并停用或移除旧入口，避免重复触发。服务器已于 2026-10-27 由用户确认不再运行 OpenClaw；该技能中的 OpenClaw 附录仅供旧日志、备份和迁移历史分析。

## 推荐资源目录

不收入库的外部好 Skill 及配套插件、工具项目（他人维护），记录在 [recommended-resources.md](recommended-resources.md)：按技能、插件、开发库等分类，包含基础介绍、地址、安装方式、适用平台等；条目注明实际类型，例如 Anime.js 为前端动画库。

网页与界面设计工具的选择见 [前端设计技能选型指南](docs/frontend-design-selection.md)：对比 image-to-code、Hallmark、Taste Skill、Impeccable、Modern Web Guidance 五个项目，包含擅长与不擅长、推荐场景、客户价值页面流程及组合使用边界；区分设计方案、视觉实现与现代 Web 技术指导。

## 新增一个技能

1. 在仓库根目录新建文件夹：`mkdir <your-skill-name>`。
2. 在其中创建 `SKILL.md`，写好 frontmatter + 正文（参考上面的格式）。
3. 需要的话补充 `scripts/`、`references/`、`assets/`。
4. 提交并推送：

   ```bash
   git add <your-skill-name>
   git commit -m "feat: 新增技能 <your-skill-name>"
   git push origin main
   ```

已有的本地技能也可将整个文件夹复制到仓库根目录，保留 `SKILL.md` 及其引用的脚本、参考资料和资源，再更新上面的技能索引。只归档可复用技能文件，个人导出结果及本地缓存不入库。

## 把技能装到 WorkBuddy 上使用

WorkBuddy 的**用户级技能**目录是：

```
# Windows
C:\Users\<你的用户名>\.workbuddy\skills\

# macOS / Linux
~/.workbuddy/skills/
```

把本仓库里对应的技能文件夹**整体复制**到该目录下即可启用（例如复制 `dictation-pdf-generator/` → `~/.workbuddy/skills/dictation-pdf-generator/`）。重启 / 新开会话后，WorkBuddy 会根据 `description` 自动在合适的场景调用它。

也可通过 WorkBuddy 的「安装技能」流程从本仓库导入。

## 版本管理约定

- 主分支 `main`，提交信息用中文说明变更，可保留 `feat:` / `fix:` / `chore:` 等前缀。
- `.gitignore` 已排除本地 `.workbuddy/`（含本机记忆，不推送到公仓）及系统垃圾文件。
- Python 缓存和 Chrome 阅读清单默认导出文件已排除；自定义导出路径建议放在仓库外。
- 技能内容改动后及时 `commit` + `push`，保持线上为最新。
