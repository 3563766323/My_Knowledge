# WRT05-026-03 全电路知识图谱 V4.1 详细版 · 校验报告

**PASS — 100 / 100 项通过**

图谱：**505 节点 / 1,425 关系**，由 v4_circuits.json（102 回路 / 20 供电段 / 15 图幅）、v4_diff.json（137 条变更）与正式表 03_主干设备与母线 重构。

## 校验结果

| 序号 | 检查项 | 结果 | 说明 |
|---:|---|---|---|
| 1 | 交付文件齐全 | PASS | 缺失:  |
| 2 | 节点 id 唯一 | PASS |  |
| 3 | 边 id 唯一 | PASS |  |
| 4 | 无重复三元组 | PASS |  |
| 5 | 无悬空边 | PASS |  |
| 6 | 节点类型均已在 schema 声明 | PASS |  |
| 7 | 关系类型均已在 schema 声明 | PASS |  |
| 8 | 节点数 = 505 | PASS | 505 |
| 9 | 边数 = 1425 | PASS | 1425 |
| 10 | 所有关系端点类型合法 | PASS |  |
| 11 | 所有节点均带图证 | PASS |  |
| 12 | 所有边均带图证 | PASS |  |
| 13 | 所有图证编号均在 S01–S15 内 | PASS |  |
| 14 | 15 张图幅全部被引用 | PASS | [] |
| 15 | 从 Drawing 出发可到达全部节点 | PASS | 未到达:  |
| 16 | 无孤立节点 | PASS |  |
| 17 | 节点类型统计一致 | PASS |  |
| 18 | 关系类型统计一致 | PASS |  |
| 19 | kg_graph.json 与 JSONL 同构 | PASS |  |
| 20 | 源文件哈希未变：v4_circuits.json | PASS |  |
| 21 | 源文件哈希未变：v4_diff.json | PASS |  |
| 22 | 源文件哈希未变：WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx | PASS |  |
| 23 | 源文件哈希记录完整 | PASS |  |
| 24 | 源台账 102 条 | PASS |  |
| 25 | 源台账开放待确认 0 项 | PASS |  |
| 26 | 源台账复核记录 13 项 | PASS |  |
| 27 | 源台账 20 个供电段 | PASS |  |
| 28 | 源台账 15 张图幅 | PASS |  |
| 29 | 旧 97 编号全部覆盖 | PASS |  |
| 30 | 新增 5 个编号与台账一致 | PASS |  |
| 31 | Circuit 节点 102 条 | PASS |  |
| 32 | Circuit 编号集合与源完全一致 | PASS |  |
| 33 | Circuit 属性逐字段忠实回填（102 × 全部源字段） | PASS | [] |
| 34 | Circuit 各有且仅有 1 条主图证边（102） | PASS |  |
| 35 | 主图证与 rows[].screen 一致 | PASS |  |
| 36 | S15 补充确认 4 条边（P-30～P-33） | PASS |  |
| 37 | 每条回路归属唯一供电段并被 Drawing 索引 | PASS |  |
| 38 | 供电段回路集合 = 源 rows.group（20 段 / 102 条） | PASS |  |
| 39 | 102 条回路各接 1 个供电域且与 bus 一致 | PASS |  |
| 40 | 供电域分布 = 12 / 35 / 42 / 6 / 7 | PASS | Counter({'DC24': 42, 'AC220V': 35, 'AC380V': 12, 'BATTERY': 7, 'DC12': 6}) |
| 41 | 供电域节点计数与分布一致 | PASS |  |
| 42 | Breaker 节点 91 个 | PASS |  |
| 43 | Breaker 编号集合 = 92 条 breaker 字段去重 | PASS |  |
| 44 | PROTECTED_BY 边 92 条 | PASS |  |
| 45 | 92 有 QF 回路 → 对应断路器；10 无 QF 无保护边 | PASS | [] |
| 46 | breaker_basis = 91 direct + 1 inferred（P-105） | PASS |  |
| 47 | 仅 QF83 为共享断路器（P-44 / P-77） | PASS |  |
| 48 | QF83 保留双整定 20A / 10A 且不强行合并 | PASS |  |
| 49 | 无源整定的 QFA/QFB/QFC 不被填料 | PASS |  |
| 50 | 每个断路器都被至少一条回路保护 | PASS |  |
| 51 | 主设备表的 7 个保护类设备均回填 breaker 节点 | PASS |  |
| 52 | Contactor 节点 84 个 | PASS |  |
| 53 | Contactor 编号集合 = contactor 字段拆并去重 | PASS |  |
| 54 | USES_CONTACTOR 边 86 条（85 条记录，KM42/KM43 展开） | PASS |  |
| 55 | 每条回路 contactor 字段与接触器边一致 | PASS |  |
| 56 | 接触器共享仅 K40、KM36（照原图重号） | PASS | ['K40', 'KM36'] |
| 57 | KM42 / KM43 接触器回填主设备信息 | PASS |  |
| 58 | CableSpec 节点 12 个 | PASS |  |
| 59 | CableSpec 集合 = cable 字段去重 | PASS |  |
| 60 | USES_CABLE_SPEC 边 98 条 | PASS |  |
| 61 | 4 条备用回路无 cable，不制造规格边 | PASS |  |
| 62 | 1X25 的 CEFR/SA 限定保留在 CableSpec | PASS |  |
| 63 | Subcode 节点 7 个、父回路 5 个、边 7 条 | PASS |  |
| 64 | 次段子码及父回路逐项一致（含错位编号） | PASS |  |
| 65 | Sheet 节点 15 个 | PASS |  |
| 66 | HAS_SHEET 15 条 | PASS |  |
| 67 | 图幅 row_ids / row_count / also_confirms 与源一致 | PASS |  |
| 68 | S15 标记为补充图 | PASS |  |
| 69 | 图幅截图物理文件齐全（reports/全电路大观_V4/screens） | PASS |  |
| 70 | SupplyFamily 7 个 | PASS |  |
| 71 | 供电族标签/计数 = meta.counts.family | PASS |  |
| 72 | CONTAINS_SECTION 20 条；每段恰属 1 族 | PASS |  |
| 73 | 供电段节点 20 个 | PASS |  |
| 74 | 供电段计数合计 102 | PASS |  |
| 75 | PowerDomain 5 个 | PASS |  |
| 76 | MainBus 4 个、AT_VOLTAGE 4 条 | PASS |  |
| 77 | 主母线电压制式映射 AC380V×2 / AC220V / DC24 | PASS |  |
| 78 | 03 主设备表重读仍为 16 行、4 母线 | PASS |  |
| 79 | 7 个 Equipment 节点逐字段回填 03 主设备表 | PASS |  |
| 80 | 4 个 MainBus 节点逐字段回填 03 主要母线 | PASS |  |
| 81 | 03 的 16 条主设备记录全部有图谱归属（断路器/接触器/主干设备/FA-10） | PASS | 16: [] |
| 82 | UPSTREAM_OF 18 条 | PASS |  |
| 83 | UPSTREAM_OF 无环（供电段级 DAG） | PASS |  |
| 84 | CONNECTS_BUS 20 条；均有 role/basis 且指向 MainBus | PASS |  |
| 85 | USES_EQUIPMENT 21 条 | PASS |  |
| 86 | CONNECTS_EQUIPMENT 7 条 | PASS |  |
| 87 | ReviewItem 13 个 | PASS |  |
| 88 | 13 条复核记录字段 / 图证逐项一致 | PASS |  |
| 89 | 复核图证边 26 条 | PASS |  |
| 90 | 复核 → 回路 51 条；Q-09 无回路；Q-12 16 条 | PASS |  |
| 91 | 复核引用回路均存在 | PASS |  |
| 92 | Q-01/Q-02/Q-03/Q-07/Q-08/Q-10 直指对应回路 | PASS |  |
| 93 | ChangeRecord 137 个 | PASS |  |
| 94 | 137 条字段变更逐项一致，并指向正确回路 | PASS |  |
| 95 | diff 字段计数 = 12/10/41/24/50/0 | PASS |  |
| 96 | ON_CIRCUIT 137 条 / HAS_CHANGE_RECORD 137 条 | PASS |  |
| 97 | EVIDENCED_BY 163 条 = Circuit106 + MainBus16 + Equipment15 + ReviewItem26，且 evidence_role 全部齐备 | PASS | Counter({'Circuit': 106, 'ReviewItem': 26, 'MainBus': 16, 'Equipment': 15}) |
| 98 | QF83/K40 重号、KM36 重号均有 note 且保留双回路 | PASS |  |
| 99 | CSV 行数 = 505 节点 + 1425 边（含表头） | PASS |  |
| 100 | kg_triples.tsv 行数 = 1426（含表头） | PASS |  |

