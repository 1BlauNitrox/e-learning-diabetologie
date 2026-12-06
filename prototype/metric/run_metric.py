"""Run the graph metric (docs/graph/metric.md) on one graph version loaded into Neo4j.

The question set, the matching, the scores and the provenance check are the same for every version.
Only the folder of a version differs. It holds:

- queries.cypher: one query per question, each under a header `// <id> start: <node id>` or
  `// <id> not answerable: <reason>`;
- adapter.py, with
  - FACT_LABEL: the label of the version's fact nodes;
  - LOOKUP_QUERY: rows (key, value) passed to adapt(), e.g. source unit ID -> slide number;
  - LINKS_QUERY: rows (fact ID, source unit ID, quote, slide) for every fact, with None where a link is missing;
  - adapt(nodes, rels, lookup): the three lists of a query result as (element, element ID of its node) pairs;
  - unit_texts(extracted): source unit ID -> text blocks, from the local extraction output;
  - unmappable(): the number of passages in the version's log, or None.

On its first run for a version, the script writes verdicts.json into the version folder: the Stage 3
sample with empty verdicts for both raters. An existing file is never overwritten.

The Neo4j connection is read from the environment or from a local .env file in the working directory:
NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD and, optionally, NEO4J_DATABASE.

Usage:
    python prototype/metric/run_metric.py prototype/metric/ketonkoerper.json prototype/metric/v2 \\
        data/extracted/ketonkoerper.json prototype/metric/v2/results.json [--covered 3.3,4.1]
"""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

LISTS = ("concepts", "values", "sources")
SAMPLE_SIZE = 30
VERDICTS = ("supported", "partially_supported", "not_supported")
RATERS = ("rater_1", "rater_2")
HEADER = re.compile(r"^//\s*([QN]\d{2})\s+(start|not answerable):\s*(.+?)\s*$")
NUMBER = re.compile(r"^[+-]?\d+(?:[.,]\d+)?$")
MAX_HOPS = 20


# Matching

def norm_text(text):
    """Unicode NFC, case folding, whitespace collapsed and trimmed."""
    return " ".join(unicodedata.normalize("NFC", str(text)).casefold().split())


def norm_value(value):
    """A number with a decimal comma or point becomes a float; anything else ("++", "positiv") is text."""
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    text = str(value).strip()
    return float(text.replace(",", ".")) if NUMBER.match(text) else norm_text(text)


def value_key(value):
    """Operator, value, upper end of a range and unit. Other properties (alt, approx) are not compared."""
    operator = value.get("operator")
    return (operator, norm_value(value.get("value")),
            norm_value(value.get("value_max")) if operator == "between" else None,
            norm_text(value["unit"]) if value.get("unit") else None)


def expected_keys(name, elements):
    """One set of accepted keys per expected element."""
    if name == "concepts":
        return [{norm_text(e["name"]), *(norm_text(v) for v in e.get("variants", []))} for e in elements]
    if name == "values":
        return [{value_key(e)} for e in elements]
    return [{str(e).strip()} for e in elements]


def returned_key(name, element):
    if name == "concepts":
        return norm_text(element)
    if name == "values":
        return value_key(element)
    return str(element).strip()


def ratio(part, whole):
    return part / whole if whole else 0.0


def f1(precision, recall):
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def score(expected, returned):
    """Recall, precision and F1 of one question.

    A list that is empty in the reference is not scored. Recall counts the expected elements that are
    matched, precision the returned elements that match; the question's figures use the summed counts
    of its scored lists. A query that returns nothing scores 0.
    """
    lists, totals = {}, {"E": 0, "R": 0, "T_expected": 0, "T_returned": 0}
    for name in LISTS:
        accepted = expected_keys(name, expected.get(name, []))
        if not accepted:
            continue
        got = {returned_key(name, element) for element in returned.get(name, [])}
        counts = {"E": len(accepted), "R": len(got),
                  "T_expected": sum(1 for keys in accepted if keys & got),
                  "T_returned": sum(1 for key in got if any(key in keys for keys in accepted))}
        lists[name] = {**counts, "recall": ratio(counts["T_expected"], counts["E"]),
                       "precision": ratio(counts["T_returned"], counts["R"])}
        for key in totals:
            totals[key] += counts[key]
    recall = ratio(totals["T_expected"], totals["E"])
    precision = ratio(totals["T_returned"], totals["R"])
    return {"lists": lists, "recall": recall, "precision": precision, "f1": f1(precision, recall)}


