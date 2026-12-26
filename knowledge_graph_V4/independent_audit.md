# WRT05-026-03 全电路知识图谱 V4.1 详细版 · 独立审计报告

- 审计人：kg-auditor（独立于构建者；只写本报告，未修改图谱数据、构建脚本或界面文件）
- 审计日期：2026-12-26
- 审计对象：`knowledge_graph_V4/`（kg_nodes.jsonl 505 条、kg_edges.jsonl 1425 条、kg_schema.json、kg_stats.json、v4_supplement.json、kg_validation_report.md 等）
- 对照源：`reports/全电路大观_V4/v4_circuits.json`（102 rows / 20 groups / 15 screens / 13 resolved_items）、`v4_diff.json`（137 changes）、`WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx`（03_主干设备与母线）、v4_validation_report.md；另用 `knowledge_graph_L2/l2_ledger.json` 复核 137 条差异，用 `reports/全电路大观_V4/screens/S01–S15.png` 做图像对照。
- 直接审计的界面：`reports/全电路知识图谱_V4.1/index.html` 与随附 `kg_viewer_data.json`（见第 9 节）。数据在 13:29 重建后 kg_viewer_data.json = 708,819 B；其 nodes/edges 与重建后的 KG JSONL 逐项相等（505/1425）。

## 1. 结论

**数据层结论：PASS（无数据错误）。** 先独立重算、再作全量逐字段 / 逐边核对：505 节点与 1425 条边可由 v4_circuits.json / v4_diff.json / 03 主设备表完整还原；102 条 Circuit 的全部源字段、各类实体节点的重建字段、各属性关系与证据均无错配、遗漏、编造或对 null 的自动补全；源内重号与子码错位按原图保留。**未发现数据错误。**

初轮审计记录 4 条**非阻断保留项**（均属阅读层标注精度 / 证据粒度 / 口径说明，不改变 505 / 1425 的源事实忠实性）：R-1 AUX→AC380V-MAIN 归属推定；R-2 部分整理层 evidence 取端点并集、且 57 条 EVIDENCED_BY 无 evidence_role；R-3 137 条差异覆盖 6 个字段、不含 confidence，旧台账额定电流是字符串需归一；R-4 03 的 FA-10 记录无独立节点、仅以同名回路承接。**lead 已于 13:29 重建并处置全部 4 项；本审计对最新数据复跑全部检查（仍 0 数据错误），逐项确认 R-1～R-4 已关闭，最终无未闭合保留项（见第 8.2 节）。**

**界面审计结论：PASS（以 13:42:16 最新版为准，sha256 443fcca1…）。** 六标签、总览入口、供电段→子图、全局与工作台检索、节点/边详情、邻居跳转、图证灯箱、台账筛选/抽屉/CSV、13 条复核、137 条变更、本体与数据链接均通过；1440×900 无水平溢出或文字截断，console error / pageerror / requestfailed 均 0。首轮 13:37:56 版曾发现「真实鼠标点图谱节点/边会被指针捕获重定向而清空选中」的交互缺陷，已由 builder 13:40:12 修复并复测通过，详见第 9.9 节。

## 2. 审计方法（不是复述验证报告）

1. 自写 Python（openpyxl）脚本**直接从** `v4_circuits.json`、`v4_diff.json`、正式表 03 和旧 L2 台账重算计数，再与 `kg_stats.json`、`kg_schema.json` 及实际 JSONL 对照；未以 `kg_validation_report.md` 的 PASS 作为任何一项的依据，该报告与 `validate_kg_v4.py` 仅在完成独立核对之后用于交叉对照。
2. 对 102 条 Circuit 做**全量**字段等值比较（含 `original_id`），对 14 类节点逐一重建并比对，对全部 1425 条边按关系到源字段重建期望集合，做集合相等比较；不是只依赖抽样。
3. 另做结构不变量检查：ID 唯一、三元组唯一、无悬空边、端点类型、证据编号合法、证据与端点关联、有向可达性、弱连通分量、UPSTREAM_OF 无环、图幅文件 sha256、源文件 sha256。
4. 用旧 L2 台账（97 条）重算旧→新字段差异，核对 137 条 diff 的 old / new 是否可复现；核对 `only_old` / `only_new`。
5. 图像对照：打开 S01、S02、S03、S04、S05、S06、S07、S08、S12、S13、S15 共 11 张截图，人工目视关键位号（QFA/QFB/QF1/QFC、QF83/K40、KM36、QF38、P-108/P-109 的 100A/50A、电池 2×3、P-103、FA-10、SP-01/02/03/04 等）。
6. 全过程只读源数据；仅新建 / 追加本报告。审计用临时脚本放在系统 TEMP，未写入图谱或界面目录。

## 3. 核心计数重算（源→图谱）

| 指标 | 重算依据（源） | 重算 | 图谱 / 统计 | 结果 |
|---|---|---:|---:|---|
| 图纸 Drawing | meta 的 drawing_no/platform/title/version/generated/method/revision_note、review_status(0 open/13 resolved) | 1 | 1 节点 | ✅ |
| 回路 Circuit | v4_circuits.rows 条数 | 102 | 102 节点 | ✅ |
| 供电段 SupplySection | groups 条数；codes 并集合 | 20 | 20 节点 | ✅ |
| 图幅 Sheet | screens 条数；row_ids 并集 | 15 | 15 节点 | ✅ |
| 供电族 SupplyFamily | meta.counts.family | 7 | 7 节点 | ✅ |
| 供电域 PowerDomain | rows.bus 去重 | 5 | 5 节点 | ✅ |
| 主母线 MainBus | 03 主要母线表行数 | 4 | 4 节点 | ✅ |
| 主干设备 Equipment | 03 非断路器/接触器设备：seq 6,9,10,11,12,13,14 | 7 | 7 节点 | ✅ |
| 断路器 Breaker | rows.breaker 去重 | 91 | 91 节点 | ✅ |
| 接触器 Contactor | contactor 按 / 拆分去重 | 84 | 84 节点 | ✅ |
| 电缆规格 CableSpec | rows.cable 去重 | 12 | 12 节点 | ✅ |
| 次段子码 Subcode | rows.subcodes 展平 | 7（5 个父回路） | 7 节点 | ✅ |
| 复核 ReviewItem | resolved_items；open_items | 13 / 0 | 13 节点 | ✅ |
| 变更 ChangeRecord | v4_diff.changes | 137 | 137 节点 | ✅ |
| PROTECTED_BY | rows.breaker 非空（direct 91 + inferred 1） | 92 | 92 边 | ✅ |
| USES_CONTACTOR | 85 条 contactor 记录展开（KM42/KM43 为 2 条） | 86 | 86 边 | ✅ |
| USES_CABLE_SPEC | rows.cable 非空（102−4 条无 cable 备用） | 98 | 98 边 | ✅ |
| EVIDENCED_BY | 102 主图证 + 4 S15 also_confirms + 16 母线 + 15 设备 + 26 复核图证 | 163 | 163 边 | ✅ |
| UPSTREAM_OF | v4_supplement.upstream_links | 18 | 18 边 | ✅ |
| CONNECTS_BUS | v4_supplement.section_bus_links | 20 | 20 边 | ✅ |
| USES_EQUIPMENT | v4_supplement.section_equipment_links | 21 | 21 边 | ✅ |
| CONNECTS_EQUIPMENT | v4_supplement.circuit_equipment_links | 7 | 7 边 | ✅ |
| ADDRESSES_CIRCUIT | 13 条复核的涉回路线 + Q-12 规则 | 51 | 51 边 | ✅ |
| ON_CIRCUIT / HAS_CHANGE_RECORD | v4_diff.changes | 137 | 137 / 137 边 | ✅ |
| 节点总数 | 以上 14 类之和 | 505 | 505 | ✅ |
| 边总数 | 以上 27 类关系之和 | 1425 | 1425 | ✅ |

