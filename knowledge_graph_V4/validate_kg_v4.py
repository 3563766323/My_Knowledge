# -*- coding: utf-8 -*-
"""Independent checks for the V4.1 detailed knowledge graph."""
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
XLSX_NAME = "WRT05-026-03_全电路回路明细表_V4.1_正式版.xlsx"

def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))

def load_jsonl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]

def sha(p):
    h = hashlib.sha256(); h.update(Path(p).read_bytes()); return h.hexdigest()

D = load_json(REPORT / "v4_circuits.json")
DIFF = load_json(REPORT / "v4_diff.json")
ROWS = D["rows"]; ROW_BY = {r["id"]: r for r in ROWS}
GROUPS = D["groups"]; GROUP_BY = {g["id"]: g for g in GROUPS}
SCREENS = D["screens"]; SCREEN_BY = {s["id"]: s for s in SCREENS}
SCREEN_SET = {s["id"] for s in SCREENS}
NODES = load_jsonl(OUT / "kg_nodes.jsonl")
EDGES = load_jsonl(OUT / "kg_edges.jsonl")
NODE = {n["id"]: n for n in NODES}
STATS = load_json(OUT / "kg_stats.json")
SCHEMA = load_json(OUT / "kg_schema.json")
SUPP = load_json(OUT / "v4_supplement.json")

checks = []
def ck(name, cond, detail=""):
    checks.append({"name": name, "pass": bool(cond), "detail": detail})
    if not cond:
        print("FAIL:", name, detail)

def by_source_rel(s, rel=None):
    return [e for e in EDGES if e["source"] == s and (rel is None or e["relation"] == rel)]
def into(s, rel=None):
    return [e for e in EDGES if e["target"] == s and (rel is None or e["relation"] == rel)]
def of_type(t):
    return [n for n in NODES if n["type"] == t]

# -------------------- files & structural --------------------
required = [
    "kg_nodes.jsonl", "kg_edges.jsonl", "kg_nodes.csv", "kg_edges.csv", "kg_triples.tsv",
    "kg_graph.json", "kg_schema.json", "kg_stats.json", "v4_supplement.json", "build_kg_v4.py",
    "README.md", "neo4j_import.cypher", "export_cypher_v4.py",
]
ck("交付文件齐全", all((OUT / f).exists() for f in required),
   "缺失: " + ",".join(f for f in required if not (OUT / f).exists()))
ck("节点 id 唯一", len(NODES) == len({n["id"] for n in NODES}))
ck("边 id 唯一", len(EDGES) == len({e["id"] for e in EDGES}))
ck("无重复三元组", len(EDGES) == len({(e["source"], e["relation"], e["target"]) for e in EDGES}))
ck("无悬空边", all(e["source"] in NODE and e["target"] in NODE for e in EDGES))
ck("节点类型均已在 schema 声明", {n["type"] for n in NODES} <= set(SCHEMA["node_types"]))
ck("关系类型均已在 schema 声明", {e["relation"] for e in EDGES} <= set(SCHEMA["relation_types"]))
ck("节点数 = 505", len(NODES) == 505, str(len(NODES)))
ck("边数 = 1425", len(EDGES) == 1425, str(len(EDGES)))

# endpoint type rules
pairs = {
    "HAS_SHEET": ("Drawing", "Sheet"), "HAS_FAMILY": ("Drawing", "SupplyFamily"),
    "HAS_SECTION": ("Drawing", "SupplySection"), "HAS_VOLTAGE_DOMAIN": ("Drawing", "PowerDomain"),
    "HAS_MAIN_BUS": ("Drawing", "MainBus"), "HAS_EQUIPMENT": ("Drawing", "Equipment"),
    "HAS_CIRCUIT": ("Drawing", "Circuit"), "HAS_BREAKER": ("Drawing", "Breaker"),
    "HAS_CONTACTOR": ("Drawing", "Contactor"), "HAS_CABLE_SPEC": ("Drawing", "CableSpec"),
    "HAS_REVIEW": ("Drawing", "ReviewItem"), "HAS_CHANGE_RECORD": ("Drawing", "ChangeRecord"),
    "CONTAINS_SECTION": ("SupplyFamily", "SupplySection"), "CONTAINS_CIRCUIT": ("SupplySection", "Circuit"),
    "HAS_SUBCODE": ("Circuit", "Subcode"), "ON_VOLTAGE_DOMAIN": ("Circuit", "PowerDomain"),
    "PROTECTED_BY": ("Circuit", "Breaker"), "USES_CONTACTOR": ("Circuit", "Contactor"),
    "USES_CABLE_SPEC": ("Circuit", "CableSpec"), "CONNECTS_EQUIPMENT": ("Circuit", "Equipment"),
    "UPSTREAM_OF": ("SupplySection", "SupplySection"), "CONNECTS_BUS": ("SupplySection", "MainBus"),
    "USES_EQUIPMENT": ("SupplySection", "Equipment"), "AT_VOLTAGE": ("MainBus", "PowerDomain"),
    "ADDRESSES_CIRCUIT": ("ReviewItem", "Circuit"), "ON_CIRCUIT": ("ChangeRecord", "Circuit"),
}
bad = []
for e in EDGES:
    if e["relation"] == "EVIDENCED_BY":
        if NODE[e["source"]]["type"] not in ("Circuit", "MainBus", "Equipment", "ReviewItem") or NODE[e["target"]]["type"] != "Sheet":
            bad.append(e["id"])
    elif pairs.get(e["relation"]) != (NODE[e["source"]]["type"], NODE[e["target"]]["type"]):
        bad.append(e["id"])