def matched(expected, returned_with_ids):
    """Node IDs of the returned elements that match an expected element (for hops)."""
    ids = set()
    for name in LISTS:
        accepted = expected_keys(name, expected.get(name, []))
        for element, node in returned_with_ids.get(name, []):
            if any(returned_key(name, element) in keys for keys in accepted):
                ids.add(node)
    return ids


# Question sets

def common_set(questions, covered):
    """The questions answered on covered slides, with `sources` cut down to them (metric.md)."""
    covered = set(covered)
    result = []
    for q in questions:
        if q["level"] == "structure" or q.get("negative_type") == 1:
            result.append(q)
        elif q["negative"]:
            if covered & set(q["slides"]):
                result.append(q)
        else:
            kept = [s for s in q["expected"]["sources"] if s in covered]
            if kept:
                result.append({**q, "expected": {**q["expected"], "sources": kept}})
    return result


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def part_a(questions, results):
    scored = [results[q["id"]] for q in questions if not q["negative"]]
    return {
        "questions": len(scored),
        "answerable": sum(1 for r in scored if r["answerable"]),
        "recall": mean(r["recall"] for r in scored),
        "precision": mean(r["precision"] for r in scored),
        "f1": mean(r["f1"] for r in scored),
    }


def part_b(questions, results):
    negative = [q["id"] for q in questions if q["negative"]]
    non_empty = [i for i in negative if not results[i]["empty"]]
    share = ratio(len(negative) - len(non_empty), len(negative))
    return {"questions": len(negative), "empty": len(negative) - len(non_empty), "share": share,
            "non_empty": non_empty, "passes": not non_empty}


# Queries file

def parse_queries(text, ids):
    """Blocks of a queries.cypher file by question ID. Every question needs exactly one block."""
    blocks, current, problems = {}, None, []
    for line in text.splitlines():
        header = HEADER.match(line.strip())
        if header:
            qid, kind, rest = header.groups()
            if qid in blocks:
                problems.append(f"{qid}: more than one block")
            current = blocks[qid] = {"start": rest if kind == "start" else None,
                                     "reason": rest if kind == "not answerable" else None, "lines": []}
        elif current is not None:
            current["lines"].append(line)
    for qid, block in blocks.items():
        block["query"] = "\n".join(block.pop("lines")).strip().rstrip(";").strip()
        if block["start"] and not block["query"]:
            problems.append(f"{qid}: no query")
        if block["reason"] and block["query"]:
            problems.append(f"{qid}: a question that is not answerable has no query")
    problems += [f"{i}: no block" for i in ids if i not in blocks]
    problems += [f"{i}: not in the question set" for i in blocks if i not in ids]
    if problems:
        raise ValueError("queries file: " + "; ".join(problems))
    return blocks


# Query results

def to_plain(value):
    """Driver values as plain dicts, so that adapters and tests need no database."""
    if hasattr(value, "relationships") and hasattr(value, "nodes"):
        return {"__neo4j__": "path", "nodes": [to_plain(n) for n in value.nodes],
                "relationships": [to_plain(r) for r in value.relationships]}
    if hasattr(value, "start_node") and hasattr(value, "type"):
        return {"__neo4j__": "rel", "eid": value.element_id, "type": value.type,
                "start": value.start_node.element_id, "end": value.end_node.element_id, "props": dict(value.items())}
    if hasattr(value, "labels") and hasattr(value, "element_id"):
        return {"__neo4j__": "node", "eid": value.element_id, "labels": sorted(value.labels),
                "props": dict(value.items())}
    if isinstance(value, dict):
        return {k: to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(v) for v in value]
    return value


def collect(value, nodes, rels):
    """All nodes and relationships in a plain query result, by element ID."""
    kind = value.get("__neo4j__") if isinstance(value, dict) else None
    if kind == "node":
        nodes[value["eid"]] = value
    elif kind == "rel":
        rels[value["eid"]] = value
    elif kind == "path":
        for item in value["nodes"] + value["relationships"]:
            collect(item, nodes, rels)
    elif isinstance(value, dict):
        for item in value.values():
            collect(item, nodes, rels)
    elif isinstance(value, list):
        for item in value:
            collect(item, nodes, rels)


