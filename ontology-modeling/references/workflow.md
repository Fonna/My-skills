# 工作流

## 0. 进入前判断

先判断用户要的是哪一种动作：

| 用户表达 | 模式 | 默认是否落盘 |
|---|---|---|
| “这个要不要建类”“这两个类是否该合并”“检查这个方案” | 评审 | 否 |
| “按这个方案改”“更新 TTL/绑定”“实施” | 实施 | 是，限已确认范围 |
| “审计当前本体/绑定/规范执行情况” | 审计 | 否，除非明确要求修复 |

用户没有明确授权落盘时，不修改 `.ttl`、绑定、文档或测试。用户确认方案后再进入实施，不重复追问已明确的信息。

## 1. 评审模式

### 1.1 输入整理

先写清：

- 业务对象或业务问题是什么。
- 候选类名、候选父类、来源数据集或表。
- 已知实例和身份标准。
- 现有 TTL、绑定和线上语义证据。
- 用户期望的输出：结论、方案对比、风险，还是直接修改。

### 1.2 证据收集

按需使用：

- `query_ontology`：查现有类、属性、关系、注释和绑定。
- `query_semantic_db`：查数据集、字段、指标、枚举、单位和详细 grain。
- `query_master_db`：仅在需要核实组织、人员、客户、港口等主数据身份时使用。
- 本地文件：`yqn_onto.ttl`、`ontology_bindings.json`、相关设计文档和测试。

证据不足时，明确写出“缺少什么证据，因此暂不能确认什么”，不要用常识补齐。

### 1.3 判定顺序

1. 身份：实例是什么，怎样判断同一。
2. 差异类型：主体、身份、生命周期、关系、角色、状态、粒度、来源、指标、报表。
3. `is-a`：是否每个 A 都是 B。
4. 刚性：这个分类会不会在生命周期中改变。
5. 粒度：是否只是行数、汇总层级或物理来源差异。
6. 跨层：是否只是加工字段与 AI 分析字段的重新解释。
7. 绑定：是否只需要新增/修改数据集、字段或 `source_record_class`。
8. 命名：类名是否表达业务身份而不是实现。

详细判定见 `decision-rules.md`。

### 1.4 评审输出

```text
结论：建类 / 建关系 / 加属性 / 加注解 / 只改绑定 / 不建 / 暂缓
理由：
身份判断：
is-a 判断：
粒度/来源判断：
影响范围：
证据缺口：
建议方案：
备选方案与风险：
下一步：
```

结论必须区分“已确认”“结构已核实”“待业务确认”“仅建议”。不能把建议写成已批准。

## 2. 实施模式

### 2.1 实施前置

- 用户已确认方案，或明确授权按当前建议实施。
- 已列出受影响的类、属性、关系、绑定、文档和测试。
- 已确认没有未解决的身份、粒度、跨层或业务口径冲突。
- 已确定版本变更类型：patch、minor 或 major。

### 2.2 TTL 修改

1. 创建不可覆盖备份：`yqn_onto.ttl.backup-YYYYMMDDHHmmss`，时间用 Asia/Shanghai。
2. 确认备份文件存在且大小正确。
3. 使用 `apply_patch` 或等价的结构化编辑方式修改 TTL。
4. 同步更新 `owl:versionInfo`、`owl:versionIRI` 和版本说明。
5. 不删除旧 IRI；需要废弃时用 `owl:deprecated true` 并写明替代。

### 2.3 绑定修改

- 更新 `ontology_bindings.json` 中受影响的数据集或 record mapping。
- 检查 `fact_class`、`record_class`、`source_record_class` 是否都在 TTL 中存在。
- 检查 `record_grain_type`、`record_grain_authority`、`record_grain_verified_at`。
- 未核实项保留在 `deferred_items` 或 `unavailable_fields`。
- 数据集编码与物理表名不一致时必须披露。

### 2.4 文档修改

- 更新相关设计说明、冲突核对、映射刷新或变更记录。
- 如果规范本身变化，更新 `ontology-modeling-standard.md` 的版本、日期和变更记录。
- 更新本 skill 的 `references/standard-snapshot.md` 时，先确认用户是否要求同步；未要求时在报告中提示快照可能落后。

### 2.5 验证

至少运行：

```powershell
python scripts/check_ontology_artifacts.py
python -m pytest work/ontology-mvp/test_conflict_cleanup_20261216.py work/ontology-mvp/test_mapping_refresh.py work/ontology-mvp/test_binding_refresh_20261214.py work/ontology-mvp/test_customer_analysis_record.py -q
```

