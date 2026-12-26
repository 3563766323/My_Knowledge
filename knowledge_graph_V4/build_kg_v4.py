# -*- coding: utf-8 -*-
"""Build the detailed WRT05-026-03 V4.1 knowledge graph from the reviewed V4.1 ledger.

Reads
-----
  reports/全电路大观_V4/v4_circuits.json         102 reviewed circuits / 20 supply sections
  reports/全电路大观_V4/v4_diff.json             137 legacy -> V4.1 field changes
  reports/全电路大观_V4/WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx
                                                03_主干设备与母线 (main devices & buses)

Writes (all inside knowledge_graph_V4/)
--------------------------------------
  kg_nodes.jsonl, kg_edges.jsonl
  kg_nodes.csv, kg_edges.csv, kg_triples.tsv
  kg_graph.json
  kg_schema.json
  kg_stats.json
  v4_supplement.json  (transparent record of the few curated link maps)
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPORT = ROOT / "reports" / "全电路大观_V4"
OUT = HERE
DRAWING_ID = "drawing:WRT05-026-03"
SOURCE_TAG = "V4.1 全电路识别版（2026-12-26 人工复核）"
XLSX_NAME = "WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx"

# ----------------------------------------------------------------------
# Curated relation maps. Each map is a *presentation / navigation* layer
# over the V4.1 source. It adds no new electrical observations.
# ----------------------------------------------------------------------

# Supply-section upstream links, directly read from groups[].path / desc.
UPSTREAM_LINKS = [
    ("AC380-IN", "AC380-MAIN", "机舱三路进线 P-100 / P-101 / P-102 经 QFA / QFB / QF1 汇入 AC380V 主母线（AC380-IN 描述；AC380-MAIN 起点）。"),
    ("AC380-IN", "AC380-OUT", "P-103 由 P-102 3X16 的上游分支（QF1 50A 前）引出（AC380-OUT 描述，S15）。"),
    ("AC380-MAIN", "P-TM", "AC380V 主母线 → QF8 32A → P-104 → P-TM（P-TM 供电段路径）。"),
    ("AC380-MAIN", "AUX", "AC380V 母线 → FA-10 2X1.5 → 自施放报警箱 FA-A（AUX 路径）。主母线归属为整理层推定：03 主母线 scope 未列 FA-10，S01 中 FA-10 自仪器舱边界引出；故该边 confidence=medium。"),
    ("P-TM", "AC220-MAIN", "P-TM 二次 → P-105 → QFC NSX50N → AC220V 母线（P-TM 路径）。"),
    ("AC380-MAIN", "DC24-G01", "P-106 → 下部 AC380V → AC380→DC24 变换器 01 → QF44…QF50 → DC24 段 G01（供电段路径）。"),
    ("AC380-MAIN", "DC24-G02", "P-106 → 下部 AC380V → AC380→DC24 变换器 02 → QF51…QF60 → DC24 段 G02（供电段路径）。"),
    ("AC380-MAIN", "DC24-G03", "P-106 → 下部 AC380V → AC380→DC24 变换器 03 → QF61…QF64 → DC24 段 G03（供电段路径）。"),
    ("AC380-MAIN", "DC24-G04", "P-106 → 下部 AC380V → AC380→DC24 变换器 04 → QF65…QF68（供电段路径）。"),
    ("AC380-MAIN", "DC24-G05", "P-106 → 下部 AC380V → AC380→DC24 变换器 05 → QF69…QF74（供电段路径）。"),
    ("AC380-MAIN", "DC24-G06", "P-106 → 下部 AC380V → AC380→DC24 变换器 06 → QF79…QF81 / QF87 / QF88（供电段路径）。"),
    ("AC380-MAIN", "DC24-G07", "P-106 → 下部 AC380V → AC380→DC24 变换器 07 → QF82…QF86（供电段路径）。"),
    ("AC380-MAIN", "DC24-G08", "P-106 → 下部 AC380V → AC380→DC24 变换器 08 → QF84 / QF85（供电段路径）。"),
    ("AC380-MAIN", "DC24-G09", "P-106 → 下部 AC380V → AC380→DC24 变换器 09 → QF89 / 2 台 DC24→DC12 变换器（供电段路径）。"),
    ("AC380-MAIN", "BAT-LINK", "P-106 → 下部 AC380V → AC380→DC24 变换器（S08 下）→ P-108 → 应急蓄电池组（BAT-LINK 路径）。"),
    ("DC24-G02", "DC12-G01", "DC24-G02 → DC24→DC12 变换器（S09）→ QF58 / QF59 → DC12 段 G01（供电段路径）。"),
    ("DC24-G09", "DC12-G02", "DC24-G09 → DC24→DC12 变换器（S13 上）→ QF77 / QF78 → DC12 段 G02（供电段路径）。"),
    ("DC24-G09", "DC12-G03", "DC24-G09 → DC24→DC12 变换器（S13 下）→ QF75 / QF76 → DC12 段 G03（供电段路径）。"),
]

# Supply section -> named main bus (from 03_主干设备与母线 / section path).
SECTION_BUS_LINKS = [
    ("AC380-IN", "bus:AC380V-MAIN", "汇入", "三路进线并接至 AC380V 主母线（03 主要母线；AC380-IN 描述）。"),
    ("AC380-MAIN", "bus:AC380V-MAIN", "引自", "AC380V 主母线 → QF3 / QF4 / QF5 / QF6 / QF7 / QF43 → 支路（AC380-MAIN 路径）。"),
    ("AUX", "bus:AC380V-MAIN", "引自（推定）", "AC380V 母线 → FA-10 2X1.5（AUX 路径）。03 主母线 scope 未列 FA-10、S01 未直接落在母线，具体归属主母线属整理层推定；故该边 confidence=medium。"),
    ("P-TM", "bus:AC380V-MAIN", "引自", "AC380V 主母线 → QF8 32A → P-104 → P-TM（P-TM 路径）。"),
    ("P-TM", "bus:AC220V-MAIN", "送往", "P-TM 二次 → P-105 → QFC NSX50N → AC220V 母线（P-TM 路径）。"),
    ("AC220-MAIN", "bus:AC220V-MAIN", "引自", "QFC NSX50N → AC220V 母线 → QF9…QF42（AC220-MAIN 路径）。"),
    ("DC24-G01", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 01（DC24-G01 路径）。"),
    ("DC24-G02", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 02（DC24-G02 路径）。"),
    ("DC24-G03", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 03（DC24-G03 路径）。"),
    ("DC24-G04", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 04（DC24-G04 路径）。"),
    ("DC24-G05", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 05（DC24-G05 路径）。"),
    ("DC24-G06", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 06（DC24-G06 路径）。"),
    ("DC24-G07", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 07（DC24-G07 路径）。"),
    ("DC24-G08", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 08（DC24-G08 路径）。"),
    ("DC24-G09", "bus:AC380V-LOWER", "引自", "下部 AC380V → AC380→DC24 变换器 09（DC24-G09 路径）。"),
    ("BAT-LINK", "bus:AC380V-LOWER", "引自", "AC380→DC24（S08 下）→ P-108（BAT-LINK 路径）。"),
    ("BAT-LINK", "bus:BAT-RAIL", "经 100A 接", "P-109 2(1X25) 经 100A 保护元件至 BAT-RAIL（BAT-LINK 描述）。"),
    ("DC24-G01", "bus:BAT-RAIL", "经 50A 二极管接", "该段经 50A 二极管接电池轨 BAT-RAIL（DC24-G01 描述）。"),
    ("DC24-G02", "bus:BAT-RAIL", "经 50A 二极管接", "该段经 50A 二极管接电池轨 BAT-RAIL（DC24-G02 描述）。"),
    ("DC24-G03", "bus:BAT-RAIL", "经 50A 二极管接", "该段经 50A 二极管接电池轨 BAT-RAIL（DC24-G03 描述）。"),
]

# Supply section -> main equipment (from 03_主干设备与母线 / group desc).
SECTION_EQUIPMENT_LINKS = [
    ("P-TM", "equipment:transformer-P-TM", "P-TM 变压器链路主设备（P-TM 分组；03 序号 6）。"),
    ("DC24-G01", "equipment:converter-AC380-DC24", "G01 由 AC380→DC24 变换器 01 供电（DC24-G01 路径；03 序号 11 按供电段归并）。"),
    ("DC24-G02", "equipment:converter-AC380-DC24", "G02 由 AC380→DC24 变换器 02 供电（DC24-G02 路径）。"),
    ("DC24-G03", "equipment:converter-AC380-DC24", "G03 由 AC380→DC24 变换器 03 供电（DC24-G03 路径）。"),
    ("DC24-G04", "equipment:converter-AC380-DC24", "G04 由 AC380→DC24 变换器 04 供电（DC24-G04 路径）。"),
    ("DC24-G05", "equipment:converter-AC380-DC24", "G05 由 AC380→DC24 变换器 05 供电（DC24-G05 路径）。"),
    ("DC24-G06", "equipment:converter-AC380-DC24", "G06 由 AC380→DC24 变换器 06 供电（DC24-G06 路径）。"),
    ("DC24-G07", "equipment:converter-AC380-DC24", "G07 由 AC380→DC24 变换器 07 供电（DC24-G07 路径）。"),
    ("DC24-G08", "equipment:converter-AC380-DC24", "G08 由 AC380→DC24 变换器 08 供电（DC24-G08 路径）。"),
    ("DC24-G09", "equipment:converter-AC380-DC24", "G09 由 AC380→DC24 变换器 09 供电（DC24-G09 路径）。"),
    ("DC24-G01", "equipment:diode-50A", "DC24-G01 经 50A 二极管接 BAT-RAIL（DC24-G01 描述）。"),
    ("DC24-G02", "equipment:diode-50A", "DC24-G02 经 50A 二极管接 BAT-RAIL（DC24-G02 描述）。"),
    ("DC24-G03", "equipment:diode-50A", "DC24-G03 经 50A 二极管接 BAT-RAIL（DC24-G03 描述）。"),
    ("DC12-G01", "equipment:converter-DC24-DC12", "DC12-G01 由 S09 的 DC24→DC12 变换器供电（DC12-G01 路径）。"),
    ("DC12-G02", "equipment:converter-DC24-DC12", "DC12-G02 由 S13 上的 DC24→DC12 变换器供电（DC12-G02 路径）。"),
    ("DC12-G03", "equipment:converter-DC24-DC12", "DC12-G03 由 S13 下的 DC24→DC12 变换器供电（DC12-G03 路径）。"),
    ("BAT", "equipment:battery-bank", "应急蓄电池组：6 只电池符号、2 排×3 列（BAT 描述；03 序号 14）。"),
    ("BAT-LINK", "equipment:converter-AC380-DC24", "BAT-LINK 充电回路经 AC380→DC24 变换器（S08 下）；03 序号 11 记 10 台中 1 台用于 P-108 充电。"),
    ("BAT-LINK", "equipment:battery-bank", "BAT-LINK 为应急蓄电池组充放电回路（BAT-LINK 描述）。"),
    ("BAT-LINK", "equipment:protection-100A", "P-109 经 100A 保护元件至 BAT-RAIL（BAT-LINK 描述；03 序号 9）。"),
    ("BAT-LINK", "equipment:diode-50A", "BAT-RAIL → 3×50A 二极管 → G01 / G02 / G03（BAT-LINK 描述；03 序号 10）。"),
]

# Circuit -> special equipment (devices that are not modelled as breaker/contactor).
CIRCUIT_EQUIPMENT_LINKS = [
    ("P-104", "equipment:transformer-P-TM", "P-104 3X10 为 P-TM 一次侧（P-TM 描述）。"),
    ("P-105", "equipment:transformer-P-TM", "P-105 3X25 为 P-TM 二次侧（P-TM 描述）。"),
    ("P-107", "equipment:ups", "P-107 输入仪器舱 UPS 电源模块（P-107 记录；03 序号 13）。"),
    ("P-108", "equipment:converter-AC380-DC24", "P-108 为应急蓄电池组充电线，来自 AC380→DC24 变换器（BAT-LINK 描述）。"),
    ("P-108", "equipment:battery-bank", "P-108 2(1X25) 为蓄电池充电线（BAT-LINK 描述）。"),
    ("P-109", "equipment:battery-bank", "P-109 为应急蓄电池组放电 / DC24 母排（P-109 记录）。"),
    ("P-109", "equipment:protection-100A", "P-109 2(1X25) 经 100A 保护元件至 BAT-RAIL（P-109 记录）。"),
]

# Review item -> circuits discussed in the resolved reply (read from title/detail).
REVIEW_CIRCUIT_MAP = {
    "Q-01": ["P-103", "P-102"],
    "Q-02": ["P-44", "P-77"],
    "Q-03": ["P-32", "P-33"],
    "Q-04": ["P-24", "P-25", "P-26", "P-27", "P-28"],
    "Q-05": ["P-106"],
    "Q-06": ["P-107"],
    "Q-07": ["P-85", "P-86", "P-87", "P-88", "P-89", "P-90", "P-91"],
    "Q-08": ["FA-10"],
    "Q-09": [],
    "Q-10": ["P-100", "P-101", "P-105"],
    "Q-11": ["P-40", "P-56", "P-49", "P-63", "P-80", "P-44", "P-72", "P-22"],
    # Q-12 is filled below from the no-phase rows on its referenced screens.
    "Q-13": ["P-100", "P-101", "P-102"],
}

TYPE_META = {
    "Drawing": {"label": "图纸", "layer": "document",
                "description": "整套 WRT05-026-03 电气原理图文档节点。"},
    "Sheet": {"label": "图幅", "layer": "document",
              "description": "15 张图幅及 P-103 补图 S15；提供图像证据与图幅位置。"},
    "SupplyFamily": {"label": "供电族", "layer": "supply",
                     "description": "按供电性质归并的 7 个族（AC380、P-TM、AC220、DC24、DC12、应急电池、辅助）。"},
    "SupplySection": {"label": "供电段", "layer": "supply",
                      "description": "V4.1 的 20 个供电段，是图谱的供电层级导航。"},
    "PowerDomain": {"label": "供电域", "layer": "supply",
                    "description": "由回路 bus 字段得到的 5 个供电域：AC380V / AC220V / DC24 / DC12 / BATTERY。"},
    "MainBus": {"label": "主母线", "layer": "supply",
                "description": "03_主干设备与母线 中列出的 4 条主要母线。"},
    "Equipment": {"label": "主干设备", "layer": "equipment",
                  "description": "变压器、变换器、UPS、应急蓄电池组及无编号保护元件；变换器按供电段归并。"},
    "Circuit": {"label": "回路", "layer": "circuit",
                "description": "V4.1 的 102 条回路 / 支路（80 负载 + 10 馈线 + 7 电池 + 4 备用 + 1 辅助）。"},
    "Breaker": {"label": "断路器", "layer": "component",
                "description": "由 breaker 字段归并的 91 个断路器编号；QF83 按原图重号，节点数少于保护边数 1。"},
    "Contactor": {"label": "接触器", "layer": "component",
                  "description": "由 contactor 字段归并的 84 个接触器编号；KM36、K40 按原图重号。"},
    "CableSpec": {"label": "电缆规格", "layer": "component",
                  "description": "由 cable 字段归并的 12 个电缆规格（另有 4 条备用无电缆规格）。"},
    "Subcode": {"label": "次段子码", "layer": "circuit",
                "description": "7 个照图保留的次段子码（5 个父回路），原编号与父回路编号有意错位。"},
    "ReviewItem": {"label": "复核记录", "layer": "audit",
                   "description": "Q-01～Q-13 复核回复；本版 13 项全部已解决 / 已确认。"},
    "ChangeRecord": {"label": "字段变更", "layer": "audit",
                     "description": "旧台账 → V4.1 的 137 条逐字段差异；用于审计追溯。"},
}

RELATION_META = {
    "HAS_SHEET": ("包含图幅", "document", "图纸 → 15 张图幅。"),
    "HAS_FAMILY": ("包含供电族", "document", "图纸 → 7 个供电族。"),
    "HAS_SECTION": ("包含供电段", "document", "图纸 → 20 个供电段。"),
    "HAS_VOLTAGE_DOMAIN": ("包含供电域", "document", "图纸 → 5 个供电域。"),
    "HAS_MAIN_BUS": ("包含主母线", "document", "图纸 → 4 条主母线。"),
    "HAS_EQUIPMENT": ("包含主干设备", "document", "图纸 → 7 个主干设备节点。"),
    "HAS_CIRCUIT": ("包含回路", "document", "图纸 → 102 条回路。"),
    "HAS_BREAKER": ("包含断路器", "document", "图纸 → 91 个断路器编号。"),
    "HAS_CONTACTOR": ("包含接触器", "document", "图纸 → 84 个接触器编号。"),
    "HAS_CABLE_SPEC": ("包含电缆规格", "document", "图纸 → 12 个电缆规格。"),
    "HAS_REVIEW": ("包含复核记录", "document", "图纸 → 13 条复核回复。"),
    "HAS_CHANGE_RECORD": ("包含字段变更", "document", "图纸 → 137 条旧版差异记录。"),
    "CONTAINS_SECTION": ("含供电段", "supply", "供电族 → 其下供电段。"),
    "CONTAINS_CIRCUIT": ("含回路", "supply", "供电段 → 其下回路。"),
    "HAS_SUBCODE": ("含次段子码", "circuit", "父回路 → 照图保留的次段子码。"),
    "ON_VOLTAGE_DOMAIN": ("接入供电域", "supply", "回路 → 由 bus 字段确定的供电域。"),
    "PROTECTED_BY": ("保护", "circuit", "回路 → breaker 字段所指断路器（92 条；10 条无 QF）。"),
    "USES_CONTACTOR": ("带接触器", "circuit", "回路 → contactor 字段所指接触器（85 条记录，展开为 86 条边）。"),
    "USES_CABLE_SPEC": ("使用电缆规格", "circuit", "回路 → cable 字段所指电缆规格（98 条；4 条备用未标）。"),
    "EVIDENCED_BY": ("图证指向", "evidence", "回路 / 主母线 / 主干设备 / 复核记录 → 图幅。回路含 102 条主图证和 4 条 S15 补充确认。"),
    "CONNECTS_EQUIPMENT": ("连接主干设备", "equipment", "特定回路 → 其直接连接的主干设备（P-104/P-105、P-107、P-108/P-109）。"),
    "USES_EQUIPMENT": ("关联主干设备", "equipment", "供电段 → 该供电段涉及的主干设备（变换器按供电段归并）。"),
    "CONNECTS_BUS": ("接入主母线", "supply", "供电段 → 主母线；role 说明汇入 / 引自 / 送往 / 经 100A 或 50A 二极管接。"),
    "AT_VOLTAGE": ("电压制式", "supply", "主母线 → 供电域。"),
    "UPSTREAM_OF": ("上游供电段", "supply", "供电段级上下游，依据 groups[].path / desc 整理；省略中间设备细节。"),
    "ADDRESSES_CIRCUIT": ("涉及回路", "audit", "复核回复 → 其讨论到的回路（按回复正文匹配，Q-09 无回路）。"),
    "ON_CIRCUIT": ("指向回路", "audit", "字段变更 → 对应回路。"),
}

RELATION_ENDPOINTS = {
    "HAS_SHEET": (["Drawing"], ["Sheet"]),
    "HAS_FAMILY": (["Drawing"], ["SupplyFamily"]),
    "HAS_SECTION": (["Drawing"], ["SupplySection"]),
    "HAS_VOLTAGE_DOMAIN": (["Drawing"], ["PowerDomain"]),
    "HAS_MAIN_BUS": (["Drawing"], ["MainBus"]),
    "HAS_EQUIPMENT": (["Drawing"], ["Equipment"]),
    "HAS_CIRCUIT": (["Drawing"], ["Circuit"]),
    "HAS_BREAKER": (["Drawing"], ["Breaker"]),
    "HAS_CONTACTOR": (["Drawing"], ["Contactor"]),
    "HAS_CABLE_SPEC": (["Drawing"], ["CableSpec"]),
    "HAS_REVIEW": (["Drawing"], ["ReviewItem"]),
    "HAS_CHANGE_RECORD": (["Drawing"], ["ChangeRecord"]),
    "CONTAINS_SECTION": (["SupplyFamily"], ["SupplySection"]),
    "CONTAINS_CIRCUIT": (["SupplySection"], ["Circuit"]),
    "HAS_SUBCODE": (["Circuit"], ["Subcode"]),
    "ON_VOLTAGE_DOMAIN": (["Circuit"], ["PowerDomain"]),
    "PROTECTED_BY": (["Circuit"], ["Breaker"]),
    "USES_CONTACTOR": (["Circuit"], ["Contactor"]),
    "USES_CABLE_SPEC": (["Circuit"], ["CableSpec"]),
    "EVIDENCED_BY": (["Circuit", "MainBus", "Equipment", "ReviewItem"], ["Sheet"]),
    "CONNECTS_EQUIPMENT": (["Circuit"], ["Equipment"]),
    "USES_EQUIPMENT": (["SupplySection"], ["Equipment"]),
    "CONNECTS_BUS": (["SupplySection"], ["MainBus"]),
    "AT_VOLTAGE": (["MainBus"], ["PowerDomain"]),
    "UPSTREAM_OF": (["SupplySection"], ["SupplySection"]),
    "ADDRESSES_CIRCUIT": (["ReviewItem"], ["Circuit"]),
    "ON_CIRCUIT": (["ChangeRecord"], ["Circuit"]),
}

NODE_ORDER = list(TYPE_META)
RELATION_ORDER = list(RELATION_META)

def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))

def sha256_file(p: Path):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def expand_screen_ref(text: str):
    """Expand 'S01,S08' or 'S08–S13' into sorted screen ids."""
    out = []
    for part in [x.strip() for x in re.split(r"[，,、；;]", str(text or "")) if x.strip()]:
        m = re.fullmatch(r"S(\d+)\s*[–—\-~至]\s*S?(\d+)", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            out.extend("S%02d" % i for i in range(a, b + 1))
        elif re.fullmatch(r"S\d+", part):
            out.append(part)
        elif part in ("—", "-", "–"):
            continue
        else:
            raise ValueError("Unrecognised screen reference: %r" % part)
    return sorted(set(out), key=lambda s: int(s[1:]))

def natural_breaker(code: str):
    m = re.fullmatch(r"QF(\d+)", code)
    return (0, int(m.group(1))) if m else (1, code)

def natural_contactor(code: str):
    m = re.fullmatch(r"K(M?)(\d+)", code)
    if m:
        return (0 if m.group(1) == "" else 1, int(m.group(2)))
    return (2, code)

def split_contactors(text):
    if not text:
        return []
    return [x.strip() for x in re.split(r"\s*/\s*", str(text)) if x.strip()]

def node_key_of_tier(tier):
    return tier

# ----------------------------------------------------------------------
# Load + validate basic inputs
# ----------------------------------------------------------------------
D = load_json(REPORT / "v4_circuits.json")
DIFF = load_json(REPORT / "v4_diff.json")
ROWS = D["rows"]
GROUPS = sorted(D["groups"], key=lambda g: (g.get("order", 999), g["id"]))
SCREENS = sorted(D["screens"], key=lambda s: (s.get("order", 999), s["id"]))
SCREEN_BY = {s["id"]: s for s in SCREENS}
ROW_BY = {r["id"]: r for r in ROWS}
GROUP_BY = {g["id"]: g for g in GROUPS}
SCREEN_IDS = [s["id"] for s in SCREENS]
SCREEN_SET = set(SCREEN_IDS)

# ----------------------------------------------------------------------
# Load main devices & buses from the official workbook 03_主干设备与母线
# ----------------------------------------------------------------------
wb = load_workbook(REPORT / XLSX_NAME, data_only=True, read_only=True)
ws = wb["03_主干设备与母线"]
xrows = [list(r) for r in ws.iter_rows(values_only=True)]

def cell(v):
    return "" if v is None else str(v).strip()

dev_header = next(i for i, r in enumerate(xrows) if cell(r[0]) == "序号" and len(r) > 1 and cell(r[1]) == "类别")
DEVICES = []
i = dev_header + 1
while i < len(xrows) and cell(xrows[i][0]).isdigit():
    r = xrows[i]
    seq = int(cell(r[0]))
    DEVICES.append({
        "seq": seq, "category": cell(r[1]), "identifier": cell(r[2]),
        "spec": cell(r[3]), "function": cell(r[4]), "note": cell(r[5]),
        "sheet_ref": cell(r[6]), "sheets": expand_screen_ref(cell(r[6])),
    })
    i += 1

bus_title = next(i for i, r in enumerate(xrows) if cell(r[0]) == "主要母线")
bus_header = next(i for i in range(bus_title + 1, len(xrows)) if cell(xrows[i][0]) == "序号" and cell(xrows[i][1]) == "母线")
BUSES = []
i = bus_header + 1
while i < len(xrows) and cell(xrows[i][0]).isdigit():
    r = xrows[i]
    seq = int(cell(r[0]))
    BUSES.append({
        "seq": seq, "name": cell(r[1]), "voltage": cell(r[2]), "source": cell(r[3]),
        "scope": cell(r[4]), "note": cell(r[5]), "sheet_ref": cell(r[6]),
        "sheets": expand_screen_ref(cell(r[6])),
    })
    i += 1
wb.close()
assert len(DEVICES) == 16, len(DEVICES)
assert len(BUSES) == 4, len(BUSES)

# ----------------------------------------------------------------------
# Entity details derived from rows
# ----------------------------------------------------------------------
rows_by_group = defaultdict(list)
rows_by_screen = defaultdict(list)
for r in ROWS:
    rows_by_group[r["group"]].append(r)
    rows_by_screen[r["screen"]].append(r)

section_screens = {g["id"]: sorted({r["screen"] for r in rows_by_group[g["id"]]}, key=lambda x: int(x[1:])) for g in GROUPS}
family_sections = defaultdict(list)
for g in GROUPS:
    family_sections[g["family"]].append(g)
FAMILY_META = D["meta"]["counts"]["family"]
FAMILY_LABEL = {f["id"]: f["label"] for f in FAMILY_META}
for fid in family_sections:
    if fid not in FAMILY_LABEL:
        FAMILY_LABEL[fid] = fid

bus_rows = defaultdict(list)
for r in ROWS:
    bus_rows[r["bus"]].append(r)
BUS_DOMAIN_ORDER = ["AC380V", "AC220V", "DC24", "DC12", "BATTERY"]
BUS_DOMAIN_LABEL = {
    "AC380V": "AC380V 供电域", "AC220V": "AC220V 供电域", "DC24": "DC24 供电域",
    "DC12": "DC12 供电域", "BATTERY": "应急蓄电池（BATTERY）",
}

# display position per sheet
def sheet_position(s):
    if s["id"] == "S15":
        return "补充图（P-103 区域）"
    if s["order"] <= 6:
        return "上半部分 %d/6" % s["order"]
    return "下半部分 %d/8" % (s["order"] - 6)

# ----------------------------------------------------------------------
# Build nodes
# ----------------------------------------------------------------------
nodes = []
edges = []
node_by_id = {}

def add_node(nid, ntype, name, props, confidence="high", evidence=None, sources=None):
    assert nid not in node_by_id, nid
    ev = sorted(set(evidence or []), key=lambda x: int(x[1:]) if re.fullmatch(r"S\d+", str(x)) else 9999)
    assert ev, "no evidence for " + nid
    assert set(ev) <= SCREEN_SET, (nid, ev)
    n = {
        "id": nid, "type": ntype, "name": name,
        "properties": props,
        "confidence": confidence,
        "evidence": ev,
        "sources": sources or [SOURCE_TAG],
    }
    nodes.append(n)
    node_by_id[nid] = n
    return n

# 1. Drawing
add_node(
    DRAWING_ID, "Drawing", "WRT05-026-03 电气原理图",
    {
        "drawing_no": D["meta"]["drawing_no"],
        "platform": D["meta"]["platform"],
        "title": D["meta"]["title"],
        "version": D["meta"]["version"],
        "generated": D["meta"]["generated"],
        "method": D["meta"]["basis"]["method"],
        "review_status": "人工复核完成；开放待确认 0 项，已确认 13 项",
        "revision_note": D["meta"]["revision_note"],
        "source_refs": ["v4_circuits.json", "v4_diff.json", XLSX_NAME],
    },
    confidence="high", evidence=SCREEN_IDS,
    sources=["v4_circuits.json#meta", XLSX_NAME],
)

# 2. Sheets
for s in SCREENS:
    fn = s["filename"].replace("P-103_用户补图.png", "P-103_补图.png")
    summary = s["summary"].replace("用户补图：", "补图：")
    p = {
        "screen": s["id"], "order": s["order"], "position": sheet_position(s),
        "summary": summary, "file": "screens/%s.png" % s["id"],
        "image": "screens/%s.png" % s["id"], "thumbnail": "thumbs/%s.jpg" % s["id"],
        "original_filename": s["filename"], "width": s["width"], "height": s["height"],
        "bytes": s["bytes"], "sha256": s["sha256"],
        "row_ids": s.get("row_ids", []), "row_count": s.get("row_count", len(s.get("row_ids", []))),
        "also_confirms": s.get("also_confirms", []),
    }
    add_node("sheet:%s" % s["id"], "Sheet", "%s · %s" % (s["id"], sheet_position(s)),
             p, confidence="high", evidence=[s["id"]], sources=["v4_circuits.json#screens"])

# 3. Families
for fi, f in enumerate(FAMILY_META):
    fid = f["id"]
    secs = family_sections[fid]
    ev = sorted({x for g in secs for x in section_screens[g["id"]]}, key=lambda x: int(x[1:]))
    add_node(
        "family:%s" % fid, "SupplyFamily", f["label"],
        {"code": fid, "label": f["label"], "order": fi + 1, "count": f["count"],
         "section_count": len(secs), "sections": [g["id"] for g in secs]},
        evidence=ev, sources=["v4_circuits.json#meta.counts.family", "v4_circuits.json#groups"],
    )

# 4. Sections
for g in GROUPS:
    gid = g["id"]
    ev = section_screens[gid]
    with_b = sum(1 for r in rows_by_group[gid] if r.get("breaker"))
    add_node(
        "section:%s" % gid, "SupplySection", g["title"],
        {"code": gid, "title": g["title"], "short": g["short"], "family": g["family"],
         "family_label": FAMILY_LABEL[g["family"]], "voltage": g["voltage"], "order": g["order"],
         "path": g["path"], "desc": g["desc"], "count": g["count"],
         "with_breaker": with_b, "circuits": [r["id"] for r in rows_by_group[gid]],
         "sample": g.get("sample", "")},
        evidence=ev, sources=["v4_circuits.json#groups", "v4_circuits.json#rows"],
    )

# 5. Power domains
for bi, b in enumerate(BUS_DOMAIN_ORDER):
    rs = bus_rows[b]
    add_node(
        "domain:%s" % b, "PowerDomain", BUS_DOMAIN_LABEL[b],
        {"code": b, "label": BUS_DOMAIN_LABEL[b], "order": bi + 1, "count": len(rs),
         "circuits": [r["id"] for r in rs],
         "note": "由回路 bus 字段归并；BATTERY 为应急蓄电池内部连接域。" if b == "BATTERY" else "由回路 bus 字段归并。"},
        evidence=sorted({r["screen"] for r in rs}, key=lambda x: int(x[1:])),
        sources=["v4_circuits.json#rows.bus"],
    )

# 6. Main buses
BUS_IDS = ["bus:AC380V-MAIN", "bus:AC380V-LOWER", "bus:AC220V-MAIN", "bus:BAT-RAIL"]
assert len(BUSES) == len(BUS_IDS)
for bid, b in zip(BUS_IDS, BUSES):
    add_node(
        bid, "MainBus", b["name"],
        {"code": bid.split(":", 1)[1], "name": b["name"], "seq": b["seq"], "voltage": b["voltage"],
         "source": b["source"], "scope": b["scope"], "note": b["note"]},
        evidence=b["sheets"], sources=["%s#03_主干设备与母线" % XLSX_NAME],
    )

# 7. Equipment: 7 non-breaker/non-contactor devices from the main-device table.
EQUIPMENT_BY_SEQ = {
    6: ("equipment:transformer-P-TM", "transformer-P-TM"),
    9: ("equipment:protection-100A", "protection-100A"),
    10: ("equipment:diode-50A", "diode-50A"),
    11: ("equipment:converter-AC380-DC24", "converter-AC380-DC24"),
    12: ("equipment:converter-DC24-DC12", "converter-DC24-DC12"),
    13: ("equipment:ups", "ups"),
    14: ("equipment:battery-bank", "battery-bank"),
}
for dev in DEVICES:
    if dev["seq"] not in EQUIPMENT_BY_SEQ:
        continue
    eqid, key = EQUIPMENT_BY_SEQ[dev["seq"]]
    add_node(
        eqid, "Equipment", dev["identifier"],
        {"key": key, "seq": dev["seq"], "category": dev["category"], "identifier": dev["identifier"],
         "spec": dev["spec"], "function": dev["function"], "note": dev["note"]},
        evidence=dev["sheets"], sources=["%s#03_主干设备与母线" % XLSX_NAME],
    )

# Build lookup of device rows for enrichments
dev_by_breaker = {d["identifier"]: d for d in DEVICES if d["identifier"] in {r.get("breaker") for r in ROWS if r.get("breaker")}}
dev_by_contactor = {}
for d in DEVICES:
    for c in split_contactors(d["identifier"]):
        if any(c == x for r in ROWS for x in split_contactors(r.get("contactor"))):
            dev_by_contactor[c] = d

# 8. Circuits
for r in sorted(ROWS, key=lambda x: x["seq"]):
    props = {k: v for k, v in r.items() if k != "id"}
    props["code"] = r["id"]
    add_node(
        "circuit:%s" % r["id"], "Circuit", r.get("display_name") or r.get("name") or r["id"],
        props, confidence=r.get("confidence", "high"), evidence=[r["screen"]],
        sources=["v4_circuits.json#rows"],
    )

# 9. Breakers
breaker_rows = defaultdict(list)
for r in ROWS:
    if r.get("breaker"):
        breaker_rows[r["breaker"]].append(r)
for code in sorted(breaker_rows, key=natural_breaker):
    rs = breaker_rows[code]
    ratings = []
    for r in rs:
        ratings.append({"circuit": r["id"], "rating_a": r.get("rating_a"), "basis": r.get("breaker_basis"), "display": r.get("breaker_display")})
    distinct = sorted({x["rating_a"] for x in ratings if x["rating_a"] is not None})
    props = {
        "code": code, "circuit_count": len(rs), "circuits": [r["id"] for r in rs],
        "ratings": ratings, "rated_current_values": distinct,
        "rated_current_a": distinct[0] if len(distinct) == 1 else None,
        "breaker_basis": "inferred" if any(x["basis"] == "inferred" for x in ratings) else "direct",
        "shared": len(rs) > 1,
    }
    if len(rs) > 1:
        props["note"] = "原图重号，照图保留：%s 分属 %s（整定 %s）；用户 Q-02 确认按原图。" % (
            code, " / ".join(r["id"] for r in rs),
            " / ".join("%sA" % (x["rating_a"] if x["rating_a"] is not None else "—") for x in ratings),
        )
    # enrich from 主设备表
    dv = dev_by_breaker.get(code)
    if dv:
        props["main_seq"] = dv["seq"]
        props["main_category"] = dv["category"]
        props["main_spec"] = dv["spec"]
        props["main_function"] = dv["function"]
        props["main_note"] = dv["note"]
        props["main_sheets"] = dv["sheets"]
    ev = sorted({r["screen"] for r in rs}, key=lambda x: int(x[1:]))
    conf = "medium" if any(r.get("confidence") == "medium" for r in rs) else "high"
    src = ["v4_circuits.json#rows.breaker"]
    if dv: src.append("%s#03_主干设备与母线" % XLSX_NAME)
    add_node("breaker:%s" % code, "Breaker", code, props, confidence=conf, evidence=ev, sources=src)

# 10. Contactors
contactor_rows = defaultdict(list)
for r in ROWS:
    for c in split_contactors(r.get("contactor")):
        contactor_rows[c].append(r)
for code in sorted(contactor_rows, key=natural_contactor):
    rs = contactor_rows[code]
    props = {"code": code, "circuit_count": len(rs), "circuits": [r["id"] for r in rs], "shared": len(rs) > 1}
    if code == "KM36":
        props["note"] = "原图重号，照图保留：P-32 与 P-33 均记 KM36；用户 Q-03 确认按原图。"
    elif code == "K40":
        props["note"] = "原图重号，照图保留：P-44 与 P-77 均记 K40，与 QF83 重号；用户 Q-02 确认按原图。"
    elif len(rs) > 1:
        props["note"] = "多个回路共用同一接触器编号，照图保留。"
    dv = dev_by_contactor.get(code)
    if dv:
        props["main_seq"] = dv["seq"]
        props["main_category"] = dv["category"]
        props["main_spec"] = dv["spec"]
        props["main_function"] = dv["function"]
        props["main_note"] = dv["note"]
        props["main_sheets"] = dv["sheets"]
    ev = sorted({r["screen"] for r in rs}, key=lambda x: int(x[1:]))
    conf = "medium" if any(r.get("confidence") == "medium" for r in rs) else "high"
    add_node("contactor:%s" % code, "Contactor", code, props, confidence=conf, evidence=ev,
             sources=["v4_circuits.json#rows.contactor"])

# 11. CableSpec
cable_rows = defaultdict(list)
for r in ROWS:
    if r.get("cable"):
        cable_rows[r["cable"]].append(r)
for spec in sorted(cable_rows, key=lambda s: (-len(cable_rows[s]), s)):
    rs = cable_rows[spec]
    extras = sorted({r.get("cable_extra") for r in rs if r.get("cable_extra")})
    props = {"spec": spec, "circuit_count": len(rs), "circuits": [r["id"] for r in rs]}
    if extras: props["qualifier"] = " / ".join(extras)
    ev = sorted({r["screen"] for r in rs}, key=lambda x: int(x[1:]))
    add_node("cable:%s" % spec, "CableSpec", spec, props,
             confidence="medium" if any(r.get("confidence") == "medium" for r in rs) else "high",
             evidence=ev, sources=["v4_circuits.json#rows.cable"])
# 4 spares have no cable; represent "未标" as a single CableSpec? No: do not manufacture.
no_cable_rows = [r["id"] for r in ROWS if not r.get("cable")]

# 12. Subcodes
for r in sorted(ROWS, key=lambda x: x["seq"]):
    for idx, label in enumerate(r.get("subcodes") or []):
        add_node(
            "subcode:%s" % label, "Subcode", label,
            {"label": label, "parent_circuit": "circuit:%s" % r["id"], "parent_code": r["id"],
             "parent_name": r.get("display_name"), "display": r.get("subcodes_display"),
             "note": "原图次段子码，照图保留（原编号与父回路编号有意错位，用户 Q-04 确认）。"},
            confidence=r.get("confidence", "high"), evidence=[r["screen"]],
            sources=["v4_circuits.json#rows.subcodes"],
        )

# 13. Review items
review_circuits = {k: list(v) for k, v in REVIEW_CIRCUIT_MAP.items()}
review_circuits["Q-12"] = [r["id"] for r in ROWS if r["screen"] in ("S01", "S02", "S06") and not r.get("phase_label")]
assert len(review_circuits["Q-12"]) == 16, review_circuits["Q-12"]
for q in D["resolved_items"]:
    qid = q["id"]
    cs = review_circuits.get(qid, [])
    add_node(
        "review:%s" % qid, "ReviewItem", q["title"],
        {"code": qid, "status": q["status"], "title": q["title"], "detail": q["detail"],
         "screens": q.get("screens", []), "circuits": ["circuit:%s" % c for c in cs]},
        confidence="high", evidence=q.get("screens", []),
        sources=["v4_circuits.json#resolved_items"],
    )

# 14. ChangeRecord (137 legacy -> V4.1 field changes)
for i, ch in enumerate(DIFF["changes"], 1):
    target = ch["code"]
    r = ROW_BY.get(target)
    assert r is not None, target
    cid = "change:%04d" % i
    add_node(
        cid, "ChangeRecord", "%s · %s" % (target, ch["label"]),
        {"seq": i, "code": target, "field": ch["field"], "label": ch["label"],
         "old": ch.get("old"), "new": ch.get("new")},
        confidence="high", evidence=[r["screen"]],
        sources=["v4_diff.json#changes"],
    )

# ----------------------------------------------------------------------
# Build edges
# ----------------------------------------------------------------------
def add_edge(source, relation, target, evidence=None, confidence=None, properties=None, sources=None):
    assert relation in RELATION_META, relation
    assert source in node_by_id, source
    assert target in node_by_id, target
    if evidence is None:
        evidence = sorted(set(node_by_id[target]["evidence"]) | set(node_by_id[source]["evidence"]),
                          key=lambda x: int(x[1:]) if re.fullmatch(r"S\d+", str(x)) else 9999)
    assert evidence, (source, relation, target)
    assert set(evidence) <= SCREEN_SET, (source, relation, target, evidence)
    if confidence is None:
        confidence = "high"
    e = {
        "id": "v4e%04d" % (len(edges) + 1),
        "source": source, "relation": relation, "target": target,
        "confidence": confidence,
        "evidence": list(evidence),
        "properties": properties or {},
        "sources": sources or [SOURCE_TAG],
    }
    edges.append(e)
    return e

# --- document index edges
for s in SCREENS:
    add_edge(DRAWING_ID, "HAS_SHEET", "sheet:%s" % s["id"], evidence=[s["id"]], sources=["v4_circuits.json#screens"])
for f in FAMILY_META:
    ev = node_by_id["family:%s" % f["id"]]["evidence"]
    add_edge(DRAWING_ID, "HAS_FAMILY", "family:%s" % f["id"], evidence=ev, sources=["v4_circuits.json#meta.counts.family"])
for g in GROUPS:
    ev = node_by_id["section:%s" % g["id"]]["evidence"]
    add_edge(DRAWING_ID, "HAS_SECTION", "section:%s" % g["id"], evidence=ev, sources=["v4_circuits.json#groups"])
for b in BUS_DOMAIN_ORDER:
    n = node_by_id["domain:%s" % b]
    add_edge(DRAWING_ID, "HAS_VOLTAGE_DOMAIN", n["id"], evidence=n["evidence"], sources=["v4_circuits.json#rows.bus"])
for b in BUS_IDS:
    n = node_by_id[b]
    add_edge(DRAWING_ID, "HAS_MAIN_BUS", n["id"], evidence=n["evidence"], sources=["%s#03_主干设备与母线" % XLSX_NAME])
for d in DEVICES:
    if d["seq"] in EQUIPMENT_BY_SEQ:
        nid = EQUIPMENT_BY_SEQ[d["seq"]][0]
        n = node_by_id[nid]
        add_edge(DRAWING_ID, "HAS_EQUIPMENT", nid, evidence=n["evidence"], sources=["%s#03_主干设备与母线" % XLSX_NAME])
for r in ROWS:
    add_edge(DRAWING_ID, "HAS_CIRCUIT", "circuit:%s" % r["id"], evidence=[r["screen"]], sources=["v4_circuits.json#rows"])
for code in sorted(breaker_rows, key=natural_breaker):
    n = node_by_id["breaker:%s" % code]
    add_edge(DRAWING_ID, "HAS_BREAKER", n["id"], evidence=n["evidence"], sources=["v4_circuits.json#rows.breaker"])
for code in sorted(contactor_rows, key=natural_contactor):
    n = node_by_id["contactor:%s" % code]
    add_edge(DRAWING_ID, "HAS_CONTACTOR", n["id"], evidence=n["evidence"], sources=["v4_circuits.json#rows.contactor"])
for spec in [x for x in cable_rows]:
    n = node_by_id["cable:%s" % spec]
    add_edge(DRAWING_ID, "HAS_CABLE_SPEC", n["id"], evidence=n["evidence"], sources=["v4_circuits.json#rows.cable"])
for q in D["resolved_items"]:
    n = node_by_id["review:%s" % q["id"]]
    add_edge(DRAWING_ID, "HAS_REVIEW", n["id"], evidence=n["evidence"], sources=["v4_circuits.json#resolved_items"])
for i, ch in enumerate(DIFF["changes"], 1):
    n = node_by_id["change:%04d" % i]
    add_edge(DRAWING_ID, "HAS_CHANGE_RECORD", n["id"], evidence=n["evidence"], sources=["v4_diff.json#changes"])

# --- hierarchy: family -> section -> circuit -> subcode
for g in GROUPS:
    add_edge("family:%s" % g["family"], "CONTAINS_SECTION", "section:%s" % g["id"],
             evidence=node_by_id["section:%s" % g["id"]]["evidence"], sources=["v4_circuits.json#groups.family"])
for r in ROWS:
    add_edge("section:%s" % r["group"], "CONTAINS_CIRCUIT", "circuit:%s" % r["id"],
             evidence=[r["screen"]], sources=["v4_circuits.json#rows.group"])
for r in ROWS:
    for label in r.get("subcodes") or []:
        add_edge("circuit:%s" % r["id"], "HAS_SUBCODE", "subcode:%s" % label,
                 evidence=[r["screen"]], sources=["v4_circuits.json#rows.subcodes"])

# --- circuit attribute edges
for r in ROWS:
    cid = "circuit:%s" % r["id"]
    add_edge(cid, "ON_VOLTAGE_DOMAIN", "domain:%s" % r["bus"], evidence=[r["screen"]],
             confidence=r.get("confidence", "high"), properties={"source_field": "bus"}, sources=["v4_circuits.json#rows.bus"])
    if r.get("breaker"):
        add_edge(cid, "PROTECTED_BY", "breaker:%s" % r["breaker"], evidence=[r["screen"]],
                 confidence=r.get("confidence", "high"),
                 properties={"source_field": "breaker", "breaker_basis": r.get("breaker_basis")},
                 sources=["v4_circuits.json#rows.breaker"])
    for c in split_contactors(r.get("contactor")):
        add_edge(cid, "USES_CONTACTOR", "contactor:%s" % c, evidence=[r["screen"]],
                 confidence=r.get("confidence", "high"), properties={"source_field": "contactor"},
                 sources=["v4_circuits.json#rows.contactor"])
    if r.get("cable"):
        add_edge(cid, "USES_CABLE_SPEC", "cable:%s" % r["cable"], evidence=[r["screen"]],
                 confidence=r.get("confidence", "high"), properties={"source_field": "cable"},
                 sources=["v4_circuits.json#rows.cable"])
    # primary evidence
    add_edge(cid, "EVIDENCED_BY", "sheet:%s" % r["screen"], evidence=[r["screen"]],
             confidence=r.get("confidence", "high"),
             properties={"source_field": "screen", "evidence_role": "primary"},
             sources=["v4_circuits.json#rows.screen"])
# supplementary confirmation from S15 also_confirms
for s in SCREENS:
    for code in s.get("also_confirms", []):
        assert code in ROW_BY, code
        add_edge("circuit:%s" % code, "EVIDENCED_BY", "sheet:%s" % s["id"], evidence=[s["id"]],
                 confidence=ROW_BY[code].get("confidence", "high"),
                 properties={"source_field": "screens[].also_confirms", "evidence_role": "also_confirms"},
                 sources=["v4_circuits.json#screens"])
# circuit -> equipment
for code, eqid, basis in CIRCUIT_EQUIPMENT_LINKS:
    assert code in ROW_BY and eqid in node_by_id, (code, eqid)
    add_edge("circuit:%s" % code, "CONNECTS_EQUIPMENT", eqid, evidence=[ROW_BY[code]["screen"]],
             confidence=ROW_BY[code].get("confidence", "high"),
             properties={"basis": basis, "source_field": "curated"},
             sources=["03_主干设备与母线", "supplement"])

# --- supply: upstream, bus, equipment
for a, b, basis in UPSTREAM_LINKS:
    assert a in GROUP_BY and b in GROUP_BY, (a, b)
    ev = sorted(set(node_by_id["section:%s" % a]["evidence"]) | set(node_by_id["section:%s" % b]["evidence"]),
                key=lambda x: int(x[1:]))
    add_edge("section:%s" % a, "UPSTREAM_OF", "section:%s" % b, evidence=ev,
             confidence=("medium" if (a, b) == ("AC380-MAIN", "AUX") else "high"),
             properties={"basis": basis, "source_field": "groups[].path/desc"},
             sources=["v4_circuits.json#groups"])
for a, bid, role, basis in SECTION_BUS_LINKS:
    assert a in GROUP_BY and bid in node_by_id, (a, bid)
    add_edge("section:%s" % a, "CONNECTS_BUS", bid, evidence=node_by_id["section:%s" % a]["evidence"],
             confidence=("medium" if (a, bid) == ("AUX", "bus:AC380V-MAIN") else "high"),
             properties={"role": role, "basis": basis, "source_field": "groups[].path/desc + 03"},
             sources=["v4_circuits.json#groups", "%s#03_主干设备与母线" % XLSX_NAME])
for a, eqid, basis in SECTION_EQUIPMENT_LINKS:
    assert a in GROUP_BY and eqid in node_by_id, (a, eqid)
    ev = sorted(set(node_by_id["section:%s" % a]["evidence"]) | set(node_by_id[eqid]["evidence"]),
                key=lambda x: int(x[1:]))
    add_edge("section:%s" % a, "USES_EQUIPMENT", eqid, evidence=ev,
             properties={"basis": basis, "source_field": "groups[].path/desc + 03"},
             sources=["v4_circuits.json#groups", "%s#03_主干设备与母线" % XLSX_NAME])
for bid in BUS_IDS:
    b = node_by_id[bid]
    domain = {"AC380V": "domain:AC380V", "AC220V": "domain:AC220V", "DC24": "domain:DC24"}[b["properties"]["voltage"]]
    add_edge(bid, "AT_VOLTAGE", domain, evidence=b["evidence"], properties={"source_field": "03.voltage"},
             sources=["%s#03_主干设备与母线" % XLSX_NAME])

# --- evidence edges for MainBus / Equipment / ReviewItem
for bid in BUS_IDS:
    b = node_by_id[bid]
    for sid in b["evidence"]:
        add_edge(bid, "EVIDENCED_BY", "sheet:%s" % sid, evidence=[sid],
                 properties={"source_field": "03.图证", "evidence_role": "main_bus"}, sources=["%s#03_主干设备与母线" % XLSX_NAME])
for seq, (eqid, key) in EQUIPMENT_BY_SEQ.items():
    n = node_by_id[eqid]
    for sid in n["evidence"]:
        add_edge(eqid, "EVIDENCED_BY", "sheet:%s" % sid, evidence=[sid],
                 properties={"source_field": "03.图证", "evidence_role": "equipment"}, sources=["%s#03_主干设备与母线" % XLSX_NAME])
for q in D["resolved_items"]:
    qid = q["id"]
    rv = node_by_id["review:%s" % qid]
    for sid in q.get("screens", []):
        add_edge(rv["id"], "EVIDENCED_BY", "sheet:%s" % sid, evidence=[sid],
                 properties={"source_field": "resolved_items.screens", "evidence_role": "review"}, sources=["v4_circuits.json#resolved_items"])
    for code in review_circuits.get(qid, []):
        assert code in ROW_BY, (qid, code)
        add_edge(rv["id"], "ADDRESSES_CIRCUIT", "circuit:%s" % code, evidence=[ROW_BY[code]["screen"]],
                 properties={"source_field": "resolved_items title/detail"},
                 sources=["v4_circuits.json#resolved_items"])

# --- change records -> circuits
for i, ch in enumerate(DIFF["changes"], 1):
    nid = "change:%04d" % i
    r = ROW_BY[ch["code"]]
    add_edge(nid, "ON_CIRCUIT", "circuit:%s" % ch["code"], evidence=[r["screen"]],
             properties={"source_field": "v4_diff.changes"}, sources=["v4_diff.json#changes"])

# ----------------------------------------------------------------------
# Validate minimal graph invariants while building
# ----------------------------------------------------------------------
ids = [n["id"] for n in nodes]
assert len(ids) == len(set(ids)), "duplicate node id"
eids = [e["id"] for e in edges]
assert len(eids) == len(set(eids)), "duplicate edge id"
triples = [(e["source"], e["relation"], e["target"]) for e in edges]
assert len(triples) == len(set(triples)), "duplicate triple"
for e in edges:
    assert e["source"] in node_by_id and e["target"] in node_by_id, e
for n in nodes:
    assert n["evidence"], n["id"]
for e in edges:
    assert e["evidence"], e
    assert e["confidence"] in ("high", "medium")

node_counts = Counter(n["type"] for n in nodes)
edge_counts = Counter(e["relation"] for e in edges)

# ----------------------------------------------------------------------
# Write graph files
# ----------------------------------------------------------------------
OUT.mkdir(parents=True, exist_ok=True)

def write_jsonl(path, items):
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for x in items:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")

write_jsonl(OUT / "kg_nodes.jsonl", nodes)
write_jsonl(OUT / "kg_edges.jsonl", edges)

with (OUT / "kg_nodes.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "type", "name", "properties_json", "confidence", "evidence_json", "sources_json"])
    for n in nodes:
        w.writerow([n["id"], n["type"], n["name"], json.dumps(n["properties"], ensure_ascii=False),
                    n["confidence"], json.dumps(n["evidence"], ensure_ascii=False),
                    json.dumps(n["sources"], ensure_ascii=False)])
with (OUT / "kg_edges.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "source", "relation", "target", "confidence", "evidence_json", "properties_json", "sources_json"])
    for e in edges:
        w.writerow([e["id"], e["source"], e["relation"], e["target"], e["confidence"],
                    json.dumps(e["evidence"], ensure_ascii=False),
                    json.dumps(e["properties"], ensure_ascii=False),
                    json.dumps(e["sources"], ensure_ascii=False)])

with (OUT / "kg_triples.tsv").open("w", encoding="utf-8", newline="") as f:
    f.write("source\trelation\ttarget\n")
    for e in edges:
        f.write("%s\t%s\t%s\n" % (e["source"], e["relation"], e["target"]))

graph = {
    "directed": True,
    "multigraph": False,
    "graph": {"name": "WRT05-026-03 全电路知识图谱 V4.1 详细版", "version": "4.1-detail",
              "generated": D["meta"]["generated"]},
    "nodes": nodes,
    "links": edges,
}
(OUT / "kg_graph.json").write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")

# ----------------------------------------------------------------------
# Schema
# ----------------------------------------------------------------------
schema = {
    "name": "WRT05-026-03 全电路知识图谱 V4.1 详细版",
    "ontology_version": "kg_v4_1_detail_v1.0",
    "scope": "按 V4.1 人工复核版全量台账重构的实体—关系知识图谱：图纸/图幅 → 供电族/供电段/主母线/主干设备 → 回路 → 断路器/接触器/电缆规格/次段子码 → 图证，并附复核记录与旧版字段差异。",
    "source_of_truth": [
        "reports/全电路大观_V4/v4_circuits.json（102 回路 / 20 供电段 / 15 图幅 / 13 复核记录）",
        "reports/全电路大观_V4/v4_diff.json（137 条字段变更）",
        "reports/全电路大观_V4/WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx（03_主干设备与母线）",
    ],
    "id_conventions": {
        "Drawing": "drawing:WRT05-026-03",
        "Sheet": "sheet:S01 … sheet:S15",
        "SupplyFamily": "family:<family_id>",
        "SupplySection": "section:<group_id>",
        "PowerDomain": "domain:<bus value>",
        "MainBus": "bus:<code>",
        "Equipment": "equipment:<key>",
        "Circuit": "circuit:<code>",
        "Breaker": "breaker:<QF code>",
        "Contactor": "contactor:<K code>",
        "CableSpec": "cable:<spec>",
        "Subcode": "subcode:<label>",
        "ReviewItem": "review:Q-01 … review:Q-13",
        "ChangeRecord": "change:0001 … change:0137",
    },
    "node_types": {
        k: {
            "label": v["label"], "layer": v["layer"], "description": v["description"],
            "count": node_counts.get(k, 0),
        } for k, v in TYPE_META.items()
    },
    "relation_types": {
        k: {
            "label": v[0], "layer": v[1], "description": v[2],
            "from": RELATION_ENDPOINTS[k][0], "to": RELATION_ENDPOINTS[k][1],
            "count": edge_counts.get(k, 0),
        } for k, v in RELATION_META.items()
    },
    "layers": {
        "document": "图纸 / 图幅 / 目录索引",
        "supply": "供电族 → 供电段 → 供电域 / 主母线 / 主干设备",
        "circuit": "102 条回路与次段子码",
        "component": "断路器 / 接触器 / 电缆规格",
        "equipment": "主干设备（变压器、变换器、UPS、电池组、保护元件）",
        "audit": "复核记录与旧版字段差异",
        "evidence": "图证关系",
    },
    "evidence_model": {
        "evidence": "节点 / 边上的 Sxx 图幅编号，均在 15 张图幅（S01–S15）内；图幅节点指向 screens/Sxx.png。",
        "evidence_role": "EVIDENCED_BY 的 properties.evidence_role：primary（102 回路主图证）、also_confirms（4 条 S15 补充确认）、main_bus（16）、equipment（15）、review（26）。",
        "locator": "Circuit.properties.locator 给出图幅内位置描述；其余节点通过 03 图证列或分组路径定位。",
        "scope": "整理层关系的 evidence 取相关端点图幅的并集（例如 G01–G09→变换器边带 S08–S13）；它是关联图幅集合，不是最小充分证据。Circuit 的 evidence 才是精确的 row.screen=[Sxx]。",
        "confidence": "high / medium；Circuit 沿用 V4.1 源的 confidence；边 generally high=直读/可回溯整理，medium=沿用 medium 回路或推定（AUX→AC380V 主母线 2 条边按 medium 标注）。",
    },
    "notes": [
        "本图谱不是新的识别版本；它是对 V4.1 人工复核台账的实体—关系化重构。",
        "UPSTREAM_OF / CONNECTS_BUS / USES_EQUIPMENT / CONNECTS_EQUIPMENT 是依据 V4.1 供电段 path/desc 与 03 主干设备表整理的阅读层关系，不改变台账事实。AUX→AC380V 主母线归属为推定（2 条边 medium）；其余整理层边为可回溯整理。",
        "137 条 ChangeRecord 只覆盖 V4.1 旧版差异的 6 个业务字段（name/power/cable/breaker/rating_a/contactor），不含 confidence 等元数据变化；旧 rated_current_a 为字符串，新 rating_a 为整数。",
        "03 的 FA-10 行没有独立 Equipment 节点，由同名 circuit:FA-10 承接；03 的 16 行 = 7 保护类 breaker + 2 接触器 + 7 Equipment + FA-10 回路。",
        "断路器按编号归并：QF83 原图重号（P-44 20A / P-77 10A）；接触器 KM36、K40 原图重号；次段子码按原图错位保留。",
        "4 条未编号备用回路（SP-01～SP-04）在 V4.1 中未给电缆规格；图谱不制造 CableSpec 节点。",
        "P-105→QFC NSX50N 为唯一跨图推断（medium）；其余 breaker 为 direct。",
        "开放待确认 0 项；复核记录 13 项全部为已解决 / 已确认。",
    ],
}
(OUT / "kg_schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")

# ----------------------------------------------------------------------
# Supplement transcript (for audit / reproducibility)
# ----------------------------------------------------------------------
supplement = {
    "note": "本文件仅记录在原始 V4.1 字段之外做出的可回溯阅读层映射；不引入新的电气事实。",
    "main_devices": DEVICES,
    "main_buses": BUSES,
    "upstream_links": [{"from": "section:%s" % a, "to": "section:%s" % b, "basis": c} for a, b, c in UPSTREAM_LINKS],
    "section_bus_links": [{"from": "section:%s" % a, "to": b, "role": r, "basis": c} for a, b, r, c in SECTION_BUS_LINKS],
    "section_equipment_links": [{"from": "section:%s" % a, "to": b, "basis": c} for a, b, c in SECTION_EQUIPMENT_LINKS],
    "circuit_equipment_links": [{"from": "circuit:%s" % a, "to": b, "basis": c} for a, b, c in CIRCUIT_EQUIPMENT_LINKS],
    "review_circuit_links": {k: ["circuit:%s" % c for c in v] for k, v in review_circuits.items()},
    "review_link_note": "按复核标题 / 正文提到的回路编号映射；Q-12 取其所列 3 张图幅中 phase_label=null 的回路（16 条）；Q-09 为 QF47 跳号，无回路节点。",
    "unlinked_cable_circuits": no_cable_rows,
}
(OUT / "v4_supplement.json").write_text(json.dumps(supplement, ensure_ascii=False, indent=2), encoding="utf-8")

# ----------------------------------------------------------------------
# Stats
# ----------------------------------------------------------------------
parent_circuits_with_subcode = [r["id"] for r in ROWS if r.get("subcodes")]
source_hashes = {p.name: sha256_file(p) for p in [REPORT / "v4_circuits.json", REPORT / "v4_diff.json", REPORT / XLSX_NAME]}
stats = {
    "graph": "WRT05-026-03 全电路知识图谱 V4.1 详细版",
    "ontology_version": "kg_v4_1_detail_v1.0",
    "generated": D["meta"]["generated"],
    "source_hashes": source_hashes,
    "nodes": len(nodes),
    "edges": len(edges),
    "nodes_by_type": {k: node_counts.get(k, 0) for k in NODE_ORDER},
    "edges_by_relation": {k: edge_counts.get(k, 0) for k in RELATION_ORDER},
    "circuits": {
        "total": len(ROWS), "with_breaker": sum(1 for r in ROWS if r.get("breaker")),
        "breaker_direct": sum(1 for r in ROWS if r.get("breaker_basis") == "direct"),
        "breaker_inferred": sum(1 for r in ROWS if r.get("breaker_basis") == "inferred"),
        "no_breaker": sum(1 for r in ROWS if not r.get("breaker")),
        "distinct_breakers": len(breaker_rows), "breaker_protection_edges": edge_counts["PROTECTED_BY"],
        "contactor_records": sum(1 for r in ROWS if r.get("contactor")), "contactor_edges": edge_counts["USES_CONTACTOR"],
        "distinct_contactors": len(contactor_rows), "distinct_cables": len(cable_rows),
        "cable_edges": edge_counts["USES_CABLE_SPEC"], "without_cable": len(no_cable_rows),
        "with_power": sum(1 for r in ROWS if r.get("power")),
        "with_subcode": len(parent_circuits_with_subcode),
        "subcodes": node_counts.get("Subcode", 0),
        "groups": len(GROUPS), "sheets": len(SCREENS),
        "kinds": dict(Counter(r["kind"] for r in ROWS)),
        "buses": dict(Counter(r["bus"] for r in ROWS)),
        "states": dict(Counter(r["state"] for r in ROWS)),
        "confidence": dict(Counter(r.get("confidence") for r in ROWS)),
        "with_phase": sum(1 for r in ROWS if r.get("phase_label")),
        "review": {"resolved": len(D["resolved_items"]), "open": len(D["open_items"])},
        "changes": {"total": len(DIFF["changes"]), "fields": {k: v["changed"] for k, v in DIFF["summary"]["fields"].items()}},
    },
    "quality": {
        "note": "所有计数由生成脚本从 v4_circuits.json / v4_diff.json / 03 主设备表直接计算；详细校验见 kg_validation_report.md。",
        "no_dangling_edges": True, "no_duplicate_ids": True, "no_duplicate_triples": True,
        "all_nodes_have_evidence": True, "all_edges_have_evidence": True,
    },
}
(OUT / "kg_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

print("nodes", len(nodes), "edges", len(edges))
print("node_counts", dict(node_counts))
print("edge_counts", dict(edge_counts))
print("out", OUT)