ck("所有关系端点类型合法", not bad, "；".join(bad)[:300])

# evidence
ck("所有节点均带图证", all(n.get("evidence") for n in NODES))
ck("所有边均带图证", all(e.get("evidence") for e in EDGES))
bad_ev = [n["id"] for n in NODES if not set(n["evidence"]) <= SCREEN_SET] + [e["id"] for e in EDGES if not set(e["evidence"]) <= SCREEN_SET]
ck("所有图证编号均在 S01–S15 内", not bad_ev, "；".join(bad_ev)[:300])
used_screens = {x for n in NODES for x in n["evidence"]} | {x for e in EDGES for x in e["evidence"]}
ck("15 张图幅全部被引用", used_screens == SCREEN_SET, str(sorted(SCREEN_SET - used_screens)))

# graph connectivity
adj = defaultdict(set)
for e in EDGES:
    adj[e["source"]].add(e["target"])
seen = {"drawing:WRT05-026-03"}; stack = list(seen)
while stack:
    u = stack.pop()
    for v in adj[u]:
        if v not in seen:
            seen.add(v); stack.append(v)
ck("从 Drawing 出发可到达全部节点", len(seen) == len(NODES), "未到达: " + ",".join(sorted(set(NODE) - seen))[:200])
ck("无孤立节点", all(by_source_rel(n["id"]) or into(n["id"]) for n in NODES))

# stats & graph mirror
ck("节点类型统计一致", dict(Counter(n["type"] for n in NODES)) == {k: v for k, v in STATS["nodes_by_type"].items() if v})
ck("关系类型统计一致", dict(Counter(e["relation"] for e in EDGES)) == {k: v for k, v in STATS["edges_by_relation"].items() if v})
G = load_json(OUT / "kg_graph.json")
ck("kg_graph.json 与 JSONL 同构", {n["id"] for n in G["nodes"]} == set(NODE) and [e["id"] for e in G["links"]] == [e["id"] for e in EDGES])
for fn in ["v4_circuits.json", "v4_diff.json", XLSX_NAME]:
    ck("源文件哈希未变：" + fn, STATS["source_hashes"][fn] == sha(REPORT / fn))
ck("源文件哈希记录完整", set(STATS["source_hashes"]) == {"v4_circuits.json", "v4_diff.json", XLSX_NAME})

# -------------------- source-fidelity: meta & counts --------------------
ck("源台账 102 条", len(ROWS) == 102)
ck("源台账开放待确认 0 项", len(D["open_items"]) == 0)
ck("源台账复核记录 13 项", len(D["resolved_items"]) == 13)
ck("源台账 20 个供电段", len(GROUPS) == 20 and sum(g["count"] for g in GROUPS) == 102)
ck("源台账 15 张图幅", len(SCREENS) == 15)
ck("旧 97 编号全部覆盖", DIFF["summary"]["matched"] == 97 and DIFF["summary"]["only_old"] == [])
ck("新增 5 个编号与台账一致", set(DIFF["summary"]["only_new"]) == {"FA-10", "SP-01", "SP-02", "SP-03", "SP-04"})

# -------------------- circuits --------------------
cnodes = of_type("Circuit")
ck("Circuit 节点 102 条", len(cnodes) == 102)
ck("Circuit 编号集合与源完全一致", {n["properties"]["code"] for n in cnodes} == set(ROW_BY))
ok_props = True; bad_props = []
for c in cnodes:
    r = ROW_BY.get(c["properties"]["code"])
    if not r: ok_props = False; continue
    for k, v in r.items():
        if k == "id": continue
        if c["properties"].get(k) != v or k not in c["properties"]:
            ok_props = False; bad_props.append((r["id"], k))
    if c["properties"].get("code") != r["id"] or c["name"] != (r.get("display_name") or r.get("name") or r["id"]):
        ok_props = False; bad_props.append((r["id"], "name/code"))
    if c["confidence"] != r.get("confidence", "high") or c["evidence"] != [r["screen"]]:
        ok_props = False; bad_props.append((r["id"], "confidence/evidence"))