口径明细亦已重算并一致：kind = 80 load / 10 feeder / 7 battery / 4 spare / 1 aux；bus = 12 AC380V / 35 AC220V / 42 DC24 / 6 DC12 / 7 BATTERY；state = 85 常规 / 5 备用 / 3 正常 / 9 应急；confidence = 92 high / 10 medium；有 QF 92（direct 91 + inferred 1），无 QF 10（P-85–P-91、P-108、P-109、FA-10）；with_power 83（80 负载全有功率 + SP-01/03/04）；with_phase 30；无 cable 4（仅 SP-01–SP-04）；distinct breakers 91（因 QF83 被 P-44/P-77 共用）；distinct contactors 84（K40 被 P-44/P-77 共用，KM36 被 P-32/P-33 共用）。`kg_stats.json` 全部对应项一致。

补充：元数据自洽。15 张图幅 row_count 合计 102、row_ids 并集 = 102 条回路且按 screen 精确分区；20 个 group 的 codes 并集 = 102 条且与 rows.group 一一对应；seq 1–102 连续无重号。旧 L2 97 条全部被 102 条覆盖，仅新增 5 条 = FA-10 + SP-01..04，only_old = []。

## 4. 全量一致性与边界检验

| 检验 | 做法 | 结果 |
|---|---|---|
| ID / 三元组 | 505 节点 ID、1425 边 ID、三元组去重，边 ID v4e0001–v4e1425 连续 | 0 重复、0 悬空、顺序完整 |
| Circuit 逐字段 | 102 条：source row 去 id 的 23 字段 + code，共 24 键全量等值；node.name = display_name；confidence = row.confidence；evidence = [row.screen] | 2448 个值 0 差异；SP 的 original_id 保留 |
| Circuit 字段保留 | 比较源 keyset 与 properties keyset，查缺失 / 多余；原 `id` 映射为 properties.code，其余原样 | 0 缺失；无对 null 的补写 |
| Sheet | 15 张：order、original_filename、width、height、bytes、sha256、row_ids、row_count、also_confirms 等逐项；summary 仅按源做「用户补图：→补图：」规范化；file/image/thumbnail 指向实际存在文件 | 全部一致；15 个 PNG 的 sha256 与源 screens[].sha256 实算吻合 |
| Family | 7 族：label、order、count、section_count、sections；evidence 取族内图幅并集 | 全部一致；count 合计 102 |
| Section | 20 段：title/short/family/family_label/voltage/order/path/desc/count/sample/circuits/with_breaker 逐项 | 全部一致；circuits 与 rows.group 同序同集合 |
| PowerDomain | 5 域：按 bus 的 circuits 清单、count、order、evidence | 全部一致（12/35/42/6/7） |
| Breaker | 91 个由 rows.breaker 重建：circuits、ratings（逐回路 rating_a / basis / display）、rated_current_values、rated_current_a、breaker_basis、shared、evidence、confidence | 全部一致 |
| Contactor | 84 个由 contactor 拆分重建：circuits、circuit_count、shared、evidence、confidence | 全部一致 |
| CableSpec | 12 个由 rows.cable 重建：spec、circuits、count、qualifier；1X25 的 qualifier=CEFR/SA | 全部一致 |
| Subcode | 7 个：label、parent_circuit、parent_code、parent_name、display、note、evidence | 全部一致（含 P-23A / P-24A/B/C 错位照图） |
| ReviewItem | 13 条：status、title、detail、screens、evidence；node.name=title；code 由 id 生成 | 全部一致；0 open |
| ChangeRecord | 137 条：seq、code、field、label、old、new、evidence=[该回路 screen]、confidence、name | 全部一致 |
| 03 主设备 16 行 | 7 个保护类 breaker 的 main_seq/category/spec/function/note/sheets、KM42/KM43 的 main_*、7 个 Equipment 的 seq/category/identifier/spec/function/note/sheets、4 个 MainBus 的 seq/name/voltage/source/scope/note/sheets | 逐字段全部一致；16/16 行有承接节点 |
| 证据完整性 | 505 节点、1425 边 evidence 非空且均 ∈ S01–S15；15 图幅全被引用；端点的 evidence 与边 evidence 相符（整理层取并集） | 0 无证据节点 / 边，0 非法编号 |
| 图结构 | 以 Drawing 为起点有向可达 505/505；无向弱连通分量 1（505）；无孤立节点；UPSTREAM_OF 无环 | 通过 |
| 源哈希 | 实算 v4_circuits.json / v4_diff.json / 正式表 sha256 与 kg_stats.source_hashes | 3/3 一致 |
| 多视图副本 | knowledge_graph_V4.1/data 的 nodes/edges/csv/graph/triples/stats/supplement/cypher 与 kg 目录逐文件 sha256；kg_viewer_data.nodes/edges 与 JSONL 结构相等 | 全部一致 |

注：最初的格式性差异（14 张图幅 also_confirms 由源缺省 null 规范化为 []；ReviewItem.code 由 id 生成；ADDRESSES_CIRCUIT 的 confidence 统一记 high）经复核均属派生表示规则，不是数据不一致；已在第 8.2 节说明影响。

**13:29 lead 重建后的复跑**：以最新文件重跑 audit_core / fields / edges / reach / main-device / supplement / diff 脚本；除既知派生表示外 0 失败。结构仍 505 节点 / 1425 边、单连通分量、505 有向可达；节点 confidence 未变（high 473 / medium 32）；边 confidence 为 high 1376 / medium 49（较初轮 +2：AUX 的两条推定边，其余 47 条 medium 为 source-mediated 属性边等）；EVIDENCED_BY 163 条全部带 evidence_role（primary 102、also_confirms 4、main_bus 16、equipment 15、review 26，缺失 0）；`kg_schema.evidence_model` 新增 evidence_role 与 scope 说明。

## 5. 重点断言与重复 / 空值核验

