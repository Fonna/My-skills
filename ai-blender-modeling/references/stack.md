# 工具与服务选型（2026-12-18 实测）

数据口径：Star/Fork/更新时间取自 GitHub API；功能判断基于公开 README / SKILL.md / agent-contract.md，**非本地实测**。二手站点数据互相矛盾，一律不采信。项目会变化，接入前重新核对仓库状态与许可。

## 分层组合（不要找「全能 skill」）

| 层 | 首选 | 用途 | 边界 |
|---|---|---|---|
| 通道 | `ahujasid/mcp-for-blender`（39,776★ / GPL-3.0） | 执行 bpy、多角度视口/渲染回看、素材导入 | 只是操作通道，不管性能和流程 |
| 通道（事务） | `EL4CTEO/rust-blender-mcp`（~1.5k★ / Apache-2.0） | 21 个类型化工具、batch 200 步全有全无、事务回滚、scene diff | 需要可回滚批量操作时再上 |
| 主干技能 | `EL4CTEO/blender-skills`（6,660★ / MIT，28 skills + 45 headless tools） | 标准化工作流、资产 QA、无头 runner、AGENTS.md 执行契约 | 不查跨镜头冗余，不做多 Agent 审查 |
| 质检参考 | `Jowitt13/blender-programmatic-studio`（1★ / MIT） | `scene_auditor.py`、4 视图黏土 QC、1:1 局部裁切、可续渲、交付审计、AGENTS.md | 仅 1 star，作参考实现，不作生产依赖 |
| 多 Agent | `remi-kailli/blender-procedural-animation-skill`（176★） | pilot/lookdev/physics/directing/titles/hands/quality-review，独立只读 critic，PASS/REVISE/BLOCKED/NOT_OBSERVED，共享 GPU 时错开长渲染 | 通用短片分工，无史料考据角色 |
| 设置自检 | `ifBars/blender-agent-studio`（152★ / MIT） | `blender_check_setup`：找 Blender、存盘重开、128px Cycles CPU + 64px EEVEE 试渲 | 无自动预算推导 |
| 云渲染 | JANCTION Render（MIT）、瑞云 Renderbus CLI、RenderStreet API | MCP/HTTP API/CLI、预览诊断与修复代码、`render_estimate` 先报费用、幂等键防重复付费、失败帧诊断重提 | 付费服务，必须走费用硬闸门 |

## 文章领先于开源的四处空白（本技能自己补）

1. **多 Agent 并发资源调度**：文章 14 进程 / 52GB swap / 33GB→2GB；现有项目只有一句人工约定。本技能用 `probe_env.py` 预算 + `render_queue.py` 排队补上。
2. **跨镜头资产去重与体积趋势**：文章 35% 重复数据；现有 QA 只查 z-fighting、法线、UV、权重、面数。本技能用 `blender_audit.py --mode assets` + `asset_report.py` 补上。
3. **史料考据子 Agent**：本技能在 `prompts.md` 提供证据链模板与 NOT_OBSERVED 机制。
4. **并行渲染一致性**：manifest 统一 Blender 版本/渲染设置/色彩管理/随机种子，依赖打包、物理烘焙、逐帧独立；本技能用 manifest + `frame_audit.py` 补上。

## 选择决策

- 只是要一个能说话就动的 Blender 入口 → mcp-for-blender。
- 批量操作怕中途失败要回滚 → rust-blender-mcp。
- 要完整工作流与资产 QA → blender-skills 作主干。
- 要严格审稿状态机 → 借 remi-kailli 的独立 critic 与角色分工。
- 本机跑不动、需要几十到几百帧 → 先本地试片，再走 JANCTION / Renderbus，费用确认做成硬闸门。
- 所有外部项目都当作「可借用的模式」，不要把未验证的第三方脚本直接当生产依赖。

## 客户端能力，不在技能层

文章里的「持续模式」与「侧栏对话不打断主线程」依赖模型/客户端能力。本技能的降级方案：一次授权后连续推进，把反馈写入 `logs/feedback.md`，主循环每批结束读取；提醒用户这类长任务消耗 token 很快。