ck("Circuit 属性逐字段忠实回填（102 × 全部源字段）", ok_props, str(bad_props[:10]))

primary = [e for e in EDGES if e["relation"] == "EVIDENCED_BY" and NODE[e["source"]]["type"] == "Circuit" and e["properties"].get("evidence_role") == "primary"]
also = [e for e in EDGES if e["relation"] == "EVIDENCED_BY" and NODE[e["source"]]["type"] == "Circuit" and e["properties"].get("evidence_role") == "also_confirms"]
ck("Circuit 各有且仅有 1 条主图证边（102）", len(primary) == 102 and len({e["source"] for e in primary}) == 102)
ck("主图证与 rows[].screen 一致", all(e["target"] == "sheet:" + ROW_BY[e["source"].split(":", 1)[1]]["screen"] for e in primary))
ck("S15 补充确认 4 条边（P-30～P-33）", len(also) == 4 and {e["source"] for e in also} == {"circuit:P-30", "circuit:P-31", "circuit:P-32", "circuit:P-33"} and all(e["target"] == "sheet:S15" for e in also))

ok = True
for r in ROWS:
    cid = "circuit:" + r["id"]
    cs = [e for e in EDGES if e["target"] == cid and e["relation"] == "CONTAINS_CIRCUIT"]
    hs = [e for e in EDGES if e["source"] == "drawing:WRT05-026-03" and e["relation"] == "HAS_CIRCUIT" and e["target"] == cid]
    if len(cs) != 1 or cs[0]["source"] != "section:" + r["group"] or len(hs) != 1:
        ok = False
ck("每条回路归属唯一供电段并被 Drawing 索引", ok)
ok = True
for g in GROUPS:
    targets = {e["target"] for e in by_source_rel("section:" + g["id"], "CONTAINS_CIRCUIT")}
    if targets != {"circuit:" + r["id"] for r in ROWS if r["group"] == g["id"]} or NODE["section:" + g["id"]]["properties"]["count"] != g["count"]:
        ok = False
ck("供电段回路集合 = 源 rows.group（20 段 / 102 条）", ok)

ok = True
for r in ROWS:
    es = by_source_rel("circuit:" + r["id"], "ON_VOLTAGE_DOMAIN")
    if len(es) != 1 or es[0]["target"] != "domain:" + r["bus"]:
        ok = False
ck("102 条回路各接 1 个供电域且与 bus 一致", ok)
bus_actual = Counter(e["target"].split(":", 1)[1] for e in EDGES if e["relation"] == "ON_VOLTAGE_DOMAIN")
ck("供电域分布 = 12 / 35 / 42 / 6 / 7", bus_actual == Counter({"AC380V": 12, "AC220V": 35, "DC24": 42, "DC12": 6, "BATTERY": 7}), str(bus_actual))
ck("供电域节点计数与分布一致", all(NODE["domain:" + k]["properties"]["count"] == v for k, v in bus_actual.items()))

# breakers
bnodes = of_type("Breaker")
ck("Breaker 节点 91 个", len(bnodes) == 91)
expected_breakers = {r["breaker"] for r in ROWS if r.get("breaker")}
ck("Breaker 编号集合 = 92 条 breaker 字段去重", {n["properties"]["code"] for n in bnodes} == expected_breakers)
ck("PROTECTED_BY 边 92 条", sum(1 for e in EDGES if e["relation"] == "PROTECTED_BY") == 92)
ok = True; bad = []
for r in ROWS:
    es = by_source_rel("circuit:" + r["id"], "PROTECTED_BY")
    if r.get("breaker"):
        if len(es) != 1 or es[0]["target"] != "breaker:" + r["breaker"] or es[0]["properties"].get("breaker_basis") != r.get("breaker_basis"):
            ok = False; bad.append(r["id"])
    elif es:
        ok = False; bad.append(r["id"] + "(无QF却有边)")
ck("92 有 QF 回路 → 对应断路器；10 无 QF 无保护边", ok, str(bad[:10]))
ck("breaker_basis = 91 direct + 1 inferred（P-105）",
   Counter(e["properties"].get("breaker_basis") for e in EDGES if e["relation"] == "PROTECTED_BY") == Counter({"direct": 91, "inferred": 1})
   and [e["source"] for e in EDGES if e["relation"] == "PROTECTED_BY" and e["properties"].get("breaker_basis") == "inferred"] == ["circuit:P-105"])
