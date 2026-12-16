# 模板与报告格式

## 1. 评审结论模板

```text
结论：建类 / 建关系 / 加属性 / 加注解 / 只改绑定 / 不建 / 暂缓

理由：
- 身份：
- is-a：
- 粒度/来源：
- 跨层语义：
- 影响范围：

证据：
- 本体：
- 绑定：
- 线上语义：
- 业务规则/样本：

证据缺口：
- 

建议方案：
- 

备选方案与风险：
- 

下一步：
- 
```

## 2. 新类提案模板

```text
类名（中文）：
类名（IRI 本地名）：
候选父类：
类类别：业务对象 / 经营事实 / 关系对象 / 角色关系 / 值对象 / 参考数据 / 语义定义 / 来源记录 / 结果事实
业务定义：
实例示例：
身份标准：
不改变身份的变化：
与父类的 is-a 说明：
不表达什么：
关键属性：
关键关系：
来源数据集/表：
详细粒度权威：
未决问题：
证据路径：
```

## 3. TTL 类模板

```turtle
yqn:ExampleClass
    a owl:Class ;
    rdfs:subClassOf yqn:ParentClass ;
    rdfs:label "中文业务名称"@zh ;
    rdfs:comment "业务定义、身份标准、边界、来源和粒度限制。"@zh ;
    yqn:recordGrainType "order_detail_multirow" ;
    yqn:grainAuthority "线上语义层l4_query_dataset.grain；数据集example_dataset" .
```

不是所有类都需要粒度注解。只有来源记录类、绑定结构类或确有粗粒度治理需要的类才使用。

## 4. 绑定模板

```json
{
  "table": "physical_table_name",
  "fact_class": "ExampleFactClass",
  "record_class": "ExampleAnalysisRecord",
  "source_record_class": "ExampleAnalysisRecord",
  "record_grain_type": "order_detail_multirow",
  "record_grain_authority": "线上语义层 l4_query_dataset.grain",
  "record_grain_verified_at": "YYYY-MM-DD",
  "review_status": "structure_verified_calculation_deferred",
  "business_ready": false,
  "semantic_lookup_required": true,
  "fields": [],
  "deferred_items": []
}
```

## 5. 跨层映射模板

```turtle
yqn:ExampleField
    yqn:semanticLayer "ai_semantic" ;
    yqn:exposureStatus "exposed" ;
    yqn:semanticMappingType "reinterpreted_not_equivalent" ;
    yqn:semanticMappingTarget "physical_process_field" ;
    yqn:semanticMappingBasis "业务研判说明、来源和限制" ;
    yqn:semanticMappingVerifiedAt "YYYY-MM-DD" .
```

## 6. 变更记录模板

```text
变更编号：
日期：
提出人：
业务问题：
变更类型：新增 / 修改 / 废弃 / 退役
受影响类：
受影响属性：
受影响绑定：
受影响指标/规则：
证据来源：
未决问题：
评审结论：
备份路径：
验证命令与结果：
```

## 7. 实施交付模板

```text
变更清单：
- 

TTL：
- 版本：
- 备份路径：
- 新增/修改/废弃类：

绑定：
- 数据集：
- source_record_class：
- grain：

文档：
- 

验证：
- 命令：
- 结果：

未完成项：
- 

风险：
- 

脱敏说明：
- 物理表名/字段名是否已使用 --redact-db：
- 是否包含连接串、账号、密码、Token 或原始数据行：

回滚方式：
- 
```

## 8. 审计报告模板

```text
审计范围：

结论：

问题列表：
| 级别 | 位置 | 问题 | 影响 | 建议 |
|---|---|---|---|---|

已核实证据：

未覆盖范围：

建议下一步：
```

## 9. 最终答复原则

- 先给结论，再给证据。
- 明确区分“已修改”“建议修改”“未修改”。
- 明确区分“结构已核实”“业务已验收”“口径待确认”。
- 不把查询通过说成口径正确。
- 不把权限可见说成公司全量。