- **QF83 / K40 重号**：仅 1 个 `breaker:QF83` 节点、`contactor:K40` 节点；`circuits=[P-44,P-77]`、shared=true。QF83.ratings 明确保留两条：P-44 → 20A、P-77 → 10A；`rated_current_values=[10,20]`、`rated_current_a=null`（不强行合成单一整定）；两条 PROTECTED_BY 与两条 USES_CONTACTOR 均指向该共享节点。P-44 confidence=medium、P-77=high。Q-02 confirmed。图中 S13 目视：QF83 10A→K40→P-77；QF83 20A→K40→P-44。✅
- **KM36 重号**：`contactor:KM36` circuits=[P-32,P-33]、shared=true、note 指 Q-03；两条 USES_CONTACTOR 均指向同一节点；无错误合并为单回路。S06 目视两列 KM36。✅
- **P-105 → QFC**：rows.P-105 的 breaker=QFC、rating_a=null、breaker_basis=inferred、confidence=medium；这是全图唯一 inferred 保护边（其余 91 条 direct）；QFC 节点继承 medium；`QFC.rated_current_a=null`、`rated_current_values=[]`；`main_spec="NSX50N（50A 框架）"` 仅作型号，未回填 50A 为整定。S02 中 P-105 3X25 出图，S03 顶端 QFC NSX50N。✅
- **QFA / QFB / QFC 不填框架值**：三节点 `rating_a=null`、`rated_current_a=null`、`rated_current_values=[]`；QFA/QFB main_spec 为「NSX100N（100A 框架）」，QFC 为「NSX50N（50A 框架）」，说明字段明确「图面仅印型号」；与 Q-10 一致。✅
- **P-107 → QF38 10A**：评分 high，contactor=null，rating_a=10、cable 2X1.5、phase AC、S05、group AC220-MAIN；与 S05 目视一致（QF38 10A→P-107 2X1.5→UPS 电源模块；QF37 4A 是备用 SP-02）。Q-06 亦确认。✅
- **P-108 / P-109（BAT-LINK）**：均为 feeder、cable=2(1X25)、breaker=null（无 PROTECTED_BY）、rating_a：P-108 null、P-109=100（图上无编号 100A 保护元件，不是断路器；breaker 仍 null，100A 作为 Equipment:protection-100A），bus=DC24、state=常规、S08、group=BAT-LINK。evidence 未把 100A 元件误记为 QF。S08 目视 100A、50A 二极管及 P-108/P-109 2(1X25)。✅
- **P-85–P-91**：7 条皆为 kind=battery、bus=BATTERY、state=应急、cable=1X25、cable_extra=CEFR/SA、cable_display=1X25 CEFR/SA、breaker=null、contactor=null、power=null、rating_a=null、phase_label=null、S07、group=BAT。CableSpec 1X25.count=7 且 qualifier=CEFR/SA；无 QF 边、无接触器边。S07 目视 2 排×3 列共 6 只电池符号；上排 P-85/P-86、下排 P-90/P-91、三列 P-87/P-88/P-89 的 locator 与 Q-07 一致；极性/容量未标，未编造。✅
- **P-103**：AC380-OUT 组、S15、kind=feeder、cable=3X16、breaker=QF2、rating_a=40、contactor=KM42 / KM43（拆成两条 USES_CONTACTOR）、power=null、name=外接插座、confidence=high、bus=AC380V。S15 目视 QF2 40A → KM42/KM43 → P-103 3X16 → 插座符号；S15.also_confirms 的 4 条 EVIDENCED_BY 指向 P-30–P-33。Q-01 指 P-102/P-103。✅
- **FA-10**：kind=aux、bus=AC380V、cable=2X1.5、breaker=null、rating_a=null、contactor=null、power=null、phase=null、screen=S01、group=AUX、confidence=medium。S01 目视 FA-10 2X1.5 自仪器舱边界引出，文字「自施放报警箱 FA-A（仪器舱）」「风、油机遥切信号」；引用 Q-08。✅
- **SP-01–SP-04**：4 条均 kind=spare、cable=null、cable_display=—、state=备用；无 USES_CABLE_SPEC、无 CableSpec 节点、未造「未标」电缆规格；无 P 码（自编 ID 保留 original_id）。SP-01 AC380V 4kW QF4 10A/KM2；SP-02 AC220V power=null、BC、QF37 4A/KM33；SP-03 DC24 200W、QF87 10A/K44；SP-04 DC24 200W、QF86 32A/K43（32A 照图，不是误填）。✅
- **P-14**：AC、AHP24、2300W、2X2.5、QF20 16A、KM16、AC220V、S04、high；其 2X2.5 为 CableSpec 17 条之一，无错配。S04 目视一致。✅
- **次段子码**：P-24→P-23A（S04）；P-25→P-24A/P-24B/P-24C（S05）；P-26→P-25A、P-27→P-26A、P-28→P-28A（S05）；7 个子码节点父指针、display、evidence 正确，5 条 HAS_SUBCODE 完整；未按直觉改号。Q-04 确认。✅
- **无 QF 的 10 条**：P-85–P-91（7）、P-108、P-109、FA-10；对照 `PROTECTED_BY` 期望集合后无缺边、无多边。其余 92 条各恰 1 条 PROTECTED_BY。✅

## 6. 阅读层关系审计（18 + 20 + 21 + 7 + 51 + 137）

`v4_supplement.json` 的 18 upstream / 20 section-bus / 21 section-equipment / 7 circuit-equipment 与图中相同关系的 from / to / basis 三元组**逐条一致**（0 差异）；51 条 ADDRESSES_CIRCUIT 与 review_circuit_links 一致（补齐 `circuit:` 前缀后）。basis 与 groups[].path/desc、03 主设备表核对如下。

### 6.1 UPSTREAM_OF（18，DAG 无环）

- AC380-IN → AC380-MAIN / AC380-OUT（P-100–102 汇入主母线；P-103 取自 P-102 上游分支）——groups path/desc 直述。✅
- AC380-MAIN → P-TM / AUX、P-TM → AC220-MAIN——path 直述。AUX→AC380V-MAIN 的归属已按 R-1 处置：UPSTREAM_OF v4e1121 与 CONNECTS_BUS v4e1138 为 medium，role=「引自（推定）」，basis 明文标注 03 scope 未列 FA-10、S01 自仪器舱边界引出。
- AC380-MAIN → DC24-G01…G09（9 条）与 BAT-LINK——经「P-106 → 下部 AC380V → 变换器」的两跳供电段级联系；group path 只写「下部 AC380V」，P-106 行和 03 母线 2 明确 P-106 接下部 AC380V 母线。作为整理层合理，但 basis 中的 P-106 属补链，不是逐字 path；建议在 UI 中显示「整理层/推定」而非直读事实。
- DC24-G02 → DC12-G01；DC24-G09 → DC12-G02 / DC12-G03——两处 group path 直述「DC24-G02 → …」「DC24-G09 → …」。✅
- 覆盖检查：19 个段为端点，18 条边；无环，从 18 条预期链接集合逐条一致。未发现相反方向或跳级错误。