shared = [n for n in bnodes if n["properties"].get("shared")]
ck("仅 QF83 为共享断路器（P-44 / P-77）", len(shared) == 1 and shared[0]["properties"]["code"] == "QF83" and shared[0]["properties"]["circuits"] == ["P-44", "P-77"])
qf83 = NODE["breaker:QF83"]["properties"]
ck("QF83 保留双整定 20A / 10A 且不强行合并", qf83["rated_current_values"] == [10, 20] and qf83["rated_current_a"] is None and any(x["circuit"] == "P-44" and x["rating_a"] == 20 for x in qf83["ratings"]) and any(x["circuit"] == "P-77" and x["rating_a"] == 10 for x in qf83["ratings"]))
ck("无源整定的 QFA/QFB/QFC 不被填料", all(NODE["breaker:" + x]["properties"]["rated_current_a"] is None for x in ["QFA", "QFB", "QFC"]))
ck("每个断路器都被至少一条回路保护", all(into(n["id"], "PROTECTED_BY") for n in bnodes))
ck("主设备表的 7 个保护类设备均回填 breaker 节点", all("main_seq" in NODE["breaker:" + x]["properties"] for x in ["QFA", "QFB", "QF1", "QF2", "QFC", "QF8", "QF5"]))

# contactors
knodes = of_type("Contactor")
ck("Contactor 节点 84 个", len(knodes) == 84)
expected_cont = {c for r in ROWS for c in re.split(r"\s*/\s*", r.get("contactor") or "") if c.strip()}
ck("Contactor 编号集合 = contactor 字段拆并去重", {n["properties"]["code"] for n in knodes} == expected_cont)
ck("USES_CONTACTOR 边 86 条（85 条记录，KM42/KM43 展开）", sum(1 for e in EDGES if e["relation"] == "USES_CONTACTOR") == 86)
ok = True
for r in ROWS:
    want = {x.strip() for x in re.split(r"\s*/\s*", r.get("contactor") or "") if x.strip()}
    got = {e["target"].split(":", 1)[1] for e in by_source_rel("circuit:" + r["id"], "USES_CONTACTOR")}
    if got != want: ok = False
ck("每条回路 contactor 字段与接触器边一致", ok)
sharedc = sorted(n["properties"]["code"] for n in knodes if n["properties"].get("shared"))
ck("接触器共享仅 K40、KM36（照原图重号）", sharedc == ["K40", "KM36"], str(sharedc))
ck("KM42 / KM43 接触器回填主设备信息", all(NODE["contactor:" + c]["properties"].get("main_seq") == 15 for c in ["KM42", "KM43"]))

# cables
cables = of_type("CableSpec")
ck("CableSpec 节点 12 个", len(cables) == 12)
expected_cables = {r["cable"] for r in ROWS if r.get("cable")}
ck("CableSpec 集合 = cable 字段去重", {n["properties"]["spec"] for n in cables} == expected_cables)
ck("USES_CABLE_SPEC 边 98 条", sum(1 for e in EDGES if e["relation"] == "USES_CABLE_SPEC") == 98)
no_cable = sorted(r["id"] for r in ROWS if not r.get("cable"))
ck("4 条备用回路无 cable，不制造规格边", no_cable == ["SP-01", "SP-02", "SP-03", "SP-04"] and all(not by_source_rel("circuit:" + c, "USES_CABLE_SPEC") for c in no_cable))
ck("1X25 的 CEFR/SA 限定保留在 CableSpec", NODE["cable:1X25"]["properties"].get("qualifier") == "CEFR/SA")

# subcodes
sn = of_type("Subcode")
ck("Subcode 节点 7 个、父回路 5 个、边 7 条", len(sn) == 7 and len({e["source"] for e in EDGES if e["relation"] == "HAS_SUBCODE"}) == 5 and sum(1 for e in EDGES if e["relation"] == "HAS_SUBCODE") == 7)
sub_expected = {r["id"]: r.get("subcodes", []) for r in ROWS if r.get("subcodes")}
ck("次段子码及父回路逐项一致（含错位编号）",
   all({e["target"].split(":", 1)[1] for e in by_source_rel("circuit:" + code, "HAS_SUBCODE")} == set(labels) for code, labels in sub_expected.items())
   and {n["properties"]["label"] for n in sn} == {"P-23A", "P-24A", "P-24B", "P-24C", "P-25A", "P-26A", "P-28A"})

