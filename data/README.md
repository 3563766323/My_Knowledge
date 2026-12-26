# WRT05-026-03 全电路知识图谱 · V4.1 详细版

依据 **V4.1 全电路识别版（2026-12-26 人工复核完成）** 重构的实体—关系知识图谱。

- 图谱规模：**505 个节点 / 1,425 条关系**
- 覆盖：**102 条回路**（80 负载 + 10 进线/馈线 + 7 应急电池 + 4 未编号备用 + 1 辅助）、**20 个供电段**（7 个供电族）、**15 张图幅**（S01–S15，含 S15 补图）
- 复核状态：**开放待确认 0 项**，Q-01～Q-13 共 13 项已解决 / 已确认
- 校验：**PASS — 100 / 100 项**（见 kg_validation_report.md）
- 说明：这不是重新识别；本图谱把已复核的 V4.1 台账实体化，**不引入新的电气事实**。

> 旧版 L2 图谱（97 回路 / 210 节点 / 368 边，仍有 59 条待核）保留在 ../knowledge_graph_L2/，只作历史版本；新工作请使用本目录。

## 1. 这一版重构了什么

| | 旧 L2 候选图谱 | **V4.1 详细版** |
|---|---:|---:|
| 回路 | 97 | **102** |
| 节点 / 边 | 210 / 368 | **505 / 1,425** |
| 供电段 | 未建模（仅图幅/电缆分组） | **20 个供电段 + 7 个供电族** |
| 断路器 | 78 / 97 有保护，20 条推断 | **92 / 102 有保护**（91 direct + 1 inferred） |
| 开放待确认 | 59 条冲突记录 / 41 条回路 | **0**（13 项复核结论全部回填） |
| 接触器 | terminal 字段变体 | **84 个接触器编号 / 86 条边**（KM42/KM43 合并成组展开） |
| 子码 / 复核 / 变更 | 无 | **7 子码、13 复核记录、137 条字段差异** |
| 主设备 / 母线 | 无 | **7 个主干设备节点 + 4 条主母线** |

V4.1 相对旧台账有 137 条差异，覆盖 6 个业务字段（名称 24、功率 41、电缆 0、断路器 12、额定电流 10、接触器 50），全部作为 ChangeRecord 节点挂到对应回路上。137 条**不覆盖 confidence 等元数据变化**，也不含旧 rated_current_a（字符串）→新 rating_a（整数）的类型归一；下游比较请按这 6 个字段取值归一。

## 2. 文件

| 文件 | 内容 |
|---|---|
| kg_nodes.jsonl | 505 节点：id / type / name / properties / confidence / evidence / sources |
| kg_edges.jsonl | 1,425 边：id / source / relation / target / confidence / evidence / properties / sources |
| kg_nodes.csv / kg_edges.csv | CSV 镜像（properties / evidence / sources 以 JSON 字符串保存） |
| kg_triples.tsv | source → relation → target 三元组 |
| kg_graph.json | networkx / d3 风格 nodes + links |
| kg_schema.json | 本体：14 类节点、27 类关系、层、ID 规范、中文标签、口径 |
| kg_stats.json | 计数、源文件 SHA-256、审阅摘要 |
| v4_supplement.json | 阅读层映射的逐条依据（主设备、母线、供电段上下游、设备关联、复核→回路） |
| kg_validation_report.md / kg_validation.json | 100 项校验（结构、源字段逐项、计数、证据、重号、复核、变更） |
| independent_audit.md | 独立审计记录：数据层 PASS（无数据错误）；含初轮保留项处置与界面审计 |
| build_kg_v4.py | 可重跑生成脚本 |
| validate_kg_v4.py | 独立校验脚本 |
| export_cypher_v4.py / neo4j_import.cypher | Neo4j 导入（KGNode + 具体类型标签 + 有类型关系） |
| ../reports/全电路知识图谱_V4.1/index.html | 详细版交互界面（总览 / 供电图谱 / 图谱工作台 / 回路台账 / 复核变更 / 本体） |

## 3. 图谱分层

| 层 | 节点类型 | 数量 | 说明 |
|---|---|---:|---|
| 文档 | Drawing、Sheet | 1 + 15 | 图纸与 15 张图幅；图幅指向 screens/Sxx.png |
| 供电 | SupplyFamily、SupplySection、PowerDomain、MainBus | 7 + 20 + 5 + 4 | 族 → 段 → 供电域 / 主母线；20 段有序 |
| 主干设备 | Equipment | 7 | P-TM、100A 保护元件、50A 二极管×3、AC380→DC24×10、DC24→DC12×3、UPS、应急蓄电池组 |
| 回路 | Circuit、Subcode | 102 + 7 | 102 条回路完整复制 V4.1 源字段；7 个次段子码照图保留 |
| 元件 | Breaker、Contactor、CableSpec | 91 + 84 + 12 | 按编号/规格归并；重号不合并成 1 条回路 |
| 审阅 | ReviewItem、ChangeRecord | 13 + 137 | Q-01～Q-13 复核回复；旧→新的 6 业务字段差异 |

### 节点与关系计数

