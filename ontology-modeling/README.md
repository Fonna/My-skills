# 本体建模助手 skill

版本：1.1  
日期：2026-12-16

## 用途

按 YQN 订单本体建模规范，评审、设计、实施和校验本体建模变更。它不自动生成业务定义，也不直接修改线上语义库。

## 安装位置

本机安装：

```text
C:\Users\YQN\.agents\skills\ontology-modeling
```

仓库镜像：

```text
D:\Github\My-skills\ontology-modeling
```

## 文件结构

```text
ontology-modeling/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── workflow.md
│   ├── decision-rules.md
│   ├── company-decisions.md
│   ├── artifacts.md
│   ├── tooling.md
│   └── standard-snapshot.md
└── scripts/
    ├── check_ontology_artifacts.py
    ├── check_semantic_conflicts.py
    ├── test_check_ontology_artifacts.py
    └── test_check_semantic_conflicts.py
```

## 规则来源

优先读取项目规范：

```text
D:\AI数据中台架构\docs\data-foundation\ontology-modeling-standard.md
```

项目路径不可用时，读取 `references/standard-snapshot.md`。快照是同步副本，可能落后于项目规范；使用快照时必须在报告中说明。

## 三种模式

- 评审：判断建类、建关系、加属性、加注解、只改绑定，或拒绝。
- 实施：备份 TTL，修改本体、绑定、文档和测试。
- 审计：检查现有模型是否符合规范。

详细步骤见 `references/workflow.md`。

## 验证

```powershell
python scripts\check_ontology_artifacts.py
python scripts\check_semantic_conflicts.py --semantic <semantic-snapshot.json> --physical-columns <columns.csv> --output <report.md>
python -m pytest scripts\test_check_ontology_artifacts.py scripts\test_check_semantic_conflicts.py -q
```

项目回归：

```powershell
python -m pytest work/ontology-mvp/test_conflict_cleanup_20261216.py work/ontology-mvp/test_mapping_refresh.py work/ontology-mvp/test_binding_refresh_20261214.py work/ontology-mvp/test_customer_analysis_record.py -q
```

## 同步到 My-skills

修改本机 skill 后，将整个目录复制到仓库：

```powershell
$src = 'C:\Users\YQN\.agents\skills\ontology-modeling'
$dst = 'D:\Github\My-skills\ontology-modeling'
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Copy-Item -Path (Join-Path $src '*') -Destination $dst -Recurse -Force
```

复制后检查 `README.md`、`SKILL.md` 和 `references/standard-snapshot.md` 是否同步。

## 更新规范快照

项目规范更新后：

```powershell
Copy-Item -LiteralPath 'D:\AI数据中台架构\docs\data-foundation\ontology-modeling-standard.md' -Destination 'C:\Users\YQN\.agents\skills\ontology-modeling\references\standard-snapshot.md' -Force
```

然后同步到 `My-skills`，并在更新记录中写明规范版本。

## 依赖

- Python 3.12+
- `rdflib`
- 项目回归测试所需依赖

如果本机缺 `mcp` 包，`test_ontology_reasoner.py` 的协议用例会失败；这与本体模型失败不同。

## 边界

- 不替代业务负责人确认业务含义。
- 不直接修改线上语义层或生产规则。
- 不按表名、字段名或数据集名自动建类。
- 不猜测身份、粒度、币种、组织、审批状态和关联基数。
- 不在未备份 TTL 时修改 TTL。
- 不在报告、日志、测试或示例中写入连接串、账号、密码、Token 或原始数据行。

## 更新记录

| 版本 | 说明 |
|---|---|
| 1.1 | 增加语义冲突核验脚本、物理快照比对、P0/P1/P2 报告和 `--redact-db` 脱敏 |
| 1.0 | 初始版本：建模规范、审计流程、本地 TTL/绑定检查 |