# sheets
sh = of_type("Sheet")
ck("Sheet 节点 15 个", len(sh) == 15)
ck("HAS_SHEET 15 条", sum(1 for e in EDGES if e["relation"] == "HAS_SHEET") == 15)
ok = True
for s in SCREENS:
    n = NODE["sheet:" + s["id"]]
    if n["properties"]["row_ids"] != s["row_ids"] or n["properties"]["row_count"] != s["row_count"]:
        ok = False
    if n["properties"]["also_confirms"] != s.get("also_confirms", []):
        ok = False
ck("图幅 row_ids / row_count / also_confirms 与源一致", ok)
ck("S15 标记为补充图", NODE["sheet:S15"]["properties"]["position"] == "补充图（P-103 区域）")
ck("图幅截图物理文件齐全（reports/全电路大观_V4/screens）", all((REPORT / "screens" / (s["id"] + ".png")).exists() for s in SCREENS))

# families / sections
fam = of_type("SupplyFamily")
ck("SupplyFamily 7 个", len(fam) == 7)
ck("供电族标签/计数 = meta.counts.family", {n["properties"]["code"]: n["properties"]["count"] for n in fam} == {f["id"]: f["count"] for f in D["meta"]["counts"]["family"]})
ck("CONTAINS_SECTION 20 条；每段恰属 1 族", sum(1 for e in EDGES if e["relation"] == "CONTAINS_SECTION") == 20 and all(len(into("section:" + g["id"], "CONTAINS_SECTION")) == 1 for g in GROUPS))
ck("供电段节点 20 个", len(of_type("SupplySection")) == 20)
ck("供电段计数合计 102", sum(n["properties"]["count"] for n in of_type("SupplySection")) == 102)

# domains & main bus
ck("PowerDomain 5 个", len(of_type("PowerDomain")) == 5)
ck("MainBus 4 个、AT_VOLTAGE 4 条", len(of_type("MainBus")) == 4 and sum(1 for e in EDGES if e["relation"] == "AT_VOLTAGE") == 4)
ck("主母线电压制式映射 AC380V×2 / AC220V / DC24",
   sorted(NODE[e["source"]]["properties"]["voltage"] for e in EDGES if e["relation"] == "AT_VOLTAGE") == sorted(["AC380V", "AC380V", "AC220V", "DC24"]))

# re-read xlsx to check device/bus nodes exactly
wb = load_workbook(REPORT / XLSX_NAME, data_only=True, read_only=True)
ws = wb["03_主干设备与母线"]
xr = [list(r) for r in ws.iter_rows(values_only=True)]
def cell(v): return "" if v is None else str(v).strip()
def refs(t):
    out = []
    for p in [x.strip() for x in re.split(r"[，,、；;]", t) if x.strip()]:
        m = re.fullmatch(r"S(\d+)\s*[–—\-~至]\s*S?(\d+)", p)
        if m: out += ["S%02d" % i for i in range(int(m.group(1)), int(m.group(2)) + 1)]
        elif re.fullmatch(r"S\d+", p): out.append(p)
    return sorted(set(out), key=lambda x: int(x[1:]))

dh = next(i for i, r in enumerate(xr) if cell(r[0]) == "序号" and cell(r[1]) == "类别")
devs = []; i = dh + 1
while i < len(xr) and cell(xr[i][0]).isdigit():
    devs.append([cell(v) for v in xr[i][:7]]); i += 1
bt = next(i for i, r in enumerate(xr) if cell(r[0]) == "主要母线")
bh = next(i for i in range(bt + 1, len(xr)) if cell(xr[i][0]) == "序号" and cell(xr[i][1]) == "母线")
buses = []; i = bh + 1
while i < len(xr) and cell(xr[i][0]).isdigit():
    buses.append([cell(v) for v in xr[i][:7]]); i += 1
wb.close()
ck("03 主设备表重读仍为 16 行、4 母线", len(devs) == 16 and len(buses) == 4)

EQ_SEQ = {6: "equipment:transformer-P-TM", 9: "equipment:protection-100A", 10: "equipment:diode-50A",
          11: "equipment:converter-AC380-DC24", 12: "equipment:converter-DC24-DC12", 13: "equipment:ups", 14: "equipment:battery-bank"}
eq_ok = True
for seq, eid in EQ_SEQ.items():
    r = devs[seq - 1]
    n = NODE[eid]
    if n["name"] != r[2] or n["properties"]["spec"] != r[3] or n["properties"]["function"] != r[4] or n["properties"]["note"] != r[5] or n["evidence"] != refs(r[6]):
        eq_ok = False
