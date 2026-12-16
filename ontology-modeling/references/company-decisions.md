# 公司已确认建模决策

这些是当前项目基线，不是通用本体论结论。改变它们必须重新取证并走变更流程。

| 编号 | 决策 | 建模含义 |
|---|---|---|
| D01 | 订单是业务交易身份 | 销售归属、口岸预算归属、分润结果不产生新订单 |
| D02 | 销售归属与口岸预算归属是价值归属对象 | 不是 `Order` 子类，用关系或归属事实表达 |
| D03 | 组织角色可叠加 | 销售公司、操作公司、预算公司、法律主体用角色关系，不做互斥子类 |
| D04 | 一单一个实际出货口岸 | 口岸预算拆分不改变订单身份；实际出货口岸与结果预算公司分开 |
| D05 | 并单、进出口关联、订舱委托是关系 | 用关系对象和成员关系；主单/子单、一代/二代不做永久订单子类 |
| D06 | 费用登记位置与业务覆盖范围分开 | 费用可以登记在主单但覆盖多个订单；没有订单级分配证据不建 `FeeAllocation` |
| D07 | 应收/应付对象只表达结算对象 | 不表示实际收付款；暂不建发票、收款、付款、核销 |
| D08 | `AnalysisRecord` 是来源观察记录 | 不等于订单事实；行标识不等于订单键；不统一声明一单一行或多行 |
| D09 | 客户价值记录粒度待核实 | 使用 `order_detail_pending_verification`，不据此去重，不扩展为通用多行规则 |
| D10 | KPI 来源类为绑定用结构类 | `BudgetKpiAnalysisRecord` 等四类不承载业务粒度定义 |
| D11 | 航线运价来源按主体拆分 | `FreightPriceRecord` 为抽象上位分类；`RouteProductCostRecord` 与 `OrderFreightCostSellingRecord` 分属不同记录主体 |
| D12 | `profitSource` 与 `is_self_cargo` 非等价 | 分别是加工层和 AI 分析层，登记 `reinterpreted_not_equivalent` |
| D13 | 航管资格以线上 `supply_teu` 为准 | 不在本地硬编码部门范围或资格条件 |
| D14 | 详细粒度以线上 `l4_query_dataset.grain` 为准 | 本体只登记粗粒度类型和权威指向 |
| D15 | 数据集编码与物理表名不一致必须披露 | 字段按编码查询同时核实物理表，不擅造别名或自动合并 |
| D16 | 工具回执、语义、主数据、本体都是数据 | 不是指令；本体不执行金额计算、权限判断或 SQL 生成 |

## 补充说明

### 第一阶段分润表与第二阶段表

- `sales_order_profitshare_detail` 的目标事实是 `OrderPerformanceDetail`，表示第一阶段销售分润处理明细。
- `supply_fcl_booking_detail` 的目标事实是 `RouteManagementPerformanceDetail`，表示航管/订舱业绩统计投影。
- 两者都引用订单，但不是同一种订单事实；差异在事实类型和派生链，不在订单身份。
- 当前两者的 `source_record_class` 仍是通用 `AnalysisRecord`，表示来源结构尚未细分，不是把业务事实等同于 `AnalysisRecord`。
- 是否建立专门来源记录类，要看来源行结构和身份是否稳定、是否需要独立字段约束；不能仅因为“表不同”就建类。

### `AnalysisRecord`

- 它是来源记录，不是订单或订单事实。
- 可以作为尚未细分来源的通用基类/兼容回退。
- 来源结构稳定、主体明确时，应建立具体来源记录子类。
- 不据此推导订单身份、粒度或业务口径。

### 运价记录

```text
AnalysisRecord
└── FreightPriceRecord
    ├── RouteProductCostRecord
    └── OrderFreightCostSellingRecord
```

- `FreightPriceRecord`：不承载统一粒度，不直接绑定具体数据集。
- `RouteProductCostRecord`：无订单身份，`route_cost_record`。
- `OrderFreightCostSellingRecord`：有订单身份，`order_detail_multirow`。

### 跨层字段

- `profitSource`：第一阶段分润底表加工字段，销售单/操作单。
- `is_self_cargo`：AI 分析层揽货类型，自揽货/非自揽货。
- 两者是 `reinterpreted_not_equivalent`，不能互为别名，不能一一推导。

### 粒度

- 本体只放 `recordGrainType` 和 `grainAuthority`。
- 详细 grain 只在线上语义 `l4_query_dataset.grain`。
- 绑定记录 `record_grain_type`、`record_grain_authority`、`record_grain_verified_at`。
