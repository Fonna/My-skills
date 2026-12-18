# {{PROJECT_NAME}} — 建模方案

> 依据 `project_brief.md` 生成。此文件经用户明确 GO 后生效；改动需重新确认。

## 目标与成功标准

- 成品形态：{{DELIVERABLE_FORM}}
- 主题与参考：{{SUBJECT_AND_REFERENCES}}
- 尺度口径：{{SCALE_BASIS}}
- 风格：{{STYLE}}
- 交付规格：{{RESOLUTION_AND_FRAMES}}
- 用户原话的成功标准：{{SUCCESS_CRITERIA}}

## 环境与预算摘要

- Blender：{{BLENDER_VERSION}}；内存 {{RAM_TOTAL_GB}}GB；4K：{{ALLOW_4K}}
- 并发上限：轻 {{LIGHT_CONCURRENCY}} / 重 {{HEAVY_CONCURRENCY}}
- 云渲染授权：{{CLOUD_RENDER_AUTH}}

## 里程碑

| 阶段 | 动作 | 检查命令 / 证据 | 闸门 | 状态 |
|---|---|---|---|---|
| 0 需求澄清 | 问全字段、写简报 | `project_brief.md` | 用户确认 | 待办 |
| 1 环境与方案 | 探测、冒烟试渲、AGENTS.md | `probe_env.py`、`smoke.json` | 用户 GO | 待办 |
| 2 资料与资产 | 考据证据链、共享资产库 | `research/sources.md`、资产指纹 | 缺口标 NOT_OBSERVED | 待办 |
| 3 分批建模 | 建模→审计→四视图→审稿→修复 | `blender_audit.py`、`qc-rubric.md` | G3/G4 通过 | 待办 |
| 4 渐进渲染 | 三级试渲、1080P 试片、4K | 试片、`render_manifest.json` | 付费前确认 | 待办 |
| 5 检查交付 | 缺帧、去重、一致性、报告 | `frame_audit.py`、`asset_report.py` | 用户主观反馈 | 待办 |

## 自主推进约定

- 用户无需学习 Blender；只看预览图给感受式反馈。
- Agent 每完成一个批次写一条 `logs/build.log`，不逐项等待确认。
- 只在四个硬闸门停下：信息缺失、付费、删改用户文件、三轮修订仍不过。
- 感受式反馈按 `interview.md` 转译并复述确认。

## 授权默认项

{{AUTHORIZED_DEFAULTS}}

## 资料缺口

{{NOT_OBSERVED_ITEMS}}
