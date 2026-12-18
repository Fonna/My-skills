---
name: ai-blender-modeling
description: 面向零基础用户的 AI 辅助 Blender 建模全流程技能。覆盖需求澄清、设备探测与性能预算、方案与 AGENTS.md 基建、资料考据与资产库、自主建模迭代、多轮视觉/结构自审、渐进渲染、并行一致性与缺帧检查、费用闸门和交付。当用户说“用 AI 做 Blender 建模”“我要做 3D 场景/建筑复原但不会 Blender”“帮我建一个模型并渲染”“检查 .blend 性能/资产重复/渲染序列”时使用；触发词：AI 建模、Blender 新手、AI Blender、3D 场景复原、blender skill、渲染检查、缺帧检查。
---

# AI 辅助 Blender 建模（新手全流程）

## 定位与边界

把「完全不会 Blender 的用户」从一句话需求带到交付物：你负责提问、定方案、搭基建、自主建模与检查，用户只在少数硬闸门参与。核心不是替用户写 bpy 代码，而是**把文章总结的工程纪律变成可执行的检查与闸门**，防止 AI 在大场景里放大低级错误。

## 五条硬红线（不可绕过）

1. **关键字段不猜**：用途、交付物、尺度、资料来源、设备与付费上限缺失时，按 `references/interview.md` 一次性问全；用户明确说"你定"才可按简报记录的默认值执行。
2. **先测后建**：未通过环境探测 + 存盘重开 + 小图试渲，不进入建模。探测脚本跑不通就报具体错误并停下，不静默降级。
3. **预算与规则落文件**：探测结果写进项目 `AGENTS.md`；禁止盲目降画质或删资产，潜在问题必须先做「优化前/后」对比再决定。
4. **共享数据强制**：重复对象一律用实例 / 共享网格 / 共享材质；每批资产做完跑一次审计，发现重复先修再继续。
5. **只在硬闸门停下**：① 关键信息缺失 ② 付费渲染提交前 ③ 删除/覆盖用户文件前 ④ 质量连续 3 轮 REVISE 仍不过。其余阶段自主推进，不要逐步征求确认。
6. **付费渲染硬闸门**：必须先给出帧数、预估时长与费用，得到用户明确「同意」才提交；用幂等键防重复扣费。
7. **渲染先糙后精**：Workbench → EEVEE → 低采样 Cycles → 1080P 试片 → 4K；所有镜头 BUG 在试片阶段修完。
8. **事实留文件**：简报 / 方案 / AGENTS.md / 审计 JSON / 渲染 manifest / 日志全部写入用户项目目录；对话里只给摘要。
9. Python 用 `uv` 管环境；Blender 内脚本用 Blender 自带 Python，不额外装包。

## 全流程一览

| 阶段 | 你要做 | 产出 | 闸门 |
|---|---|---|---|
| 0 需求澄清 | 按 `interview.md` 一次性问全缺项，翻译成技术参数 | `project_brief.md` | 用户确认简报 |
| 1 环境与方案 | 跑 `probe_env.py`、小图试渲、写 AGENTS.md 与计划 | `reports/env.json`、`reports/smoke.json`、`AGENTS.md`、`project_plan.md` | 用户 GO |
| 2 资料与资产 | 考据证据链、建模块化工程与共享资产库 | `research/sources.md`、`assets/`、`scenes/` | 资料缺口标 NOT_OBSERVED |
| 3 自主建模 | 分批建模 → 审计 → 四视图黏土 QC → 独立审稿 → 修复 | `scenes/*.blend`、`reports/audit_*.json` | 结构/质感/考据通过 |
| 4 渐进渲染 | 分级试渲、局部裁切、1080P 试片、4K、云渲染 | `renders/`、`render_manifest.json` | 付费确认 |
| 5 检查交付 | 帧序列、资产去重、一致性、清理策略、最终报告 | `reports/final.md`、交付清单 | 用户主观反馈 |

## 阶段 0：需求澄清（引导新手）

读 `references/interview.md`。用新手听得懂的话问，一次问完，不挤牙膏。关键字段缺失就不猜；用户明确说「你定」才按推荐值执行，并在简报里写明这是授权默认。

简报至少写清：成品形态、主题与参考资料、尺度/比例、风格、交付分辨率与帧数、设备与渲染方式、素材路径、时间/预算上限、哪些字段是授权默认。把简报念给用户确认后再进阶段 1。

## 阶段 1：环境与方案

1. 探测：`uv run python <skill>/scripts/probe_env.py --project <项目目录> --out <项目目录>/reports/env.json`。读输出里的 Blender 版本、内存/显存/硬盘与推荐并发；缺 Blender 就给安装指引并停下。
2. 冒烟测试：建一个含 1 个立方体 + 1 个光源的小场景，存盘 → 关闭 → 重开 → 分别用 Workbench 128px、EEVEE 64px、Cycles 64px 各渲一张，确认文件非空且非纯黑。结果写 `reports/smoke.json`。
3. 用 `assets/AGENTS.md.template` 生成项目 `AGENTS.md`，把预算、命名规范、禁用操作、审计命令写进去（这是文章里「规则长期生效」的落地方式）。
4. 用 `assets/project_plan.template.md` 生成计划，列里程碑、每步的检查命令与闸门。
5. 用大白话把方案讲给用户：会做出什么、分几步、什么时候会再找他、哪些情况会花钱。得到明确 GO 才进入自主建模。