节点：Drawing 1 · Sheet 15 · SupplyFamily 7 · SupplySection 20 · PowerDomain 5 · MainBus 4 · Equipment 7 · Circuit 102 · Breaker 91 · Contactor 84 · CableSpec 12 · Subcode 7 · ReviewItem 13 · ChangeRecord 137

关系：HAS_SHEET 15 · HAS_FAMILY 7 · HAS_SECTION 20 · HAS_VOLTAGE_DOMAIN 5 · HAS_MAIN_BUS 4 · HAS_EQUIPMENT 7 · HAS_CIRCUIT 102 · HAS_BREAKER 91 · HAS_CONTACTOR 84 · HAS_CABLE_SPEC 12 · HAS_REVIEW 13 · HAS_CHANGE_RECORD 137 · CONTAINS_SECTION 20 · CONTAINS_CIRCUIT 102 · HAS_SUBCODE 7 · ON_VOLTAGE_DOMAIN 102 · PROTECTED_BY 92 · USES_CONTACTOR 86 · USES_CABLE_SPEC 98 · EVIDENCED_BY 163 · CONNECTS_EQUIPMENT 7 · UPSTREAM_OF 18 · CONNECTS_BUS 20 · USES_EQUIPMENT 21 · AT_VOLTAGE 4 · ADDRESSES_CIRCUIT 51 · ON_CIRCUIT 137

## 4. 怎么读一张图

以 P-44（小型号笛，250W）为例：

~~~cypher
MATCH (c:Circuit {code:'P-44'})
OPTIONAL MATCH (g:SupplySection)-[:CONTAINS_CIRCUIT]->(c)
OPTIONAL MATCH (c)-[:ON_VOLTAGE_DOMAIN]->(d:PowerDomain)
OPTIONAL MATCH (c)-[:PROTECTED_BY]->(b:Breaker)
OPTIONAL MATCH (c)-[:USES_CONTACTOR]->(k:Contactor)
OPTIONAL MATCH (c)-[:USES_CABLE_SPEC]->(cs:CableSpec)
OPTIONAL MATCH (c)-[:EVIDENCED_BY]->(s:Sheet)
RETURN g.code, c.display_name, c.power, d.code, b.code, b.rated_current_values, k.code, cs.spec, s.id;
~~~

P-44 的断路器是 QF83，但 **QF83 同时保护 P-44（20A）与 P-77（10A）**——这是原图重号（用户 Q-02 确认照图）。QF83 节点保留两组读数（rated_current_values = [10, 20]，rated_current_a = null，防止误当作唯一整定）。接触器 K40 与 KM36 同样是原图重号，也按要求保留双回路。

### 重要口径

- Circuit 的属性是 V4.1 rows 的逐字段复制（全部源字段 + code），并保留 confidence / evidence / locator / notes。
- PROTECTED_BY、USES_CONTACTOR、USES_CABLE_SPEC、ON_VOLTAGE_DOMAIN、CONTAINS_CIRCUIT 全部由源字段直接生成。
- **4 条未编号备用 SP-01～SP-04 在 V4.1 中没有电缆规格**；图谱不制造 CableSpec 边（没有“未知规格”占位节点）。
- **只有 P-105 经 QFC NSX50N 是 inferred（medium）**；其余 91 条 breaker 为 direct。QFA / QFB / QFC 图面仅印型号，不把 NSX100N/NSX50N 框架值写成 rated_current_a。
- EVIDENCED_BY 共 163 条：Circuit 106（102 条主图证 rows[].screen + 4 条 S15 的 also_confirms：P-30～P-33）、MainBus 16、Equipment 15、ReviewItem 26；每条都有 properties.evidence_role（primary / also_confirms / main_bus / equipment / review）。整理层边（USES_EQUIPMENT、UPSTREAM_OF 等）的 evidence 取端点图幅并集，是**关联图幅集合**，不是最小充分证据；Circuit 的 evidence 才是精确的 row.screen=[Sxx]。
- V4.1 共 83 条有功率（80 条负载全部有功率 + 3 条备用），19 条无功率（进线/馈线、P-103、P-107、电池内部连接、充电线、FA-10、SP-02 等）；图谱不补造功率。

### 阅读层关系（整理，不是新识别）

下列关系是为了让图谱可导航而从 V4.1 文字/表格整理的，逐条 basis 见 v4_supplement.json：

| 关系 | 数量 | 依据 |
|---|---:|---|
| UPSTREAM_OF | 18 | groups[].path / desc 的供电段上下游；不推断未写明的电气连接。AC380-MAIN→AUX 为推定、confidence=medium |
| CONNECTS_BUS | 20 | 供电段 → 4 条主母线，带 role（汇入/引自/送往/经 100A 或 50A 二极管接）；AUX→AC380V-MAIN 为推定、confidence=medium |
| USES_EQUIPMENT | 21 | 供电段 → 主干设备（变换器按供电段归并；01–09 各一台，P-108 充电一台，DC12 三台） |
| CONNECTS_EQUIPMENT | 7 | 回路 → 直接连接的设备（P-104/P-105→P-TM；P-107→UPS；P-108/P-109→电池/变换器/100A） |
| ADDRESSES_CIRCUIT | 51 | 13 条复核回复按其标题/正文提到的回路映射；Q-12 取 S01/S02/S06 中无相别的 16 条；Q-09 是 QF47 跳号，无回路 |
| ChangeRecord / ON_CIRCUIT | 137 | v4_diff.json 的 6 业务字段差异（name/power/cable/breaker/rating_a/contactor），全部指向对应回路 |