### 6.2 CONNECTS_BUS（20）与 USES_EQUIPMENT（21）

- CONNECTS_BUS：AC380-IN→AC380V-MAIN；AC380-MAIN→AC380V-MAIN；AUX→AC380V-MAIN（role=「引自（推定）」、confidence=medium）；P-TM→AC380V-MAIN 与 →AC220V-MAIN；AC220-MAIN→AC220V-MAIN；DC24-G01…G09→AC380V-LOWER；BAT-LINK→AC380V-LOWER 与 →BAT-RAIL；DC24-G01/G02/G03→BAT-RAIL（经 50A 二极管）；每条有 role 与 basis，共 20 条。核对 basis/role 与 group path/desc 一致；DC24-G01–G03 的「经 50A 二极管接」、BAT-LINK 的「经 100A 接」在 desc 中直述。整理层 evidence 为端点图集并集，已由 schema evidence_model.scope 明示。
- USES_EQUIPMENT：P-TM→变压器（1）；DC24-G01…G09→AC380→DC24 变换器（9，03 把 ×10 台按供电段归并成 1 个 Equipment 节点，属声明的聚合）；DC24-G01–03→50A 二极管（3）；DC12-G01–03→DC24→DC12 变换器（3）；BAT→电池组（1）；BAT-LINK→AC380→DC24 变换器 / 电池组 / 100A 保护元件 / 50A 二极管（4） = 21。所有 basis 可在 group desc 或 03 找到依据。
- 说明：Equipment「AC380→DC24 变换器 ×10」是**聚合节点**（不是 10 个独立设备节点）；因此 G01–G09 与 BAT-LINK 共 10 个段指向同一节点。这与 03「原图无设备位号，按供电段归并」一致；若下游把节点当单台设备需注意，属建模口径。

### 6.3 CONNECTS_EQUIPMENT（7）

P-104→P-TM（一次侧）、P-105→P-TM（二次侧）、P-107→UPS、P-108→AC380→DC24 变换器、P-108→电池组、P-109→电池组、P-109→100A 保护元件。basis 与 P-TM / P-107 / P-108 / P-109 行及 BAT-LINK desc、03 序号 6/9/13 相符；P-105 的边沿用 medium confidence。✅

### 6.4 ADDRESSES_CIRCUIT（51）与 Q-12 专项

| 复核 | 映射回路 | 条数 | 依据（复核正文） |
|---|---|---:|---|
| Q-01 | P-103, P-102 | 2 | 正文点名 P-103、P-102 |
| Q-02 | P-44, P-77 | 2 | 正文点名 QF83/K40 重号 |
| Q-03 | P-32, P-33 | 2 | 正文点名 KM36 重号 |
| Q-04 | P-24, P-25, P-26, P-27, P-28 | 5 | 正文列 P-24→P-23A 等 5 个父回路（P-23A 为子码，不映射到 P-23） |
| Q-05 | P-106 | 1 | 正文点名 P-106 |
| Q-06 | P-107 | 1 | 「UPS 左侧 QF38 10A」→ 唯一 UPS 回路 P-107（正文未写码，依 Q-06 与 P-107/UPS 记录） |
| Q-07 | P-85…P-91 | 7 | 正文列 P-85–P-91 |
| Q-08 | FA-10 | 1 | 正文点名 FA-10 |
| Q-09 | — | 0 | QF47 跳号，无对应回路（全表无 QF47） |
| Q-10 | P-100, P-101, P-105 | 3 | 正文点名 QFA/QFB/QFC；对应 P-100/P-101/P-105（依 03 与行 breaker） |
| Q-11 | P-40, P-56, P-49, P-63, P-80, P-44, P-72, P-22 | 8 | 正文括号内逐一点名 |
| Q-12 | 16 条（见下） | 16 | 规则：screens S01/S02/S06 中 phase_label=null |
| Q-13 | P-100, P-101, P-102 | 3 | 「机舱进线」= 三条 P-100–102 |
| 合计 |  | **51** |  |

**Q-12 专项核对通过**：`review:Q-12` 的 16 条 ADDRESSES_CIRCUIT 恰好等于 {FA-10, P-1, P-100, P-101, P-102, P-104, P-105, P-106, P-2, P-3, P-30, P-31, P-32, P-33, P-4, SP-01}；即 S01/S02/S06 三张图幅的全部 phase_label=null 回路（16/16）；这三张图幅中没有 phase_label 非空回路；其余图幅另有 56 条 null 相别未纳入 Q-12（符合只取 Q-12.screens=[S01,S02,S06] 的既定口径）。Q-12 节点 screens=[S01,S02,S06]、evidence 一致。✅

### 6.5 ChangeRecord（137）与旧 L2 台账复算

- 用旧 L2 台账 97 条与 v4 的 102 条重新计算：旧 97 全部匹配，only_old=[]，only_new=FA-10、SP-01..04。对 old→new 字段（name←load_name、power、cable←cable_spec、breaker、rating_a←rated_current_a、contactor←terminal）做数值归一后，**恰好复现 137 条差异（码、字段、old、new 全同）**：name 24 / power 41 / breaker 12 / rating_a 10 / contactor 50 / cable 0；old null→非空的填充为 power 41 / breaker 10 / rating_a 8 / contactor 24。137 条 new 等于 v4 对应字段当前值，137 条 ON_CIRCUIT 的 target = 变更码对应回路，evidence 取该回路 screen。✅
- **口径提醒**：旧 L2 的 rated_current_a 是字符串（如 "2"），v4 的 rating_a 是整数；若直接 JSON 比较会出现 76 条「2 vs 2」伪变更 + 10 条真变更（共 86 条）。数值归一后只剩已记录的 10 条；这说明 v4_diff 的 137 是正确的。137 只覆盖 6 个字段，**不包含 confidence**（旧 medium 39 → 新 medium 10）等元数据变化，README 中「逐字段差异」应理解为这 6 个业务字段。

## 7. 抽查表（回路 → 断言 → 源依据 → 结果）

说明：以下每行都已由第 4 节的全量脚本再次覆盖；「结果」= 节点属性与源行逐字段相等、相关边集合与源字段一致、且（标注的）截图目视无矛盾。B=breaker，C=contactor。