## 图谱规模

| 层 | 节点类型 | 数量 |
|---|---|---:|
| document | 图纸（Drawing） | 1 |
| document | 图幅（Sheet） | 15 |
| supply | 供电族（SupplyFamily） | 7 |
| supply | 供电段（SupplySection） | 20 |
| supply | 供电域（PowerDomain） | 5 |
| supply | 主母线（MainBus） | 4 |
| equipment | 主干设备（Equipment） | 7 |
| circuit | 回路（Circuit） | 102 |
| component | 断路器（Breaker） | 91 |
| component | 接触器（Contactor） | 84 |
| component | 电缆规格（CableSpec） | 12 |
| circuit | 次段子码（Subcode） | 7 |
| audit | 复核记录（ReviewItem） | 13 |
| audit | 字段变更（ChangeRecord） | 137 |
| **合计** |  | **505** |

| 关系 | 中文 | 数量 |
|---|---|---:|
| HAS_SHEET | 包含图幅 | 15 |
| HAS_FAMILY | 包含供电族 | 7 |
| HAS_SECTION | 包含供电段 | 20 |
| HAS_VOLTAGE_DOMAIN | 包含供电域 | 5 |
| HAS_MAIN_BUS | 包含主母线 | 4 |
| HAS_EQUIPMENT | 包含主干设备 | 7 |
| HAS_CIRCUIT | 包含回路 | 102 |
| HAS_BREAKER | 包含断路器 | 91 |
| HAS_CONTACTOR | 包含接触器 | 84 |
| HAS_CABLE_SPEC | 包含电缆规格 | 12 |
| HAS_REVIEW | 包含复核记录 | 13 |
| HAS_CHANGE_RECORD | 包含字段变更 | 137 |
| CONTAINS_SECTION | 含供电段 | 20 |
| CONTAINS_CIRCUIT | 含回路 | 102 |
| HAS_SUBCODE | 含次段子码 | 7 |
| ON_VOLTAGE_DOMAIN | 接入供电域 | 102 |
| PROTECTED_BY | 保护 | 92 |
| USES_CONTACTOR | 带接触器 | 86 |
| USES_CABLE_SPEC | 使用电缆规格 | 98 |
| EVIDENCED_BY | 图证指向 | 163 |
| CONNECTS_EQUIPMENT | 连接主干设备 | 7 |
| USES_EQUIPMENT | 关联主干设备 | 21 |
| CONNECTS_BUS | 接入主母线 | 20 |
| AT_VOLTAGE | 电压制式 | 4 |
| UPSTREAM_OF | 上游供电段 | 18 |
| ADDRESSES_CIRCUIT | 涉及回路 | 51 |
| ON_CIRCUIT | 指向回路 | 137 |
| **合计** |  | **1425** |