## 阶段 2：资料与资产

- 涉及真实历史/建筑/产品复原时，派独立考据角色按 `references/prompts.md` 出 `research/sources.md`，每条结论带来源 URL / 引文 / 置信度。无来源的写法一律标 `NOT_OBSERVED`，禁止把「看起来像」当事实。
- 建目录：`assets/`、`scenes/`、`renders/`、`reports/`、`logs/`；镜头各自独立 `.blend`，共享网格/材质/贴图走 `assets/library.blend` 或链接库，禁止把同一资产复制进每个镜头。
- 资产落成后跑 `blender_audit.py --mode assets` 记录指纹，供阶段 5 跨镜头去重。

## 阶段 3：自主建模循环

每批对象执行同一个闭环，不跳步：

1. 建模：有 Blender MCP 就走 MCP 通道，否则用 `blender -b -P` 执行 bpy 脚本；选型见 `references/stack.md`。
2. 审计：`blender -b <scene.blend> -P <skill>/scripts/blender_audit.py -- --mode scene --out reports/audit_<批次>.json`。发现重复网格、缺失贴图、未烘焙缓存、重修改器先修。
3. 视觉 QC：出四视图 Workbench 黏土图 + 关键部位 1:1 裁切图；把图给独立审稿角色看，按 `references/qc-rubric.md` 出 PASS / REVISE / BLOCKED / NOT_OBSERVED。
4. 修复与复验：按问题改，重跑审计与 QC；同一问题连续 3 轮 REVISE 就带证据找用户，不擅自「差不多就行」。
5. 记录：每批改动、审计结论、审稿结论追加到 `logs/build.log`。

用户的「太像游戏了 / 不够宏大 / 这个画面不美」这类感受式反馈，按 `interview.md` 的转译表变成具体技术动作，并向用户复述一句确认理解。

## 阶段 4：渐进渲染

按 `references/playbook.md` 的参数基线逐级推进，每级通过才升级：Workbench 960×540 只判运镜构图 → EEVEE → 低采样 Cycles → 1080P 全片试看 → 4K 正式输出。细节只看局部裁切图，避免为改一张脸重渲整幅。

动画/多镜头：先填 `assets/render_manifest.template.json`，统一 Blender 版本、引擎、采样、色彩管理、随机种子、帧范围；物理模拟提前烘焙，依赖打包，逐帧独立输出，支持断点续渲。用 `render_queue.py --dry-run` 看排程，再按预算并发执行；跑完用 `frame_audit.py` 查缺帧、重复帧、分辨率不一致。

云渲染：只在需要且用户授权时使用；先把 `render_estimate` 类费用结果展示给用户，明确同意后才提交，带幂等键。服务选型与限制见 `references/stack.md`。

## 阶段 5：检查交付

1. `frame_audit.py` 检查帧序列；`asset_report.py` 合并各镜头资产指纹，报告跨镜头重复与工程体积趋势。
2. 按 `references/qc-rubric.md` 汇总所有闸门到 `reports/final.md`：每项写 PASS / REVISE / BLOCKED / NOT_OBSERVED，BLOCKED 与 NOT_OBSERVED 必须说明原因，不许含糊带过。
3. 清理中间产物按 `playbook.md` 的保留策略执行；删任何用户已有文件前先确认并备份。
4. 交付清单：`.blend` 源工程、`render_manifest.json`、最终图/序列、`reports/final.md`、审计与日志、可复用资产库。最后问 2–3 个感受式问题，用户满意即结束；不满意则回到阶段 3 迭代。

## 脚本速查

`<skill>` 指本技能目录（仓库版 `My-skills/ai-blender-modeling`，安装版 `~/.workbuddy/skills/ai-blender-modeling`）。

```bash
uv run python <skill>/scripts/probe_env.py --project <项目目录> --out <项目目录>/reports/env.json
blender -b <scene.blend> -P <skill>/scripts/blender_audit.py -- --mode scene --out <项目目录>/reports/audit_scene.json
blender -b <scene.blend> -P <skill>/scripts/blender_audit.py -- --mode assets --out <项目目录>/reports/assets_shot01.json
uv run python <skill>/scripts/asset_report.py --inputs <项目目录>/reports/assets_*.json --out <项目目录>/reports/assets_report.json
uv run python <skill>/scripts/frame_audit.py --dir <项目目录>/renders --start 1 --end 240 --manifest <项目目录>/render_manifest.json --out <项目目录>/reports/frames.json
uv run python <skill>/scripts/render_queue.py --jobs <项目目录>/jobs.json --budget <项目目录>/reports/env.json --dry-run
```

## 参考文件（按需读，不要一次全读）

- `references/interview.md`：新手提问清单、授权默认、感受式反馈转译表。
- `references/playbook.md`：文章 18 条要点 → 现实难点 → 可执行规则与阈值（核心知识）。
- `references/qc-rubric.md`：闸门状态机、五个独立审稿角色、修订预算。
- `references/prompts.md`：主提示词两段式、子 Agent 审稿、AGENTS.md 规则、费用确认话术。
- `references/stack.md`：开源/商业项目选型、能力边界与数据可信度（2026-12-18 实测）。
- `assets/`：AGENTS.md、项目计划、渲染 manifest 模板。
