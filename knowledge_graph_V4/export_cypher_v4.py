# -*- coding: utf-8 -*-
"""Export the V4.1 detailed KG to Neo4j Cypher (KGNode / typed relationships)."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
NODES = [json.loads(x) for x in (HERE / "kg_nodes.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
EDGES = [json.loads(x) for x in (HERE / "kg_edges.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
SCHEMA = json.loads((HERE / "kg_schema.json").read_text(encoding="utf-8"))


def lit(v):
    """Cypher literal for a scalar / flat list."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "[" + ", ".join(lit(x) for x in v) + "]"
    raise TypeError(type(v))


def flat_props(props):
    """Properties safe for SET n += map (no nested maps, no mixed lists)."""
    out = {}
    for k, v in props.items():
        if not isinstance(k, str) or not k.replace("_", "a").isalnum() or k[0].isdigit():
            continue
        if v is None:
            continue
        if isinstance(v, (str, bool, int, float)):
            out[k] = v
        elif isinstance(v, list) and all(isinstance(x, (str, bool, int, float)) for x in v):
            out[k] = v
    return out


def map_lit(d):
    return "{" + ", ".join("%s: %s" % (k, lit(v)) for k, v in d.items()) + "}"


def row_lit(node, include_props=True):
    flat = flat_props(node["properties"]) if include_props else {}
    bits = [
        "id: " + lit(node["id"]),
        "name: " + lit(node["name"]),
        "confidence: " + lit(node["confidence"]),
        "evidence: " + lit(node["evidence"]),
        "sources: " + lit(node["sources"]),
        "properties_json: " + lit(json.dumps(node["properties"], ensure_ascii=False)),
    ]
    if include_props:
        bits.append("props: " + map_lit(flat))
    return "{" + ", ".join(bits) + "}"


def edge_row_lit(e):
    bits = [
        "id: " + lit(e["id"]),
        "source: " + lit(e["source"]),
        "target: " + lit(e["target"]),
        "confidence: " + lit(e["confidence"]),
        "evidence: " + lit(e["evidence"]),
        "properties_json: " + lit(json.dumps(e["properties"], ensure_ascii=False)),
        "props: " + map_lit(flat_props(e["properties"])),
    ]
    return "{" + ", ".join(bits) + "}"


by_type = defaultdict(list)
for n in NODES:
    by_type[n["type"]].append(n)
by_rel = defaultdict(list)
for e in EDGES:
    by_rel[e["relation"]].append(e)

lines = []
lines.append("// ============================================================================")
lines.append("// WRT05-026-03 全电路知识图谱 V4.1 详细版 — Neo4j 导入脚本")
lines.append("// 505 nodes / 1,425 relationships")
lines.append("// Run: cypher-shell -u neo4j -p <password> -f neo4j_import.cypher")
lines.append("// Labels: KGNode + concrete type (Drawing, Sheet, SupplySection, Circuit, ...)")
lines.append("// Relationship types = ontology relation names (PROTECTED_BY, USES_CABLE_SPEC, ...)")
lines.append("// Per-node full data remains available as properties_json; flat scalar properties are set as Cypher props.")
lines.append("// IDs are deterministic; MERGE makes re-running safe.")
lines.append("// ============================================================================")
lines.append("")
lines.append("CREATE CONSTRAINT kg_v4_node_id IF NOT EXISTS FOR (n:KGNode) REQUIRE n.id IS UNIQUE;")
lines.append("CREATE INDEX kg_v4_node_type IF NOT EXISTS FOR (n:KGNode) ON (n.type);")
lines.append("")
lines.append("// ----------------------------------------------------------------------------")
lines.append("// 1. NODES — one UNWIND block per concrete label")
lines.append("// ----------------------------------------------------------------------------")
for typ in [k for k in SCHEMA["node_types"] if by_type.get(k)]:
    ns = by_type[typ]
    lines.append("")
    lines.append("// ---- %s (%d) ----" % (typ, len(ns)))
    lines.append("UNWIND [")
    for i, n in enumerate(ns):
        lines.append("  " + row_lit(n) + ("," if i < len(ns) - 1 else ""))
    lines.append("] AS row")
    lines.append("MERGE (n:KGNode:%s {id: row.id})" % typ)
    lines.append("SET n.type = '%s', n.name = row.name, n.confidence = row.confidence}" % typ)
    # fix the closing brace on the SET line below (kept simple above to avoid extra quoting)
    lines[-1] = "SET n.type = '%s', n.name = row.name, n.confidence = row.confidence," % typ
    lines.append("    n.evidence = row.evidence, n.sources = row.sources, n.properties_json = row.properties_json")
    lines.append("SET n += row.props;")

lines.append("")
lines.append("// ----------------------------------------------------------------------------")
lines.append("// 2. RELATIONSHIPS — one UNWIND block per relationship type")
lines.append("// ----------------------------------------------------------------------------")
for rel in [k for k in SCHEMA["relation_types"] if by_rel.get(k)]:
    es = by_rel[rel]
    lines.append("")
    lines.append("// ---- %s (%d) ----" % (rel, len(es)))
    lines.append("UNWIND [")
    for i, e in enumerate(es):
        lines.append("  " + edge_row_lit(e) + ("," if i < len(es) - 1 else ""))
    lines.append("] AS row")
    lines.append("MATCH (a:KGNode {id: row.source}), (b:KGNode {id: row.target})")
    lines.append("MERGE (a)-[r:%s {rel_id: row.id}]->(b)" % rel)
    lines.append("SET r.relation = '%s', r.confidence = row.confidence," % rel)
    lines.append("    r.evidence = row.evidence, r.properties_json = row.properties_json")
    lines.append("SET r += row.props;")

lines.append("")
lines.append("// ----------------------------------------------------------------------------")
lines.append("// 3. SANITY QUERIES (optional)")
lines.append("// ----------------------------------------------------------------------------")
lines.append("// MATCH (n:KGNode) RETURN n.type AS type, count(*) AS n ORDER BY n DESC;")
lines.append("// MATCH ()-[r]->() RETURN type(r) AS relation, count(*) AS n ORDER BY n DESC;")
lines.append("// MATCH (c:Circuit)-[:PROTECTED_BY]->(b:Breaker) WHERE c.code='P-65' RETURN c.name, b.code, b.rated_current_a;")
lines.append("// MATCH (x)-[:UPSTREAM_OF]->(y) RETURN x.code, y.code;")
lines.append("// MATCH (q:ReviewItem {code:'Q-02'})-[:ADDRESSES_CIRCUIT]->(c) RETURN q.code, c.code;")
lines.append("")

out = HERE / "neo4j_import.cypher"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote", out, out.stat().st_size, "bytes;", len(NODES), "nodes,", len(EDGES), "edges")