| # | 回路 | 图谱断言（摘） | 源依据 | 结果 |
|---:|---|---|---|---|
| 1 | P-100 | feeder；AC380V；3X16；QFA；rating=null；无 C；high；S01 | rows.P-100；S01；Q-10；03 序号1 | ✅ |
| 2 | P-101 | feeder；3X16；QFB；rating=null；S02 | rows.P-101；S02；Q-10 | ✅ |
| 3 | P-102 | feeder；3X16；QF1 50A（rating=50）；S02 | rows.P-102；S02 | ✅ |
| 4 | P-14 | AC；AHP24；2300W；2X2.5；QF20 16A；KM16；AC220V；S04 | rows.P-14；S04 目视 | ✅ |
| 5 | P-24 | BC；48W；2X1；QF31 2A；KM27；subcode P-23A；S04 | rows.P-24；S04；Q-04 | ✅ |
| 6 | P-25 | AC；96W；2X1；QF32 2A；KM28；subcode P-24A/B/C；S05 | rows.P-25；S05；Q-04 | ✅ |
| 7 | P-26 | AB；48W；2X1；QF33 2A；KM29；subcode P-25A；S05 | rows.P-26；S05；Q-04 | ✅ |
| 8 | P-27 | BC；48W；2X1；QF34 2A；KM30；subcode P-26A；S05 | rows.P-27；S05；Q-04 | ✅ |
| 9 | P-28 | AB；1000W；2X1；QF36 6A；KM32；subcode P-28A；S05 | rows.P-28；S05；Q-04 | ✅ |
| 10 | P-44 | DC24；250W；2X2.5；QF83 20A；K40；phase=null；medium；S13 | rows.P-44；S13；Q-02 | ✅ |
| 11 | P-77 | DC24；50W；2X1.5；QF83 10A；K40；phase=null；high；S13 | rows.P-77；S13；Q-02 | ✅ |
| 12 | P-32 | AC220V；50W；2X1；QF41 2A；KM36；phase=null；S06 | rows.P-32；S06；Q-03 | ✅ |
| 13 | P-33 | AC220V；50W；2X1；QF42 2A；KM36；phase=null；S06 | rows.P-33；S06；Q-03 | ✅ |
| 14 | P-105 | AC220V；3X25；QFC；rating=null；inferred；medium；S02 | rows.P-105；S02；S03 QFC；Q-10 | ✅ |
| 15 | P-107 | AC；2X1.5；QF38 10A；无 C；UPS；S05 | rows.P-107；S05；Q-06 | ✅ |
| 16 | P-108 | DC24；2(1X25)；无 QF；无 C；S08；BAT-LINK | rows.P-108；S08 目视 | ✅ |
| 17 | P-109 | DC24；2(1X25)；breaker=null；rating_a=100（100A 保护元件）；S08 | rows.P-109；S08；03 序号9 | ✅ |
| 18 | P-85 | battery；BATTERY；应急；1X25 CEFR/SA；无 QF；S07 | rows.P-85；S07；Q-07 | ✅ |
| 19 | P-86 | battery；同 P-85；上排右横连 | rows.P-86；S07；Q-07 | ✅ |
| 20 | P-87 | battery；同 P-85；左列上下串接 | rows.P-87；S07；Q-07 | ✅ |
| 21 | P-88 | battery；同 P-85；中列上下串接 | rows.P-88；S07；Q-07 | ✅ |
| 22 | P-89 | battery；同 P-85；右列上下串接 | rows.P-89；S07；Q-07 | ✅ |
| 23 | P-90 | battery；同 P-85；下排左横连 | rows.P-90；S07；Q-07 | ✅ |
| 24 | P-91 | battery；同 P-85；下排右横连 | rows.P-91；S07；Q-07 | ✅ |
| 25 | P-103 | AC380V；3X16；QF2 40A；KM42 / KM43；S15；AC380-OUT；外接插座 | rows.P-103；S15；Q-01 | ✅ |
| 26 | FA-10 | aux；AC380V；2X1.5；无 QF；无 C；S01；medium；AUX | rows.FA-10；S01；Q-08 | ✅ |
| 27 | SP-01 | spare；AC380V；4kW；QF4 10A；KM2；cable=null；S01 | rows.SP-01；S01 | ✅ |
| 28 | SP-02 | spare；AC220V；power=null；BC；QF37 4A；KM33；cable=null；S05 | rows.SP-02；S05 | ✅ |
| 29 | SP-03 | spare；DC24；200W；QF87 10A；K44；cable=null；S12 | rows.SP-03；S12 目视 | ✅ |
| 30 | SP-04 | spare；DC24；200W；QF86 32A；K43；cable=null；S13 | rows.SP-04；S13 目视 | ✅ |
| 31 | P-104 | QF8 32A；3X10；无 C；P-TM 一次；S02 | rows.P-104；S02；03 序号7 | ✅ |
| 32 | P-106 | QF5 10A；2X16；AC380V；medium；S01 | rows.P-106；S01；Q-05 | ✅ |
| 33 | P-30 | AC220V；QF39 2A；KM34；50W；2X1；S06 | rows.P-30；S06；S15 also_confirms | ✅ |
| 34 | P-31 | AC220V；QF40 2A；KM35；30W；2X1；S06 | rows.P-31；S06；S15 also_confirms | ✅ |

另：P-1–P-4 在新版补齐保护（QF3 32A/KM1、QF6 16A/KM3、QF7 50A/KM4、QF43 6A/KM37），与 rows 和 diff 的 breaker/rating/contactor 变更一致；P-104/P-107 的旧错列已在 diff 记录（旧 P-104→QF43 6A/KM37、旧 P-107→QF37 4A），新值正确。

## 8. 发现：错误、保留项、口径与建议

### 8.1 数据错误

**未发现数据错误。** 未发现错配、遗漏、编造、对 null 的自动补全、重号误合并、错误整定值回填、无证据节点或边断链。

### 8.2 初轮保留项与 lead 处置（4/4 已关闭，复测通过）

初轮提出 R-1～R-4；lead 于 13:29 重建（kg_edges.jsonl 338,979 B、kg_schema.json 14,664 B、v4_supplement.json 21,987 B、kg_viewer_data.json 708,819 B）并处置。本审计对重建后的最新文件逐项复测：