UPSTREAM_OF 的有向结构（概要）：

~~~text
AC380-IN → AC380-MAIN
AC380-IN → AC380-OUT
AC380-MAIN → P-TM → AC220-MAIN
AC380-MAIN → DC24-G01 … DC24-G09
AC380-MAIN → BAT-LINK
AC380-MAIN → AUX
DC24-G02 → DC12-G01
DC24-G09 → DC12-G02 / DC12-G03
~~~

BAT 为应急电池内部连接段，无额外上下游边；它经 Equipment 应急蓄电池组与 BAT-LINK 对齐。

**AUX 的推定**：V4.1 Q-08 只确认 FA-10 接 AC380V，groups.AUX.path 写 AC380V 母线，但 03 主母线 AC380V-MAIN 的“所属范围”没有列 FA-10，S01 中 FA-10 自仪器舱边界引出。本图把 AUX→AC380V 主母线的 2 条整理层边（UPSTREAM_OF、CONNECTS_BUS）标为 confidence=medium，role 写“引自（推定）”；ON_VOLTAGE_DOMAIN FA-10→AC380V 则是源字段 bus 的直接结果。

**FA-10 的 03 行**：03 主设备表第 16 行“辅助支路 FA-10”没有独立 Equipment 节点，由同名 circuit:FA-10 承接（共 16 行 = 7 保护类 breaker + KM42/KM43 2 接触器 + 7 Equipment + FA-10 回路）。

## 5. Neo4j 导入与查询

~~~bash
cypher-shell -u neo4j -p <password> -f neo4j_import.cypher
~~~

导入后每个节点有 KGNode 和具体类型标签（Circuit / Breaker / Sheet / ReviewItem …），关系类型就是本体关系名。每个节点/边同时保留 properties_json（完整嵌套属性）；常用标量属性单独展开，便于查询。

~~~cypher
// 102 条回路按供电域统计
MATCH (c:Circuit)-[:ON_VOLTAGE_DOMAIN]->(d:PowerDomain) RETURN d.code, count(*);

// QF83 的双回路与双整定
MATCH (b:Breaker {code:'QF83'})<-[:PROTECTED_BY]-(c:Circuit)
RETURN c.code, c.display_name, c.rating_a, c.breaker_display;

// 一个供电段的回路与保护
MATCH (s:SupplySection {code:'DC24-G07'})-[:CONTAINS_CIRCUIT]->(c:Circuit)
OPTIONAL MATCH (c)-[:PROTECTED_BY]->(b:Breaker)
RETURN c.code, c.display_name, b.code, c.rating_a, c.breaker_display;

// 供电段上下游
MATCH (a:SupplySection)-[:UPSTREAM_OF]->(b:SupplySection) RETURN a.code, b.code;

// 复核项 Q-07 涉及的回路
MATCH (:ReviewItem {code:'Q-07'})-[:ADDRESSES_CIRCUIT]->(c:Circuit) RETURN c.code, c.name;
~~~

原生 JSONL 也可直接用 Python 读取：

~~~python
import json
nodes = [json.loads(l) for l in open('kg_nodes.jsonl', encoding='utf-8') if l.strip()]
edges = [json.loads(l) for l in open('kg_edges.jsonl', encoding='utf-8') if l.strip()]
~~~

## 6. 重建

在 knowledge_graph_V4 目录下执行：

~~~powershell
# 使用 DSH 自带 Python（需 openpyxl；系统 python 可能没有）
& $py build_kg_v4.py
& $py validate_kg_v4.py
& $py export_cypher_v4.py
~~~

重建读取：

- ../reports/全电路大观_V4/v4_circuits.json
- ../reports/全电路大观_V4/v4_diff.json
- ../reports/全电路大观_V4/WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx 的 03_主干设备与母线

源文件 SHA-256 记录在 kg_stats.json；源变化时校验会报哈希不一致。

## 7. 边界与已知说明

1. 图谱是 **V4.1 的实体化重构**，不是重新 OCR / 重新识图，也不是 PDF 矢量几何网表。
2. 未建模 L3 端口 / WireNet；旧 knowledge_graph_L3 的几何网表尝试未通过，仅作研究记录。
3. 同编号设备的“语义重号”保留为多回路共用同一节点：QF83（P-44/P-77）、K40（P-44/P-77）、KM36（P-32/P-33）。不应把它们解释成同一个物理装置；节点 note 与 rating 明细已注明。
4. QF83 的 20A/10A 双整定不是数据错误，是原图如此且经用户确认。
5. 旧 L2 中的 KU/IX/X 前缀 terminal 已由 V4.1 的 contactor 字段取代（按图面 K/KM 纠正），不要再混用旧字段。
6. 字体/外部网络：交互界面完全离线；图谱数据不依赖网络。