# Part C

def check_links(links, texts):
    """Stages 1 and 2 per fact. A link is (fact, unit, quote, slide); unit and slide are None if missing."""
    facts = {}
    for fact, unit, quote, slide in links:
        stage = facts.setdefault(fact, {"stage1": True, "stage2": True})
        if unit is None or slide is None:
            stage["stage1"] = stage["stage2"] = False
        elif not quote or not any(quote in block for block in texts.get(unit, [])):
            stage["stage2"] = False
    return facts


def sample(fact_ids, size=SAMPLE_SIZE):
    digest = lambda i: hashlib.sha256(f"graph-metric:{i}".encode("utf-8")).hexdigest()
    return sorted(set(fact_ids), key=digest)[:size]


def stage3(entries, drawn):
    """Summary of the verdict file. Complete only if every drawn fact has an agreed verdict."""
    if sorted(e["fact"] for e in entries) != sorted(drawn):
        raise ValueError("verdict file: its facts differ from the sample")
    for e in entries:
        for key in (*RATERS, "agreed"):
            if e.get(key) is not None and e[key] not in VERDICTS:
                raise ValueError(f"verdict file: {e['fact']}: unknown verdict {e[key]!r}")
    judged = [e for e in entries if all(e.get(r) for r in RATERS)]
    agreed = [e["agreed"] for e in entries if e.get("agreed")]
    return {
        "complete": len(agreed) == len(entries),
        "judged": len(judged),
        "agreement": ratio(sum(1 for e in judged if e[RATERS[0]] == e[RATERS[1]]), len(judged)),
        **{v: agreed.count(v) for v in VERDICTS},
    }


def verdict_template(drawn, links):
    by_fact = {}
    for fact, unit, quote, slide in links:
        by_fact.setdefault(fact, []).append({"slide": slide, "quote": quote})
    return {"_comment": "Stage 3 of Part C (docs/graph/metric.md): both raters judge every fact independently "
                        f"with one of {', '.join(VERDICTS)}; the agreed verdict is recorded after discussion.",
            "verdicts": [{"fact": f, "evidence": by_fact.get(f, []), "rater_1": None, "rater_2": None, "agreed": None}
                         for f in drawn]}


# Reported figures

def without_function(nodes, facts, referenced, returned):
    """Nodes that are no fact, are not referenced by a fact and are returned by no query, per label set."""
    counts = {}
    for eid, labels in nodes.items():
        if eid not in facts and eid not in referenced and eid not in returned:
            key = ":".join(sorted(labels))
            counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def qualifies(b, c):
    """True or False once every threshold can be checked; None while Stage 3 is pending."""
    if not (b["passes"] and c["stage1_pass"] == c["facts"] and c["stage2_pass"] == c["facts"]):
        return False
    s3 = c["stage3"]
    if s3 is None or not s3["complete"]:
        return None
    return s3["not_supported"] == 0


# Database

def read_env(path):
    values = {}
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip()
    return {**values, **{k: v for k, v in os.environ.items() if k.startswith("NEO4J_")}}


class Database:
    def __init__(self, env):
        from neo4j import GraphDatabase  # imported here so that the tests need no driver
        self.driver = GraphDatabase.driver(env["NEO4J_URI"], auth=(env["NEO4J_USER"], env["NEO4J_PASSWORD"]))
        self.database = env.get("NEO4J_DATABASE") or None

    def run(self, query, **params):
        records, _, _ = self.driver.execute_query(query, params, database_=self.database)
        return [[to_plain(v) for v in record.values()] for record in records]

    def hops(self, start, target):
        rows = self.run("MATCH (a {id: $start}), (b) WHERE elementId(b) = $target "
                        "RETURN elementId(a) = $target AS same", start=start, target=target)
        if not rows:
            return None
        if rows[0][0]:
            return 0
        rows = self.run(f"MATCH (a {{id: $start}}), (b) WHERE elementId(b) = $target "
                        f"MATCH p = shortestPath((a)-[*..{MAX_HOPS}]-(b)) RETURN length(p)",
                        start=start, target=target)
        return rows[0][0] if rows else None

    def close(self):
        self.driver.close()