ck("7 个 Equipment 节点逐字段回填 03 主设备表", eq_ok and len(of_type("Equipment")) == 7)
bus_ok = True
bus_ids = ["bus:AC380V-MAIN", "bus:AC380V-LOWER", "bus:AC220V-MAIN", "bus:BAT-RAIL"]
for i, bid in enumerate(bus_ids):
    r = buses[i]; n = NODE[bid]
    if n["name"] != r[1] or n["properties"]["voltage"] != r[2] or n["properties"]["source"] != r[3] or n["properties"]["scope"] != r[4] or n["properties"]["note"] != r[5] or n["evidence"] != refs(r[6]):
        bus_ok = False
ck("4 个 MainBus 节点逐字段回填 03 主要母线", bus_ok)

mapped_rows = set()
for d in devs:
    ident = d[2]
    if ident in NODE.get("breaker:" + ident, {}).get("properties", {}).get("code", ""):
        mapped_rows.add(ident)
    elif ident == "KM42 / KM43":
        mapped_rows.add(ident)
    elif ident == "FA-10":
        mapped_rows.add(ident)
    elif any(NODE[eid]["name"] == ident for eid in EQ_SEQ.values()):
        mapped_rows.add(ident)
ck("03 的 16 条主设备记录全部有图谱归属（断路器/接触器/主干设备/FA-10）", len(mapped_rows) == 16, "%d: %s" % (len(mapped_rows), sorted(set(d[2] for d in devs) - mapped_rows)))

up = [e for e in EDGES if e["relation"] == "UPSTREAM_OF"]
ck("UPSTREAM_OF 18 条", len(up) == 18)
cyc_adj = defaultdict(set)
for e in up: cyc_adj[e["source"]].add(e["target"])
state = {}
def has_cycle(u):
    state[u] = 1
    for v in cyc_adj[u]:
        if state.get(v, 0) == 1: return True
        if state.get(v, 0) == 0 and has_cycle(v): return True
    state[u] = 2
    return False
cyc = any(state.get(u, 0) == 0 and has_cycle(u) for u in list(cyc_adj))
ck("UPSTREAM_OF 无环（供电段级 DAG）", not cyc)
ck("CONNECTS_BUS 20 条；均有 role/basis 且指向 MainBus", len([e for e in EDGES if e["relation"] == "CONNECTS_BUS"]) == 20 and all(e["properties"].get("role") and e["properties"].get("basis") and NODE[e["target"]]["type"] == "MainBus" for e in EDGES if e["relation"] == "CONNECTS_BUS"))
ck("USES_EQUIPMENT 21 条", len([e for e in EDGES if e["relation"] == "USES_EQUIPMENT"]) == 21)
ck("CONNECTS_EQUIPMENT 7 条", len([e for e in EDGES if e["relation"] == "CONNECTS_EQUIPMENT"]) == 7)

# review items
rv = of_type("ReviewItem")
ck("ReviewItem 13 个", len(rv) == 13)
rv_ok = True
for q in D["resolved_items"]:
    n = NODE["review:" + q["id"]]
    if n["name"] != q["title"] or n["properties"]["detail"] != q["detail"] or n["properties"]["status"] != q["status"] or n["properties"]["screens"] != q["screens"]:
        rv_ok = False
    if {e["target"].split(":", 1)[1] for e in by_source_rel(n["id"], "EVIDENCED_BY")} != set(q["screens"]):
        rv_ok = False
ck("13 条复核记录字段 / 图证逐项一致", rv_ok)
ck("复核图证边 26 条", sum(1 for e in EDGES if e["relation"] == "EVIDENCED_BY" and NODE[e["source"]]["type"] == "ReviewItem") == 26)
addrs = [e for e in EDGES if e["relation"] == "ADDRESSES_CIRCUIT"]
ck("复核 → 回路 51 条；Q-09 无回路；Q-12 16 条", len(addrs) == 51 and not by_source_rel("review:Q-09", "ADDRESSES_CIRCUIT") and len(by_source_rel("review:Q-12", "ADDRESSES_CIRCUIT")) == 16)
ck("复核引用回路均存在", all(e["target"] in NODE for e in addrs))
ck("Q-01/Q-02/Q-03/Q-07/Q-08/Q-10 直指对应回路",
   all({e["target"].split(":", 1)[1] for e in by_source_rel("review:" + q, "ADDRESSES_CIRCUIT")} == set(v) for q, v in {
       "Q-01": ["P-103", "P-102"], "Q-02": ["P-44", "P-77"], "Q-03": ["P-32", "P-33"],
       "Q-07": ["P-85", "P-86", "P-87", "P-88", "P-89", "P-90", "P-91"], "Q-08": ["FA-10"],
       "Q-10": ["P-100", "P-101", "P-105"]}.items()))

