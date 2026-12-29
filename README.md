# My_Knowledge

**WRT05-026-03 电气原理图 · 全电路知识图谱（V4.1 详细版）**

依据 15 张分幅图（S01–S14 人工分幅 + S15 P-103 补图）与 V4.1 人工复核台账，重构为可检索、可追溯、可导入 Neo4j 的电气工程知识图谱。

![全电路知识图谱总览](preview_overview.png)

## 规模与质量

| 项目 | 数量 |
|---|---:|
| 已复核回路 | **102 条**（80 负载 · 10 进线/馈线 · 7 应急电池 · 4 未编号备用 · 1 辅助） |
| 供电段 / 供电族 / 图幅 | **20 / 7 / 15** |
| 图谱节点 / 关系 | **505 / 1,425** |
| 节点类型 / 关系类型 | **14 / 27** |
| 复核记录 / 旧版字段差异 | **13 项全部闭合 / 137 条** |
| 开放待确认 | **0** |
| 结构校验 | **V4.1 35/35 PASS · 图谱 100/100 PASS · 独立审计 0 数据错误** |

准确率口径：综合复核确认率 **102/102 = 100%**；V4.1 高置信（high）**92/102 = 90.2%**；保护关系直接证据 **91/92 = 98.9%**（唯一跨图推断为 P-105→QFC NSX50N）。该口径为“人工复核确认 + 证据一致性”，不等同于第三方盲测准确率；详见报告 §5.1。

## 快速入口

- **交互式知识图谱**：[index.html](index.html)  
  单文件离线界面，含总览、供电图谱、图谱工作台、回路台账、复核与变更、本体与数据 6 个标签。  
  **首次打开需登录**：唯一授权账号为 **kewang**（初始密码见管理员交接信息，仓库不保存明文密码）；**无注册入口**。  
  最方便：Clone 或下载本仓库后直接双击 index.html；若要在线访问，可在 GitHub 仓库 **Settings → Pages** 选择 main 分支 / (root) 启用 GitHub Pages（.nojekyll 已添加）。
  **单回路视图已改为规则导图**：① 供电归属 → ② 回路元件 → ③ 关联设备 → ④ 图证 → ⑤ 复核 / 旧版差异 五区定位，关系标签自动避让并去重。
  **供电段视图同样改为规则导图**：按共用电缆规格分组，每行 回路 → 保护 QF → 接触器 → 子码，供电归属 / 设备在上、图证在下；结构长线默认收起，可点工具栏「结构线」查看全部关系（仅 `circuit:<code>` / `section:<code>` 预设）。
- **图谱数据与说明**：[knowledge_graph_V4/README.md](knowledge_graph_V4/README.md)  
  规范节点/边 JSONL、CSV、Graph JSON、Cypher、schema、stats、validation、独立审计与可重跑脚本。
- **甲方审阅报告**（40 页）：
  - [DOCX](docs/WRT05-026-03_电气原理图全电路识别与知识图谱构建报告_甲方版_V4.1.docx)
  - [PDF 预览](docs/WRT05-026-03_电气原理图全电路识别与知识图谱构建报告_甲方版_V4.1.pdf)
- **正式台账 Excel**：[WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx](docs/WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx)
- **界面使用说明**：[docs/界面说明.md](docs/界面说明.md)
- **登录与部署说明**：[docs/登录与部署说明.md](docs/登录与部署说明.md)

## 登录与访问控制

- 登录页：唯一授权账号 kewang，无注册入口；登录状态保存在当前标签页 sessionStorage，状态栏右侧有“退出登录”。
- 这是**静态前端访问门禁**，用于阻挡普通访客直接进入；公开仓库里的源文件、截图与数据仍可直接访问。若需要真正保密，请将仓库设为 Private，或部署到 ECS 时配合 Nginx 认证 / Cloudflare Access 等。
- 静态部署：GitHub Pages 可直接托管；ECS 解压到 /var/www/kg，Nginx root 指向该目录即可（详见 docs/登录与部署说明.md）。

## 图谱结构

| 层 | 节点类型（数量） |
|---|---|
| 文档层 | Drawing 1 · Sheet 15 |
| 供电层 | SupplyFamily 7 · SupplySection 20 · PowerDomain 5 · MainBus 4 |
| 回路层 | Circuit 102 · Subcode 7 |
| 元件层 | Breaker 91 · Contactor 84 · CableSpec 12 |
| 主干设备层 | Equipment 7（P-TM、保护元件、变换器、UPS、应急蓄电池组等） |
| 审阅层 | ReviewItem 13 · ChangeRecord 137 |

核心关系：PROTECTED_BY 92 · USES_CONTACTOR 86 · USES_CABLE_SPEC 98 · ON_VOLTAGE_DOMAIN 102 · EVIDENCED_BY 163 · UPSTREAM_OF 18 · CONNECTS_BUS 20 · USES_EQUIPMENT 21 · CONNECTS_EQUIPMENT 7 · ADDRESSES_CIRCUIT 51 · ON_CIRCUIT 137。

## 数据内容

- **原图证**：screens/S01.png–S15.png（含 P-103 补图），thumbs/ 缩略图
- **界面数据**：kg_viewer_data.json（内嵌于 index.html）
- **数据副本**：data/（kg_nodes.jsonl、kg_edges.jsonl、kg_nodes.csv、kg_edges.csv、kg_triples.tsv、kg_graph.json、kg_schema.json、kg_stats.json、neo4j_import.cypher、kg_validation_report.md、independent_audit.md 等）
- **可重跑数据工程**：knowledge_graph_V4/ 下有 build、validate、Cypher 导出脚本与完整 schema / supplement
- **报告与交付文档**：docs/
- **预览截图**：21 张 preview_*.png（17 张 1440×900 + 3 张 1920×1080 + preview_login.png 登录页）

## 领域口径与边界

- 本图谱是 **V4.1 已复核台账的实体—关系化重构**，不是重新识别，也不引入新的电气事实。
- **原图重号照录**：QF83 / K40 同时出现在 P-44（20A）与 P-77（10A），KM36 同时出现在 P-32 / P-33；不强行合并为单一物理设备，节点中保留 note 与整定明细。
- **唯一跨图推断**：P-105 → QFC NSX50N（inferred，medium）；其余 91 条保护关系为 direct。
- **4 条未编号备用** SP-01–SP-04 无电缆规格，不制造 CableSpec 节点；19 条无功率、72 条无相别按原图留空，不推断。
- **阅读层关系**（UPSTREAM_OF、CONNECTS_BUS、USES_EQUIPMENT、CONNECTS_EQUIPMENT、ADDRESSES_CIRCUIT，共 117 条）依据 V4.1 的 groups path/desc 或复核正文整理，带 basis；AUX→AC380V 主母线两条边为 medium / 推定。
- **不是物理网表**：图谱为回路级语义关系，不是引脚级 L3 物理网表，不替代现场测试或设计审查。

## 版本

- 数据基准：**V4.1 全电路识别版**（2026-12-26 人工复核完成）
- 图谱本体：**kg_v4_1_detail_v1.0**
- 界面版本：**V4.1 详细版 · 登录门禁版 · 单回路/供电段规则导图**（SHA-256 4A8163CE8833DD7B8A23D043842D19D310262FDB53448F321E047B3F098E63DF）
- 独立审计：数据层 PASS / 界面审计 PASS；4 条初轮保留项已关闭，1 项 P0 点击缺陷已修复并复测
