# 建类与拆类判定规则

## 1. 先区分三个层次

很多争议来自把“订单”“订单事实”“来源记录”混成一个东西。

| 层次 | 回答的问题 | 例子 |
|---|---|---|
| 订单身份 | 这是不是同一笔业务订单 | `Order` |
| 派生事实类型 | 这笔订单产生了哪一种分析事实 | `OrderPerformanceDetail`、`RouteManagementPerformanceDetail` |
| 来源记录结构 | 某个数据集的一行是怎么观察和承载这些事实的 | `AnalysisRecord`、具体来源记录子类 |

一个记录可以引用订单，但它本身不必是订单；一个派生事实可以来自订单，但它不必与另一个派生事实同类。

## 2. `AnalysisRecord` 是什么

`AnalysisRecord` 是**来源分析记录**，不是订单，也不是订单经营事实。

- 它表示一次读取中观察到的来源行。
- 它可以保留客户引用、订单引用、来源分类和来源字段值。
- 它的行标识不等于订单键。
- 它的观察时间不等于数据快照时间。
- 它和 `Party`、`OrderFact`、`SourceIdentifier` 分离。
- 详细粒度以线上语义为准，父类不统一声明一单一行或多行。

概念上它应作为来源记录的通用基类；OWL 没有 `abstract` 关键字，所以通过注释、绑定规则和评审约束它，而不是靠语法关键字。

允许把 `AnalysisRecord` 用作尚未细分来源结构的兼容回退，但必须满足：

- 目标业务事实已通过 `fact_class` 或 `record_class` 表达。
- 不把 `AnalysisRecord` 解释为订单事实。
- 不据此推导订单身份、粒度或业务口径。
- 来源结构稳定、主体明确时，优先建立具体来源记录子类。

## 3. “都是订单”不等于“同一个记录主体”

判断记录主体时，要问“这条记录描述的是什么事实”，而不是只问“它引用了什么”。

例如：

| 数据集 | 引用订单 | 目标事实 | 记录描述的事实 |
|---|---|---|---|
| `sales_order_profitshare_detail` | 是 | `OrderPerformanceDetail` | 第一阶段销售分润处理明细 |
| `supply_fcl_booking_detail` | 是 | `RouteManagementPerformanceDetail` | 航管/订舱业绩统计投影 |

两者都引用订单，但一个是分润处理事实，一个是航管统计事实；它们的派生链、生命周期、统计作用和目标类不同。因此“记录主体不同”在**事实类型层**成立，在**订单身份层**不成立。

当前 `source_record_class` 使用通用 `AnalysisRecord`，只说明来源结构尚未细分，不代表两个数据集是同一个业务事实。

## 4. 建类八问

1. 实例是什么？
2. 怎样判断两个实例相同？
3. 哪些变化不改变身份？
4. 它是不是已有对象的角色、状态、版本或期间？
5. 它是不是只是粒度、来源、指标或报表差异？
6. 它满足“每个 A 都是 B”吗？
7. 它的身份标准与父类兼容吗？
8. 它的来源和绑定证据是什么？

任何一项答不清，先停在评审。

## 5. 建类还是别的东西

| 差异 | 应该做什么 |
|---|---|
| 新的独立业务对象、事实或关系身份 | 建类 |
| 关系本身有身份、状态、有效期、多参与方 | 建关系对象或成员关系对象 |
| 角色、状态、版本、期间 | 关系、角色关系或属性 |
| 同一主体的行数、汇总层级 | 粒度注解和绑定 |
| 来源表、数据集、字段 | 物理绑定 |
| 指标、公式、枚举、单位 | 线上语义层 |
| 分摊比例、适用条件、例外 | 业务规则层 |
| 加工字段与分析字段的重新解释 | 跨层治理注解 |
| 报表、算法、预测周期 | 应用层或结果事实，不建业务类 |

## 6. 应该拆类

- 实例主体不同，身份标准不同。
- 生命周期不同，创建、失效、版本化方式不同。
- 结构约束不同，例如一个必须有订单引用，另一个根本没有订单身份。
- 关系本身有独立 ID、状态、有效期或来源。
- 同一名称下实际存在两种业务含义，不能互相替代。

## 7. 不应该拆类

- 一行还是多行。
- 明细、日汇总、月汇总。
- 来自不同表、数据集或系统。
- 指标不同、公式不同。
- 报表不同、算法不同、预测周期不同。
- 状态不同。
- 角色不同。
- 版本不同。
- 审批状态不同。
- 名称相同但来源不同。

## 8. 粒度规则

- 业务身份、逻辑粒度、物理行粒度、记录粗粒度类型必须分开。
- 详细粒度只以线上语义 `l4_query_dataset.grain` 为准。
- TTL 只登记 `recordGrainType` 粗类型和 `grainAuthority` 指向。
- 多行不是错误；没有核实前不按订单 ID 去重。
- 聚合结果只有具备独立身份时才建结果事实类。

## 9. 跨层规则

- 加工字段与 AI 分析字段不能用别名或 `owl:sameAs` 静默合并。
- 使用 `semanticLayer`、`exposureStatus`、`semanticMappingType`、`semanticMappingTarget`、`semanticMappingBasis`、`semanticMappingVerifiedAt`。
- 典型关系：`equivalent`、`renamed`、`derived`、`reinterpreted_not_equivalent`。
- `profitSource` 与 `is_self_cargo` 是 `reinterpreted_not_equivalent`，不能互相替代。

## 10. 命名规则

- 类名表达业务身份或事实类型，不表达表、数据集、字段、报表、算法。
- 使用 PascalCase，单数名词或名词短语。
- `AnalysisRecord` 后缀只用于真实的来源观察结构。
- 禁止 `New`、`Temp`、`V2`、`Final`、日期和版本号进入类名。
- 标签用中文，注释写定义、身份、边界、来源和“不表达什么”。

## 11. 当前运价记录结构

```text
AnalysisRecord
└── FreightPriceRecord                  运价相关来源记录的上位分类，不承载统一粒度
    ├── RouteProductCostRecord          航线商品/柜型成本观察，无订单身份，route_cost_record
    └── OrderFreightCostSellingRecord   订单海运费成本卖价明细，有订单身份，order_detail_multirow
```

三个类分别回答：

- `FreightPriceRecord`：这些记录在业务上属于运价相关来源，但不声明统一粒度。
- `RouteProductCostRecord`：记录的是航线商品或柜型成本观察，不是订单事实。
- `OrderFreightCostSellingRecord`：记录的是订单级海运费成本与卖价明细，引用订单但不是订单本身。

## 12. 反模式

| 反模式 | 正确做法 |
|---|---|
| 一张表建一个类 | 多表映射同一类，或按主体拆类 |
| 一个数据集建一个类 | 用 `source_record_class` 和绑定 |
| 一个指标建一个类 | 用 `MetricDefinition` |
| 按一行/多行拆类 | 用 `recordGrainType` |
| 按状态/角色/版本建子类 | 用属性或关系对象 |
| 用 `owl:sameAs` 合并同名对象 | 核验身份后建立映射 |
| 把 domain/range 当外键 | 用数据验证关联和基数 |
| 在 TTL 复制公式和枚举 | 指向线上语义 |
| 用订单 ID 去重多行记录 | 先核实 grain |
| 把 `AnalysisRecord` 当订单事实 | 用 `fact_class`/`record_class` 表达目标事实 |