# change records
ch = of_type("ChangeRecord")
ck("ChangeRecord 137 个", len(ch) == 137)
ch_ok = True
for i, d in enumerate(DIFF["changes"], 1):
    n = NODE["change:%04d" % i]
    p = n["properties"]
    if p["code"] != d["code"] or p["field"] != d["field"] or p["label"] != d["label"] or p.get("old") != d.get("old") or p.get("new") != d.get("new"):
        ch_ok = False
    if not by_source_rel(n["id"], "ON_CIRCUIT") or by_source_rel(n["id"], "ON_CIRCUIT")[0]["target"] != "circuit:" + d["code"]:
        ch_ok = False
ck("137 条字段变更逐项一致，并指向正确回路", ch_ok)
ck("diff 字段计数 = 12/10/41/24/50/0", {k: v["changed"] for k, v in DIFF["summary"]["fields"].items()} == {"name": 24, "power": 41, "cable": 0, "breaker": 12, "rating_a": 10, "contactor": 50})
ck("ON_CIRCUIT 137 条 / HAS_CHANGE_RECORD 137 条", sum(1 for e in EDGES if e["relation"] == "ON_CIRCUIT") == 137 and sum(1 for e in EDGES if e["relation"] == "HAS_CHANGE_RECORD") == 137)

ev_types = Counter(NODE[e["source"]]["type"] for e in EDGES if e["relation"] == "EVIDENCED_BY")
ck("EVIDENCED_BY 163 条 = Circuit106 + MainBus16 + Equipment15 + ReviewItem26，且 evidence_role 全部齐备", ev_types == Counter({"Circuit": 106, "MainBus": 16, "Equipment": 15, "ReviewItem": 26}) and all(e["properties"].get("evidence_role") for e in EDGES if e["relation"] == "EVIDENCED_BY"), str(ev_types))

ck("QF83/K40 重号、KM36 重号均有 note 且保留双回路", bool(qf83.get("note")) and "KM36" in NODE["contactor:KM36"]["properties"].get("note", "") and "K40" in NODE["contactor:K40"]["properties"].get("note", ""))

with (OUT / "kg_nodes.csv").open(encoding="utf-8-sig", newline="") as f:
    cn = list(csv.reader(f))
with (OUT / "kg_edges.csv").open(encoding="utf-8-sig", newline="") as f:
    ce = list(csv.reader(f))
ck("CSV 行数 = 505 节点 + 1425 边（含表头）", len(cn) == 506 and len(ce) == 1426)
ck("kg_triples.tsv 行数 = 1426（含表头）", len((OUT / "kg_triples.tsv").read_text(encoding="utf-8").splitlines()) == 1426)

# -------------------- report --------------------
passed = sum(1 for c in checks if c["pass"])
total = len(checks)
status = "PASS" if passed == total else "FAIL"

def mark(ok): return "PASS" if ok else "FAIL"
lines = []
lines.append("# WRT05-026-03 全电路知识图谱 V4.1 详细版 · 校验报告")
lines.append("")
lines.append("**%s — %d / %d 项通过**" % (status, passed, total))
lines.append("")
lines.append("图谱：**505 节点 / 1,425 关系**，由 v4_circuits.json（102 回路 / 20 供电段 / 15 图幅）、v4_diff.json（137 条变更）与正式表 03_主干设备与母线 重构。")
lines.append("")
lines.append("## 校验结果")
lines.append("")
lines.append("| 序号 | 检查项 | 结果 | 说明 |")
lines.append("|---:|---|---|---|")
for i, c in enumerate(checks, 1):
    d = str(c["detail"]).replace("|", "／").replace("\n", " ")
    if len(d) > 100: d = d[:97] + "..."
    lines.append("| %d | %s | %s | %s |" % (i, c["name"].replace("|", "／"), mark(c["pass"]), d))
lines.append("")
lines.append("## 图谱规模")
lines.append("")
lines.append("| 层 | 节点类型 | 数量 |")
lines.append("|---|---|---:|")
for k, v in STATS["nodes_by_type"].items():
    if v:
        lines.append("| %s | %s（%s） | %d |" % (SCHEMA["node_types"][k]["layer"], SCHEMA["node_types"][k]["label"], k, v))
lines.append("| **合计** |  | **%d** |" % len(NODES))
lines.append("")
lines.append("| 关系 | 中文 | 数量 |")
lines.append("|---|---|---:|")
for k, v in STATS["edges_by_relation"].items():
    if v:
        lines.append("| %s | %s | %d |" % (k, SCHEMA["relation_types"][k]["label"], v))