需要时追加：

```powershell
python -m pytest work/ontology-mvp/test_ontology_reasoner.py -q
python -m pytest work/ontology-mvp/test_business_mapping_review.py work/ontology-mvp/test_mapping_refresh_20261127.py -q
```

如果某个测试因环境缺依赖失败，明确写出依赖和影响，不把它算作模型通过。

### 2.6 实施输出

```text
变更清单：
备份路径：
TTL 版本：
绑定变更：
文档变更：
验证命令与结果：
未完成项：
风险：
回滚方式：
```

## 3. 审计模式

### 3.1 审计范围

先确认审计对象：

- 全部 TTL。
- 某类及其子类。
- 某数据集/绑定。
- 某个跨层映射。
- 某个建模方案或变更提案。

没有要求全量审计时，只查指定对象及其必要关联。

### 3.2 审计检查

- 是否存在按表、数据集、指标、报表、算法建类。
- 是否存在按粒度、来源、状态、角色、版本建永久子类。
- 是否有类缺少 label/comment、身份说明或边界说明。
- 是否有绑定引用不存在的类、属性或字段。
- 是否有 `record_grain_type` 缺失、非法或与线上语义冲突。
- 是否有 `grainAuthority` 未指向线上语义。
- 是否有未核实的 `owl:sameAs`、函数属性或基数断言。
- 是否有跨层字段被当成别名或可互相替代。
- 是否有废弃类仍被绑定引用。

### 3.3 问题分级

| 级别 | 含义 | 处理 |
|---|---|---|
| P0 | 身份错误、跨层语义混淆、绑定指向不存在对象 | 立即停止发布，先修复 |
| P1 | 粒度/基数错误、未核实冒充已确认、类层级误导 | 高优先级修复 |
| P2 | 注释、命名、文档、绑定元数据不完整 | 排期修复 |
| P3 | 可读性、重复说明、非阻塞建议 | 记录即可 |

### 3.4 语义冲突核验模式

需要核对“本体、绑定、线上语义、物理库”之间的冲突时，按以下步骤执行：

1. 用 `query_semantic_db` 实时读取相关数据集、L4 字段、L3 指标定义与映射、维度、枚举和术语，保存为 UTF-8 JSON 快照。
2. 如需要核对物理库，取得只读物理列快照 CSV，字段至少包含 `table_name`、`column_name`、`column_type` 或 `data_type`。
3. 运行：

```powershell
python scripts/check_semantic_conflicts.py --semantic <semantic-snapshot.json> --physical-columns <columns.csv> --output <report.md>
```

4. 检查 P0/P1 冲突；P2 作为覆盖或类型提示。
5. 对物理快照早于绑定核对日期的缺失字段，按 `PHYSICAL_SNAPSHOT_STALE` 处理，刷新快照后复核。
6. 报告对外共享时加 `--redact-db`，脱敏物理表名、字段名、连接串和凭证。

该模式不直接连接数据库。线上语义和物理元数据由受控 MCP 或只读快照提供。

## 4. 停止条件

出现以下情况时停止实施，转为评审或待确认：

- 身份标准不清。
- 线上语义与本地 TTL 冲突且未登记。
- 绑定无法映射到现有类，或需要新建类才能解释。
- 业务口径、粒度、币种、审批状态、组织范围未确认。
- TTL 备份失败。
- 修改会影响未授权范围。
- 测试失败原因未定位。

## 5. 数据安全与脱敏

- 不输出连接串、JDBC URL、主机、端口、账号、密码、Token、AccessKey、SecretKey。
- 不粘贴原始查询结果、原始数据行、客户名称、联系人、证件号、手机号、邮箱等敏感信息。
- 报告只保留必要的 `query_id`、数据集编码、绑定对象、聚合结论和冲突证据。
- 对外共享报告时使用 `--redact-db`，把物理表名替换为 `<table>`、物理字段名替换为 `<field>`。
- 日志、测试、示例和 skill 文档中不得写入真实凭证或生产数据。
- 需要提供证据时，优先提供脱敏摘要、哈希、查询 ID 或本地证据路径，不复制敏感原值。

## 6. 交付原则

- 先结论，后证据。
- 先已确认事实，后建议和假设。
- 明确区分“已修改”“建议修改”“未修改”。
- 保留 NULL、日期、单位、来源和统计期间。
- 不隐瞒工具连带变化、异常和未完成验证。
