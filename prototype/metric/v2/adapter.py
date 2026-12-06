"""Adapter of graph v2 for the metric (docs/graph/metric.md#adapter, docs/graph/v2.md).

A fact is a Statement, its source unit a Segment, and the slide of a segment the Slide that contains it.
"""

import json
import sys
from pathlib import Path

V2 = Path(__file__).resolve().parents[2] / "graph" / "v2"
sys.path.insert(0, str(V2))
import build_graph  # noqa: E402  (the builder defines how segments are cut from the extraction output)

FACT_LABEL = "Statement"
ROLES_WITH_VALUES = ("SUBJECT", "CONDITION")
VALUE_KEYS = ("operator", "value", "value_max", "unit")

# Segment ID -> slide number (menu), else the Storyline ID of the slide.
LOOKUP_QUERY = "MATCH (sl:Slide)-[:CONTAINS]->(g:Segment) RETURN g.id, coalesce(sl.number, sl.id)"

LINKS_QUERY = """
MATCH (s:Statement)
OPTIONAL MATCH (s)-[e:EVIDENCE]->(g:Segment)
OPTIONAL MATCH (sl:Slide)-[:CONTAINS]->(g)
RETURN s.id, g.id, e.quote, coalesce(sl.number, sl.id)
"""


def slide(node):
    return node["props"].get("number") or node["props"]["id"]


def adapt(nodes, rels, lookup):
    """Concepts: names of Concept nodes. Values: constraints on SUBJECT and CONDITION edges, attributed to
    their statement. Sources: the slide of every Segment, and every Slide the query returns itself."""
    concepts = [(n["props"]["name"], eid) for eid, n in nodes.items() if "Concept" in n["labels"]]
    values = [({k: r["props"][k] for k in VALUE_KEYS if k in r["props"]}, r["start"])
              for r in rels.values() if r["type"] in ROLES_WITH_VALUES and "operator" in r["props"]]
    sources = [(lookup[n["props"]["id"]], eid) for eid, n in nodes.items()
               if "Segment" in n["labels"] and n["props"]["id"] in lookup]
    sources += [(slide(n), eid) for eid, n in nodes.items() if "Slide" in n["labels"]]
    return {"concepts": concepts, "values": values, "sources": sources}


def unit_texts(extracted):
    _, segments = build_graph.load_structure(extracted, {})
    return {segment_id: segment["blocks"] for segment_id, segment in segments.items()}


def unmappable():
    return len(json.loads(build_graph.STATEMENTS.read_text(encoding="utf-8"))["not_mapped"])