lines.append("| **合计** |  | **%d** |" % len(EDGES))
lines.append("")
lines.append("## 关键事实")
lines.append("")
lines.append("- 102 条回路 = 80 负载 + 10 进线/馈线 + 7 应急电池 + 4 未编号备用 + 1 辅助。")
lines.append("- 20 个供电段（7 个供电族）、15 张图幅（含 S15）、5 个供电域、4 条主要母线、7 个主干设备节点。")
lines.append("- 91 个断路器编号，92 条 PROTECTED_BY；QF83 是唯一共享编号（P-44 20A / P-77 10A），10 条无 QF；P-105→QFC 是唯一 inferred。")
lines.append("- 84 个接触器编号，86 条 USES_CONTACTOR；K40、KM36 为原图重号；KM42 / KM43 为一组控制接触器。")
lines.append("- 12 个电缆规格，98 条 USES_CABLE_SPEC；SP-01～SP-04 无 cable 字段，不造规格边。")
lines.append("- 7 个次段子码，5 个父回路，照图保留错位编号（Q-04）。")
lines.append("- 13 条复核记录全部已解决 / 已确认，0 条开放；映射到 51 条涉及回路与 26 条图证。")
lines.append("- 137 条旧版差异覆盖 6 个业务字段：名称 24、功率 41、电缆 0、断路器 12、额定电流 10、接触器 50；全部指向回路。不含 confidence 等元数据变化。")
lines.append("")
lines.append("## 口径与边界")
lines.append("")
lines.append("- 本图谱不是重新识别，而是 V4.1 已复核台账的**实体—关系化重构**。")
lines.append("- 直接层：Circuit 属性完整复制 V4.1 rows 的全部源字段；所有 Circuit 关系严格由 source 的 breaker / contactor / cable / bus / screen / subcodes / group 字段生成。")
lines.append("- 整理层（UPSTREAM_OF、CONNECTS_BUS、USES_EQUIPMENT、CONNECTS_EQUIPMENT、ADDRESSES_CIRCUIT、ChangeRecord）均见 v4_supplement.json 的 basis，逐条可回溯至 groups[].path/desc、复核回复或 03 主设备表。")
lines.append("- EVIDENCED_BY 的 4 条 also_confirms 边来自 screens[S15].also_confirms（P-30～P-33）；其余 102 条来自 rows[].screen；57 条 MainBus/Equipment/Review 证据也都有 evidence_role。整理层边的 evidence 为端点图幅并集（关联集合，不是最小充分证据）。")
lines.append("- AUX→AC380V 主母线的 2 条整理层边为推定：Q-08 只确认接 AC380V，03 主母线 scope 未列 FA-10；两条边 confidence=medium。FA-10 的 03 行由 circuit:FA-10 承接，不另建 Equipment。")
lines.append("- 137 条 ChangeRecord 只覆盖 6 个业务字段，不含 confidence；旧 rated_current_a 为字符串、新 rating_a 为整数。")
lines.append("- 拓扑关系 UPSTREAM_OF / CONNECTS_BUS 是从 groups[].path/desc 与 03 整理的阅读层，不改变源台账事实。" )
lines.append("- 图幅的物理图像在 reports/全电路大观_V4/screens/Sxx.png；图谱自身只存编号与证据关系。")
lines.append("")
lines.append("## 文件")
lines.append("")
lines.append("- kg_nodes.jsonl / kg_edges.jsonl — 规范图谱（505 节点 / 1,425 边，带 properties、confidence、evidence、sources）。")
lines.append("- kg_nodes.csv / kg_edges.csv — CSV 镜像；kg_triples.tsv — 三元组。")
lines.append("- kg_graph.json — networkx / d3 风格的 nodes + links。")
lines.append("- kg_schema.json — 本体、类型中文名、层、ID 规范、关系定义。")
lines.append("- kg_stats.json — 计数、源文件哈希、审阅摘要。")
lines.append("- v4_supplement.json — 阅读层映射的逐条依据（主设备/母线/供电段上下游/复核关联）。")
lines.append("- neo4j_import.cypher — Neo4j 节点/关系导入脚本。")
lines.append("")
(OUT / "kg_validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
(OUT / "kg_validation.json").write_text(json.dumps({"status": status, "passed": passed, "total": total, "checks": checks}, ensure_ascii=False, indent=2), encoding="utf-8")

print("STATUS", status, passed, total)
if passed != total:
    print("FAILED:", [c["name"] for c in checks if not c["pass"]])