- **R-1｜AUX 的主母线归属是阅读层推定（已关闭）。** 初轮问题：依据只有 groups.AUX.path「AC380V 母线 → FA-10 2X1.5」与 Q-08「FA-10 接 AC380V」；03 主母线 AC380V-MAIN 的所属范围未列 FA-10，S01 中 FA-10 线自仪器舱边界引出，原 UPSTREAM_OF AC380-MAIN→AUX 与 CONNECTS_BUS AUX→AC380V-MAIN 却标 high。**处置与复核：** 两条边 confidence 均改为 medium；CONNECTS_BUS.role 改为「引自（推定）」；两条 basis 均写明「03 主母线 scope 未列 FA-10，S01 中 FA-10 自仪器舱边界引出」；ON_VOLTAGE_DOMAIN（FA-10→AC380V）仍为源 bus 直读、不变。复测：UPSTREAM_OF 18 / CONNECTS_BUS 20 未变；v4e1121、v4e1138 的 confidence/role/basis 与 supplement 一致；UPSTREAM_OF 仍无环。已关闭。
- **R-2｜证据粒度与 evidence_role 一致性（已关闭）。** 初轮问题：USES_EQUIPMENT 21 条与 UPSTREAM_OF 部分边取端点 evidence 并集；EVIDENCED_BY 163 条中 57 条（MainBus 16 / Equipment 15 / ReviewItem 26）缺 evidence_role。**处置与复核：** 最新 163/163 条有 evidence_role：primary 102、also_confirms 4、main_bus 16、equipment 15、review 26，缺失 0；kg_schema.evidence_model.scope 明示「整理层 evidence = 相关端点图幅并集，不是最小充分证据；Circuit 的 evidence 才是精确的 row.screen=[Sxx]」。已关闭。
- **R-3｜137 条差异的范围与类型（已关闭）。** 初轮问题：137 只覆盖 name/power/cable/breaker/rating_a/contactor 六字段、不含 confidence（旧 58 high/39 medium → 新 92 high/10 medium）；旧 rated_current_a 为字符串、新 rating_a 为整数（直接 JSON 比较会多出 76 条伪差异）。**处置与复核：** README 与 kg_schema.notes 已补「137=6 业务字段、不含 confidence；旧 rating 需数值归一」；KG 的 ChangeRecord/ON_CIRCUIT 仍 137/137 且逐项与 v4_diff 相等；137 与旧 L2 数值归一后的复算仍完全一致。已关闭。
- **R-4｜03 的 FA-10 记录没有独立实体节点（已关闭，保留设计）。** 16/16 主设备行有承接：7 保护类→breaker、KM42/KM43→contactor、7→Equipment、FA-10→circuit:FA-10；03 row 16 的 category/spec/function/note 未原文落到独立 device 节点，而分散在 Circuit FA-10 的名称/电缆/母线字段。**处置与复核：** README 与 kg_schema.notes 已写明 FA-10 由同名 circuit:FA-10 承接及 03 的 16 行构成；重建后仍 16/16 有归属。已关闭。

### 8.3 其他口径 / 风险 / 建议

- **阅读层不是事实层**：UPSTREAM_OF / CONNECTS_BUS / USES_EQUIPMENT / CONNECTS_EQUIPMENT / ADDRESSES_CIRCUIT / ChangeRecord 是整理层，basis 与 supplement 已留痕；建议 UI 明确标注「整理层」，尤其不要把 AC380-MAIN→DC24-* 的两跳链接当作逐字 path。
- **Equipment 聚合**：AC380→DC24 变换器 ×10 被建模为一个 Equipment 节点并由 G01–G09 与 BAT-LINK 共 10 段指向；03 原文即「按供电段归并」，可接受，但若需单台设备拓扑应再拆分。
- **证据文件完整性**：15 张图幅 PNG 实际 sha256 与源 screens[].sha256 一致；`reports/全电路知识图谱_V4.1/screens` 与 `thumbs` 的 15+15 个文件 sha256 与源目录逐一相同（已复核）；viewer data 副本 11 个文件与重建后 kg 目录 sha256 相同。
- **Q-12 的机械规则**：16 条完全等于 S01/S02/S06 的 null phase；补充说明 `v4_supplement.review_link_note` 有记录，未见把其它 56 条 null 相别误挂到 Q-12。
- **已采纳的处置**：lead 已把 AUX 的 2 条阅读层边改为 medium / 「引自（推定）」、补齐 163 条 evidence_role、在 schema 与 README 明确 evidence 并集口径、137 的六字段范围与 FA-10 承接；13:29 重建后验证仍 100/100（本审计另以独立脚本复跑，不以该报告为据）。

## 9. 界面审计（Playwright + Chrome，1440×900）

### 9.1 结论、被测版本与方法

**结论：PASS（以 13:42:16 最新版为准）；未发现未闭合的界面缺陷。**

| 项 | 值 |
|---|---|
| 被测文件 | reports/全电路知识图谱_V4.1/index.html |
| 审计版本 | 943,180 B；mtime 2026-12-26 13:42:16（本地）；sha256 443fcca14a60884536cc7e73b176b9a26595ae79e470f12edf1729a9d8c7d488（13:40:12 修复版为 943,064 B / 2124d886…；13:42:16 末次小改后 9.2–9.10 全套测试已重跑，结果一致） |
| 浏览器/工具 | Chrome（C:/Program Files/Google/Chrome/Application/chrome.exe）+ playwright-core，headless，file://，真实 mouse / keyboard 事件 |
| 视口 | 1440×900（未做移动端响应式测试，不在本次范围） |
| 内嵌数据 | window.__KG_VIEWER__.data.nodes=505、edges=1425；AUX 两条边 confidence=medium、role=引自（推定）；EVIDENCED_BY 163 条 evidence_role 齐全（primary 102 / also_confirms 4 / main_bus 16 / equipment 15 / review 26，缺 0）；内嵌 payload 与 13:29 重建后的 KG 一致（最新） |
| 证据 | 6 个标签各 1 张 1440×900 截图 + 全页 overview/ledger + 台账抽屉 + 灯箱；截图存于 C:/Users/Administrator/AppData/Local/Temp/kg_audit/（final_overview.png、final_supply.png、final_workbench.png、final_ledger.png、final_review.png、final_ontology.png 等），报告只读复核。 |

说明：13:37:56 的 941,793 B 首版存在 1 项 P0 交互缺陷（见 9.9）。13:40:12 修复版落盘后首次全量复测；builder 13:42:16 又作末次小改，本审计随即对最新版重跑 9.2–9.10 全部测试（数值与 13:40:12 版一致）。本结论绑定 sha256 443fcca1…；之后若 index.html 再变，需按新 hash 复核。

### 9.2 控制台、网络与错误

- 多次独立运行（标签、检索、台账、复核、本体、灯箱、抽屉、CSV、拖拽全流程）累计：**console error = 0，console warning = 0，pageerror = 0，requestfailed = 0，HTTP/文件响应 ≥400 = 0**。
- 全流程请求共 16 个（都是 file: 本地文件）：index.html + 13 个缩略图 + 2 张原图（S04/S05）；**非 file 的外部网络请求 = 0**。
- window.__KG_VIEWER__.validation 显示 PASS 100/100；meta.counts = 505 / 1425 / 102 / 20 / 7 / 15 / 91 / 84 / 12 / 7 / 13 / 0 / 137。本审计不以此替代数据层独立重算，仅核对界面所载数据与最新 KG 一致。

### 9.3 六标签、总览入口与供电段→子图