## 关键事实

- 102 条回路 = 80 负载 + 10 进线/馈线 + 7 应急电池 + 4 未编号备用 + 1 辅助。
- 20 个供电段（7 个供电族）、15 张图幅（含 S15）、5 个供电域、4 条主要母线、7 个主干设备节点。
- 91 个断路器编号，92 条 PROTECTED_BY；QF83 是唯一共享编号（P-44 20A / P-77 10A），10 条无 QF；P-105→QFC 是唯一 inferred。
- 84 个接触器编号，86 条 USES_CONTACTOR；K40、KM36 为原图重号；KM42 / KM43 为一组控制接触器。
- 12 个电缆规格，98 条 USES_CABLE_SPEC；SP-01～SP-04 无 cable 字段，不造规格边。
- 7 个次段子码，5 个父回路，照图保留错位编号（Q-04）。
- 13 条复核记录全部已解决 / 已确认，0 条开放；映射到 51 条涉及回路与 26 条图证。
- 137 条旧版差异覆盖 6 个业务字段：名称 24、功率 41、电缆 0、断路器 12、额定电流 10、接触器 50；全部指向回路。不含 confidence 等元数据变化。

## 口径与边界

- 本图谱不是重新识别，而是 V4.1 已复核台账的**实体—关系化重构**。
- 直接层：Circuit 属性完整复制 V4.1 rows 的全部源字段；所有 Circuit 关系严格由 source 的 breaker / contactor / cable / bus / screen / subcodes / group 字段生成。
- 整理层（UPSTREAM_OF、CONNECTS_BUS、USES_EQUIPMENT、CONNECTS_EQUIPMENT、ADDRESSES_CIRCUIT、ChangeRecord）均见 v4_supplement.json 的 basis，逐条可回溯至 groups[].path/desc、复核回复或 03 主设备表。
- EVIDENCED_BY 的 4 条 also_confirms 边来自 screens[S15].also_confirms（P-30～P-33）；其余 102 条来自 rows[].screen；57 条 MainBus/Equipment/Review 证据也都有 evidence_role。整理层边的 evidence 为端点图幅并集（关联集合，不是最小充分证据）。
- AUX→AC380V 主母线的 2 条整理层边为推定：Q-08 只确认接 AC380V，03 主母线 scope 未列 FA-10；两条边 confidence=medium。FA-10 的 03 行由 circuit:FA-10 承接，不另建 Equipment。
- 137 条 ChangeRecord 只覆盖 6 个业务字段，不含 confidence；旧 rated_current_a 为字符串、新 rating_a 为整数。
- 拓扑关系 UPSTREAM_OF / CONNECTS_BUS 是从 groups[].path/desc 与 03 整理的阅读层，不改变源台账事实。
- 图幅的物理图像在 reports/全电路大观_V4/screens/Sxx.png；图谱自身只存编号与证据关系。

## 文件

- kg_nodes.jsonl / kg_edges.jsonl — 规范图谱（505 节点 / 1,425 边，带 properties、confidence、evidence、sources）。
- kg_nodes.csv / kg_edges.csv — CSV 镜像；kg_triples.tsv — 三元组。
- kg_graph.json — networkx / d3 风格的 nodes + links。
- kg_schema.json — 本体、类型中文名、层、ID 规范、关系定义。
- kg_stats.json — 计数、源文件哈希、审阅摘要。
- v4_supplement.json — 阅读层映射的逐条依据（主设备/母线/供电段上下游/复核关联）。
- neo4j_import.cypher — Neo4j 节点/关系导入脚本。