def load_adapter(folder):
    spec = importlib.util.spec_from_file_location("adapter", Path(folder) / "adapter.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Run

def run_question(db, adapter, lookup, question, block):
    result = {"id": question["id"], "use": question["use"], "level": question["level"],
              "negative": question["negative"], "ambiguous": question["ambiguous"],
              "answerable": block["reason"] is None, "reason": block["reason"]}
    lists = {name: [] for name in LISTS}
    nodes, rels = {}, {}
    if result["answerable"]:
        for row in db.run(block["query"]):
            collect(row, nodes, rels)
        lists = adapter.adapt(nodes, rels, lookup)
    returned = {name: sorted({json.dumps(e, ensure_ascii=False, sort_keys=True) for e, _ in lists[name]})
                for name in LISTS}
    result["returned"] = {name: [json.loads(e) for e in returned[name]] for name in LISTS}
    result["context_size"] = len(nodes)
    result["empty"] = not any(lists[name] for name in LISTS)
    if not question["negative"]:
        result.update(score(question["expected"], result["returned"]))
        targets = matched(question["expected"], lists) if result["answerable"] else set()
        hops = sorted(h for h in (db.hops(block["start"], t) for t in targets) if h is not None)
        result["hops"] = hops
        result["mean_hops"] = mean(hops) if hops else None
    return result, set(nodes)


def run(question_set, folder, extracted, covered=None):
    questions = question_set["questions"]
    ids = [q["id"] for q in questions]
    blocks = parse_queries((Path(folder) / "queries.cypher").read_text(encoding="utf-8"), ids)
    adapter = load_adapter(folder)
    db = Database(read_env(".env"))
    try:
        lookup = dict((row[0], row[1]) for row in db.run(adapter.LOOKUP_QUERY))
        results, returned = {}, set()
        for q in questions:
            results[q["id"]], nodes = run_question(db, adapter, lookup, q, blocks[q["id"]])
            returned |= nodes
        links = [tuple(row) for row in db.run(adapter.LINKS_QUERY)]
        all_nodes = {row[0]: row[1] for row in db.run("MATCH (n) RETURN elementId(n), labels(n)")}
        facts = {row[0] for row in db.run(f"MATCH (f:{adapter.FACT_LABEL}) RETURN elementId(f)")}
        referenced = {row[0] for row in db.run(f"MATCH (:{adapter.FACT_LABEL})--(n) RETURN DISTINCT elementId(n)")}
        node_counts = {":".join(sorted(r[0])): r[1] for r in db.run("MATCH (n) RETURN labels(n), count(*)")}
        edge_counts = {r[0]: r[1] for r in db.run("MATCH ()-[r]->() RETURN type(r), count(*)")}
    finally:
        db.close()

    checked = check_links(links, adapter.unit_texts(extracted))
    drawn = sample(checked)
    verdict_file = Path(folder) / "verdicts.json"
    if not verdict_file.exists():
        verdict_file.write_text(json.dumps(verdict_template(drawn, sorted(links, key=str)), ensure_ascii=False,
                                           indent=2) + "\n", encoding="utf-8")
    entries = json.loads(verdict_file.read_text(encoding="utf-8"))["verdicts"]
    c = {"facts": len(checked),
         "stage1_pass": sum(1 for s in checked.values() if s["stage1"]),
         "stage2_pass": sum(1 for s in checked.values() if s["stage2"]),
         "stage1_fail": sorted(f for f, s in checked.items() if not s["stage1"]),
         "stage2_fail": sorted(f for f, s in checked.items() if not s["stage2"]),
         "sample": drawn,
         "stage3": stage3(entries, drawn)}
    b = part_b(questions, results)
    summary = {
        "course": question_set["course"],
        "version": Path(folder).name,
        "part_a": {"full": part_a(questions, results)},
        "part_b": b,
        "part_c": c,
        "qualifies": qualifies(b, c),
        "reported": {
            "nodes": dict(sorted(node_counts.items())), "edges": dict(sorted(edge_counts.items())),
            "without_function": without_function(all_nodes, facts, referenced, returned),
            "unmappable": adapter.unmappable(),
            # Over the Part A questions with a query: the zeros of the others would make results look smaller.
            "mean_context_size": mean(r["context_size"] for r in results.values()
                                      if r["answerable"] and not r["negative"]),
            "mean_hops": mean(r["mean_hops"] for r in results.values() if r.get("mean_hops") is not None),
        },
        "questions": [results[i] for i in ids],
    }
    summary["part_a"]["not_answerable"] = [r["id"] for r in summary["questions"] if not r["answerable"]]
    summary["part_a"]["ambiguous"] = {r["id"]: r["f1"] for r in summary["questions"] if r["ambiguous"]}
    if covered:
        common = common_set(questions, covered)
        rescored = {q["id"]: {**results[q["id"]], **score(q["expected"], results[q["id"]]["returned"])}
                    if not q["negative"] else results[q["id"]] for q in common}
        summary["part_a"]["common"] = {**part_a(common, rescored), "ids": [q["id"] for q in common]}
        summary["part_b_common"] = part_b(common, rescored)
    return summary


def rounded(value):
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return value


def report(summary):
    """Scorecard and per-question table as Markdown."""
    pct = lambda v: f"{v:.2f}"
    a, b, c, rep = summary["part_a"]["full"], summary["part_b"], summary["part_c"], summary["reported"]
    s3 = c["stage3"]
    lines = [
        f"## Scorecard: {summary['course']}, {summary['version']}", "",
        "| Part | Figure | Value |", "|---|---|---|",
        f"| A | Answerable questions | {a['answerable']} of {a['questions']} |",
        f"| A | Mean recall / precision / F1 (full set) | {pct(a['recall'])} / {pct(a['precision'])} / {pct(a['f1'])} |",
    ]
    if "common" in summary["part_a"]:
        m = summary["part_a"]["common"]
        lines.append(f"| A | Mean recall / precision / F1 (common set, {m['questions']} questions) | "
                     f"{pct(m['recall'])} / {pct(m['precision'])} / {pct(m['f1'])} |")
    lines += [
        f"| B | Negative questions with an empty result | {b['empty']} of {b['questions']} |",
        f"| C | Facts passing Stage 1 / Stage 2 | {c['stage1_pass']} / {c['stage2_pass']} of {c['facts']} |",
        f"| C | Sample: supported / partially / not supported; agreement | "
        + (f"{s3['supported']} / {s3['partially_supported']} / {s3['not_supported']}; {pct(s3['agreement'])}"
           + ("" if s3["complete"] else f" (pending: {s3['judged']} of {len(c['sample'])} judged)")) + " |",
        f"| Reported | Nodes / edges; nodes without function | {sum(rep['nodes'].values())} / "
        f"{sum(rep['edges'].values())}; {sum(rep['without_function'].values())} |",
        f"| Reported | Unmappable passages | {rep['unmappable'] if rep['unmappable'] is not None else 'not available'} |",
        f"| Reported | Mean context size, mean hops | {rep['mean_context_size']:.1f}, {rep['mean_hops']:.1f} |",
        "", "Qualifies: " + {True: "yes", False: "no", None: "pending (Stage 3 not complete)"}[summary["qualifies"]], "",
        "| ID | Use | Level | Recall | Precision | F1 | Context size | Hops |", "|---|---|---|---|---|---|---|---|",
    ]
    for r in summary["questions"]:
        if r["negative"]:
            lines.append(f"| {r['id']} | {r['use']} | {r['level']} | | | {'empty' if r['empty'] else 'NOT EMPTY'} "
                         f"| {r['context_size']} | |")
        else:
            note = "" if r["answerable"] else " (not answerable)"
            hops = ", ".join(str(h) for h in r["hops"])
            lines.append(f"| {r['id']}{note} | {r['use']} | {r['level']} | {pct(r['recall'])} | "
                         f"{pct(r['precision'])} | {pct(r['f1'])} | {r['context_size']} | {hops} |")
    return "\n".join(lines) + "\n"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("question_set")
    parser.add_argument("version_folder")
    parser.add_argument("extracted")
    parser.add_argument("results")
    parser.add_argument("--covered", help="slides every compared version covers, e.g. 3.3,4.1")
    args = parser.parse_args(argv[1:])
    question_set = json.loads(Path(args.question_set).read_text(encoding="utf-8"))
    extracted = json.loads(Path(args.extracted).read_text(encoding="utf-8"))
    covered = [s.strip() for s in args.covered.split(",")] if args.covered else None
    summary = rounded(run(question_set, args.version_folder, extracted, covered))
    Path(args.results).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(report(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