| 测试 | 观测结果 |
|---|---|
| 六个 .tabs button[data-tab] 依次点击 | 总览→总览、供电图谱→供电图谱、图谱工作台→图谱工作台、回路台账 102→回路台账、复核与变更 13→复核与变更、本体与数据 505→本体与数据；#view-<tab>.active 与 document.title 每次同步切换，无残留上一 view |
| 总览「进入图谱工作台 →」 | data-go-tab=workbench；active=图谱工作台，#/workbench |
| 总览「查看供电层级 →」 | active=供电图谱，#/supply |
| 总览「查看旧版字段差异 →」 | active=复核与变更，#/review?tab=diff；自动停到「旧版字段差异」子页，#diffCount=显示 137 / 137 条 |
| 总览「查看本体分层 →」 | active=本体与数据，#/ontology |
| 顶部「聚焦检索 Ctrl K」按钮 / Ctrl+K | 均打开检索遮罩（#smInput 可见），Esc 可关闭 |
| 供电图谱点击 AC220-MAIN 的真实 .sm-node（data-section=AC220-MAIN） | 进入图谱工作台，#/workbench?p=section%3AAC220-MAIN；preset=「AC220-MAIN · AC220V 母线」；对应子图 120 节点 / 222 边（另用 bus-link 同路由复测一致） |
| 供电图谱点击 DC24-G01 的 bus-link / 段入口 | preset=「DC24-G01 · DC24 · 供电段 G01」；29 节点 / 46 边 |
| 供电图谱 DOM | #supplyRoot .sm-node=20、.sm-edge=18（与 20 段 / 18 UPSTREAM_OF 一致） |
| 供电族聚焦按钮（data-family-toggle） | 7 个按钮存在、#supplyRoot 有聚焦条；未见控制台异常 |

### 9.4 检索（全局、工作台、台账三种入口）

**全局检索（Ctrl+K / 顶部按钮）** 的命中数、首条及关键内容：

| 查询 | 命中节点 | 首条 / 关键命中 | 结论 |
|---|---:|---|---|
| P-14 | 10 | 回路 P-14 · 整体式空调机组AHP24（2300W / QF20 16A / S04）；并含 #0006 名称、#0095 接触器变更 | 可用 |
| QF83 | 6 | 断路器 QF83「重号 · P-44 20A / P-77 10A」；Q-02；P-44；P-77；DC24-G07；K40 | 可用，重号双整定显示正确 |
| P-67 | 9 | 回路 P-67 · 风速风向仪（DC24-G05 / QF72 10A / 10W / S11）；#0050 功率、#0128 接触器变更 | 可用 |
| 2X1.5 | 30 | CableSpec 2X1.5（28 条回路）；FA-10、P-107 等回路 | 可用 |

- 在全局遮罩对 2X1.5 按 Enter：遮罩关闭，进入 #/workbench?p=node%3Acable%3A2X1.5&n=cable%3A2X1.5，active=图谱工作台。
- **工作台 #wbSearch**：P-14→8 条、QF83→6 条、P-67→8 条、2X1.5→8 条（列表最多展示前 8 条；全局检索可看全部，非缺陷）；首条分别为 circuit:P-14、breaker:QF83、circuit:P-67、cable:2X1.5。P-14 按 Enter → selectedId=circuit:P-14，preset=「P-14 · 整体式空调机组AHP24」，11 节点 / 12 边。
- **台账 #lgSearch**：P-14→2 条（P-14、P-34；P-34 的备注含「P-14」属全字段检索，符合界面说明）；QF83→2 条（P-44、P-77）；2X1.5→28 条；P-67→1 条。
- 空结果状态（如 DC24-G07 + 搜索 P-14）正确显示「未检索到符合条件的回路」，#ledgerEmpty 可见；重置后恢复 102 条。

### 9.5 工作台详情、邻居跳转、图边/拖动与图证

以 search→Enter 选中 P-14 后（wb.selectedId=circuit:P-14，#wbInspector）：显示回路 P-14、整体式空调机组AHP24、high、完整链路（AC220-MAIN→AC220V→QF20 16A→KM16→2X2.5→2300W）、24 字段原文、2 条变更（#0006/#0095）、1 条图证 S04、入 4 / 出 5 条关系及来源 v4_circuits.json#rows。

| 测试 | 观测结果 |
|---|---|
| 真实鼠标点击图谱节点 QF20（.wg-node[data-node-id="breaker:QF20"] .n-box） | click target=rect.n-box；wb.selectedId 由 circuit:P-14 → breaker:QF20；inspector 显示「断路器 Breaker · QF20 · 1 条回路」及 QF20 16A / direct / 整体式空调机组AHP24 等 |
| inspector 邻居跳转 | 点 data-node-go="breaker:QF20" → selectedId=breaker:QF20；再点 data-node-go="circuit:P-14" → circuit:P-14 |
| 真实鼠标点击边 v4e0727 | wb.selectedEdge=v4e0727；inspector 显示「关系边 EDGE · 含回路 … PROTECTED_BY」，并显示关系层/置信度/图证；另点 v4e0539 也正确选中 |
| 真实鼠标双击 QF20 | wb.selectedId=breaker:QF20，双击聚焦生效 |
| 拖拽平移 | 空白点 (318,205) 拖动 +60/+30：view.tx 405.31→465.31、ty 282.35→312.35；selectedId 仍为 circuit:P-14（不丢选中） |
| 点空白 | 在空白处点击：wb.selectedId=null，inspector 回到「节点/边详情」引导 |
| 图证查看（inspector） | 点 data-lightbox="S04" → #lightbox.open，img src=screens/S04.png，naturalWidth=1249 / naturalHeight=1010 / complete=true；Esc 后 .lightbox.open=0 |
| 图证翻页/图幅链接 | 灯箱内显示 S04 4/15 图幅、本幅 15 条回路、图幅说明，提供上一幅/下一幅/新窗口（DOM 存在）；测完切换回页面无 console 错误 |
| 全图 preset | #wbPresetFull → #wbStats=「505 节点 · 1425 边」，#wbSvg .wg-node=505 |

### 9.6 回路台账：筛选、详情抽屉、CSV、卡片与灯箱

- 初始：#lgCount=显示 102 / 102 条，#lgTbody tr=102；表头列：编号/负载名称/供电段/母线/断路器·额定/接触器/电缆/状态/图证。
- 单选筛选实测：供电段 AC380-IN→3；母线 AC220V→35；类别 load→80；状态 应急→9；QF 无→10；供电段 DC24-G07→4。组合 DC24-G07 + 搜索 QF83→2 条（P-44 20A 重号 / P-77 10A 重号）；组合 DC24-G07 + P-14→0 且空状态可见；重置→102。
- 点 P-14 行打开 #ledgerDrawer：1174 字详情（与 Inspector 同源），包含 P-14 完整链路、24 字段、locator、备注、2 条变更、S04 图证、入 4/出 5 边；#drawerScrim 同时出现，body 锁定；× / 遮罩 / Esc 可关闭。抽屉「在图谱工作台打开 →」→ active=图谱工作台、selectedId=circuit:P-14、抽屉关闭。
- 视图切换：点「卡片」→ #lgCardsWrap 可见、表格隐藏，卡片 [data-ledger-row] 计数=102；切回「表格」正常。
- **CSV 导出**：筛选 P-14 后点「导出当前筛选 CSV ↓」下载 WRT05-026-03_回路台账_筛选_2条.csv（942 B，3 行 = 表头 + P-14/P-34；含 19 列、BOM，内容与源行一致）；重置后导出 34,217 B / 103 行（表头 + 102 条），与 102 条全量一致。
- 台账缩略图（P-14 的 .thumb-btn[data-lightbox=S04]）→ #lightbox.open，screens/S04.png 1249×1010 加载；Esc 关闭。台账表格容器 #lgTableWrap scrollWidth=clientWidth=1382，无横向滚动条/裁切。

