# 本机 Agnes 接入（2026-10-29）

本地默认路线：`agnes-image-2.5-flash` 生图 + `keypose-local` 关键姿势动画。支持任意原创角色、动物、物品或人物；不要求个人照片。不自动调用 Grok 或其他视频服务，不把整图平移冒充新动作。

## 环境

- 本机 Python：`C:/Users/YQN/.codex/runtime-envs/motion-sticker-pack/Scripts/python.exe`。其他机器安装 requirements.txt 后使用自己的 Python。
- 生图调用：`scripts/agnes_image_bridge.py`，复用同级 `../agnes-image/scripts/generate_image.py`。
- 凭据兼容 `AGNES_API_KEY` 和用户已有的 `agne_api_key`；Windows 优先读取用户持久环境变量中的最新值，避免桌面进程保留轮换前的旧 Key；没有持久值时再读当前进程。各来源内标准名称优先。只检查存在性，禁止打印值或写入 JSON。
- 无需视频 Key 或 Node AI SDK。未来用户明确指定图生视频服务时再配置对应服务。
- 本地选路使用 `assets/video-providers.agnes.json`（没有外部视频提供商，仅启用 keypose-local）。不使用上游 Grok 示例作为本机默认配置。
- 保留 Agnes Python 脚本的价格自检；exit 2 时停下告知用户，不自动放行收费或更换平台。

## 静态表情

使用上游流程创建角色工作目录、复制生产设置、编译 static-prompt.json。Agnes 的真实 Alpha 能力未验证，编译时显式加 `--background opaque`，生成纯绿幕并本地抠像；绿色角色若与绿幕冲突，应检查并停下调整，不能强行交付。

准备请求（这里的字段是桥接层字段，最终 API 转换仍由 agnes-image 脚本处理）：

```powershell
& $py scripts/prepare_image_gen_call.py --static-prompt "$work/static-prompt.json" --supported-argument prompt --supported-argument referenced_image_paths --output "$work/static-generation.json"
& $py scripts/agnes_image_bridge.py --request "$work/static-generation.json" --output "$work/static-sheet-source.png" --dry-run
```

实际生成前仍需按主 Skill 使用 static_generation_guard.py claim/invoked；去掉 --dry-run 才发出一次生图请求。成功后 accept，接着 normalize_static_sheet.py、inspect_sticker_sheet.py、manage_job_state.py create。桥接器不会接管 attempt ledger 或替用户批准静图。已有输出不覆盖；重新生成必须使用新的尝试路径并保留记录。上游 fallback 仍受原尝试记录及 QC 拒绝约束。

展示静图后等待用户确认，再记录 approve。新角色每次直接生成完整静态表情板，不额外插入单角色定妆审批。

## 关键姿势动画

按 references/keypose-workflow.md 执行。先使用 split_approved_static.py 分割已批准静图，得到 cells/static-cells.json；compile_keypose_plan.py 除 image/layout/state/manifest/workspace 外，务必传 `--source-report "$work/cells/static-cells.json"`。逐张检查生成的动作建议。

本地关键姿势路线不调用 `prepare_workflow.py` 或 `execute_video_route.py`（它们准备和执行外部视频任务）。将本地 provider 配置复制到角色工作目录，runtime-tools.json 记录 `agnes-image-bridge` 可用且能力为 `image-generation`，运行 probe_video_capabilities.py 获取真实本地能力。用 `provider: auto`、`allow_fallback: true`、`required_capabilities: ["image-to-video"]` 的任务通过 route_video_provider.py 记录 keypose-local 选路；必须确认 selected.id 为 keypose-local 后再执行关键姿势流程。上游 sticker-production.default.json 的 generation.provider 是外部视频模板值，不代表本机启用了 Grok；本地沿用其中的输出规格。

每张表情调用一次 Agnes 生成 2×2 关键姿势；以该张已确认静态 cell 为参考，不只重复文字描述：

```powershell
& $py scripts/agnes_image_bridge.py --prompt-file "$work/keypose-plan/prompts/01.txt" --reference "$work/cells/01.png" --output "$work/keypose-sheets/01.png"
```

随后运行 prepare_keyposes.py（包含 `--plan`、image/layout/state、manifest/workspace）、render_keypose_pack.py（传完整计划及 preparation-report）、assemble_delivery.py。保留主流程中的 tile-plan、prompts、route、manifest 和来源记录；route 明确标为 keypose-local。先做一张动态验收，通过后再完成剩余表情。

默认成品为 240×240、8 fps、约 3 秒循环的独立 PNG/GIF/WebP 和 ZIP。以生产设置及实际 QC 报告为准；关键姿势补间效果不同于图生视频，不保证复杂动作自然流畅。

## 用户用法

下一轮可说：

> 使用 $motion-sticker-pack，用 Agnes 生成一套原创橘猫的 3×3 动态表情包。毛绒 3D 风，表情是开心、收到、无语、委屈、谢谢、加油、困困、点赞、下班。不配文字。先让我确认静图，确认后用关键姿势路线做动态，并交付独立 GIF、WebP、PNG 和 ZIP。

已有角色时附上角色图，把“原创橘猫”改为“附件角色，保持外形和配色”。输出位于实际调用的 Skill 目录下 works/<角色名>/delivered/。