### 9.7 复核与变更（13 + 8 + 137）

| 测试 | 观测结果 |
|---|---|
| 复核记录默认 | #rvItems > *=13，#rvCount=显示 13 / 13 条；13 张卡片含标题/状态/正文/图幅/回路 chips/“在图谱中查看” |
| 复核搜索 QF83 | 显示 1 / 13 条（Q-02，含 P-44/P-77/S13） |
| 状态筛选 | 按原图 5、已确认 4、已解决 1、按图复核 1、按图 1、无需补全 1（合计 13）；全部恢复 13 |
| 关键变更 | .notable-card=8（与 notableChanges=8 一致，含 P-104/P-107 列错位纠正、P-103 补录、子码等） |
| 旧版字段差异 | #diffTbody tr=137，#diffCount=显示 137 / 137 条；字段筛选 power 41、name 24、breaker 12、rating_a 10、contactor 50、cable 0；全部/重置恢复 137 |
| 差异检索 | P-14→2 条；P-103→4 条；QF83→0 条（与 v4_diff.changes 内无 QF83 一致；tbody 仅有 1 行「未检索到符合条件的差异记录。」空态，不是漏渲染）；cable 字段→0 且同样空态 |
| 复核→图谱 | Q-01「在图谱中查看 →」→ active=图谱工作台，selectedId=review:Q-01，inspector 显示复核正文；复核项的 data-lightbox=S15 → 灯箱 open，screens/S15.png 2259×971 加载 |

### 9.8 本体与数据链接

- 本体页 #view-ontology 文本含「14 类节点」「27 类关系」「100 / 100 PASS」；schema.node_types 14 类、relation_types 27 类与数据层一致。
- 该页 a[href^="data/"] 共 15 个，逐个用 fs 验证**全部存在**（kg_schema.json、kg_validation_report.md、README.md、kg_edges.csv/jsonl、kg_graph.json、kg_nodes.csv/jsonl、kg_stats.json、kg_triples.tsv、kg_validation.json、neo4j_import.cypher、v4_supplement.json，其中 schema 与 validation report 各出现两次）。
- 点击「打开 kg_schema.json ↗」在新页打开 data/kg_schema.json，正文为 {"name": "WRT05-026-03 全电路知识图谱 V4.1 详细版", "ontology_version": "kg_v4_1_detail_v1.0"…}，可正常读取；无 console 错误/无 requestfailed。

### 9.9 缺陷记录（1 项，已修复并复测）

**UI-1（首轮 13:37:56 版；已修复）｜真实鼠标点击图谱节点/边时选中被清空、双击聚焦失效。**

- **现象/复现**：工作台搜索 P-14 → Enter（正常选中 P-14）→ 真实 mouse.click 图中 QF20 的 .n-box → wb.selectedId 从 circuit:P-14 变为 null，inspector 回到“选择节点或边”空态；真实点击 .wg-edge-hit → selectedEdge=null；真实 mouse.dblclick QF20 → 同样 selectedId=null。用 dispatchEvent(new MouseEvent('click')) 则正常，说明不是数据/选择函数问题。
- **根因证据**：在页面注册 capture 监听，真实点击时 click 的 target 是 <svg> 本身而非 rect，closest('.wg-node')=null；pointerdown 中 svg.setPointerCapture(e.pointerId) 使 Chrome 将后续 click 重定向到 svg，click handler 因无 node/edge 命中而走 clearWbSelection()。已即时向 lead 报告并给出修法（click 用 elementFromPoint 兜底 / 延迟 pointer capture / pointerup 坐标命中）。
- **修复**：builder 13:40:12 改为 pointerdown 不立即 setPointerCapture，pointermove/up 超阈值才进入拖拽；click/dblclick 另以 document.elementFromPoint 兜底。
- **复测（13:40:12 修复版；13:42:16 最新版全套复跑仍通过）**：真实 mouse.click QF20 → click target=rect.n-box，selectedId=breaker:QF20；点击 v4e0727 → selectedEdge=v4e0727，inspector 显示 PROTECTED_BY；dblclick → selectedId=breaker:QF20；拖动 +60/+30 后 selectedId 仍为 circuit:P-14，tx/ty 正常变化；点空白 → selectedId=null。**缺陷关闭。**

未发现其他未闭合界面缺陷。3 个**非缺陷观察**：(a) 工作台内检索最多展示前 8 条，全局检索显示全量（10/6/9/30）；(b) 台账 P-14 命中 P-34 是因为 P-34 备注/定位文本含 P-14，检索说明已声明覆盖备注/定位文本，属预期；(c) v4_diff 本就不含 QF83，故差异搜 QF83 为 0 条空态。三者均不构成数据/界面错误。

### 9.10 1440×900 布局、遮挡与截断

- 六个标签分别实测：document.documentElement.scrollWidth == clientWidth == 1440，body.scrollWidth==1440；**无水平溢出**。
- 自动扫描可见非 SVG 元素越界：除有意屏幕外定位的 .skip「跳到主要内容」（left:-999，属可访问性跳过链接）外，**无越界元素**；无 overflow:hidden 丢字（clip 列表为空）。顶栏高度 72；6 个 tab 最右到 x=1272（<1440），未换行、未压到右侧「聚焦检索 Ctrl K」。
- 台账表格容器 #lgTableWrap scrollWidth=clientWidth=1382，表格 1382 宽，列不溢出；初始 102 行均正常列宽。
- 页面纵向 scrollHeight：总览 1815、供电图谱 4146、图谱工作台 1143、回路台账 1236、复核 1768、本体 3371；属正常纵向滚动，非溢出。
- 目视 6 张 1440×900 截图（总览/供电/工作台/台账/复核/本体）及台账抽屉、S04/S15 灯箱截图：未见标题、导航、KPI 卡、表头、卡片正文或侧栏互相遮挡；未见文字截断/省略号丢信息；抽屉与灯箱打开时正常覆盖于遮罩层之上。无遮挡问题。

**界面审计总评：PASS（13:42:16 最新版，sha256 443fcca1…）；1 项 P0 交互缺陷已在 13:37 版发现并于 13:40:12 修复，13:42:16 最新版全套复测通过；无未闭合界面问题。**
