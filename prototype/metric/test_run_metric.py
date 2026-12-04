"""Tests for the parts of the metric that need no database.

Run from the repository root: python -m unittest discover -s prototype/metric
"""

import hashlib
import unittest

import run_metric as m


def question(qid, expected=None, negative=False, **extra):
    return {"id": qid, "use": "question_answering", "level": "content_direct", "question": "?",
            "negative": negative, "ambiguous": False,
            "expected": expected or {"concepts": [], "values": [], "sources": []}, **extra}


class MatchingTest(unittest.TestCase):
    def test_concepts_are_normalized(self):
        self.assertEqual(m.norm_text("  Schwere  ENTGLEISUNG "), "schwere entgleisung")
        # A decomposed umlaut equals the composed one after NFC.
        self.assertEqual(m.norm_text("Ketonkörper"), m.norm_text("Ketonkörper"))

    def test_numbers_with_comma_or_point_are_equal(self):
        self.assertEqual(m.value_key({"operator": "<", "value": "0,6", "unit": "mmol/l"}),
                         m.value_key({"operator": "<", "value": 0.6, "unit": "MMOL/L"}))
        self.assertEqual(m.norm_value("200"), 200.0)

    def test_ordinal_values_are_text(self):
        self.assertEqual(m.norm_value("++"), "++")
        self.assertEqual(m.norm_value("Positiv"), "positiv")
        self.assertNotEqual(m.value_key({"operator": "=", "value": "++"}),
                            m.value_key({"operator": "=", "value": "+++"}))

    def test_operator_and_unit_must_be_equal(self):
        expected = m.value_key({"operator": ">=", "value": "200", "unit": "mg/dl"})
        self.assertNotEqual(expected, m.value_key({"operator": ">", "value": 200, "unit": "mg/dl"}))
        self.assertNotEqual(expected, m.value_key({"operator": ">=", "value": 200, "unit": "mmol/l"}))

    def test_alt_and_approx_are_not_compared(self):
        self.assertEqual(m.value_key({"operator": ">=", "value": "200", "unit": "mg/dl"}),
                         m.value_key({"operator": ">=", "value": 200, "unit": "mg/dl",
                                      "alt": "11,1 mmol/l", "approx": True}))

    def test_value_max_only_for_between(self):
        self.assertEqual(m.value_key({"operator": "between", "value": "300", "value_max": "500", "unit": "mg/dl"}),
                         ("between", 300.0, 500.0, "mg/dl"))
        self.assertIsNone(m.value_key({"operator": ">", "value": 3, "value_max": 5})[2])


class ScoreTest(unittest.TestCase):
    EXPECTED = {"concepts": [{"name": "ß-Hydroxybutyrat", "variants": ["ß-OHB"]}, {"name": "Urin", "variants": []}],
                "values": [], "sources": ["4.1"]}

    def test_variant_matches_and_unscored_list_is_ignored(self):
        result = m.score(self.EXPECTED, {"concepts": ["ß-OHB", "Serum"], "values": [{"operator": "=", "value": 1}],
                                         "sources": ["4.1"]})
        self.assertNotIn("values", result["lists"])
        self.assertEqual(result["lists"]["concepts"]["recall"], 0.5)
        self.assertEqual(result["lists"]["concepts"]["precision"], 0.5)
        # Summed counts: T 2 of E 3, T 2 of R 3.
        self.assertAlmostEqual(result["recall"], 2 / 3)
        self.assertAlmostEqual(result["precision"], 2 / 3)
        self.assertAlmostEqual(result["f1"], 2 / 3)

    def test_nothing_returned_scores_zero(self):
        result = m.score(self.EXPECTED, {"concepts": [], "values": [], "sources": []})
        self.assertEqual((result["recall"], result["precision"], result["f1"]), (0.0, 0.0, 0.0))

    def test_duplicates_count_once(self):
        result = m.score(self.EXPECTED, {"concepts": ["Urin", "urin", "ß-Hydroxybutyrat"], "sources": ["4.1", "4.1 "]})
        self.assertEqual(result["f1"], 1.0)

    def test_matched_returns_node_ids_of_hits(self):
        ids = m.matched(self.EXPECTED, {"concepts": [("Urin", "n1"), ("Serum", "n2")], "sources": [("4.1", "n3")]})
        self.assertEqual(ids, {"n1", "n3"})


class QuestionSetTest(unittest.TestCase):
    def test_common_set(self):
        questions = [
            question("Q01", {"concepts": [], "values": [], "sources": ["3.1"]}, level="structure"),
            question("Q02", {"concepts": [], "values": [], "sources": ["3.3", "5.2"]}),
            question("Q03", {"concepts": [], "values": [], "sources": ["5.2"]}),
            question("N01", negative=True, negative_type=1, slides=[]),
            question("N02", negative=True, negative_type=2, slides=["4.1"]),
            question("N03", negative=True, negative_type=2, slides=["5.1"]),
        ]
        common = m.common_set(questions, ["3.3", "4.1"])
        self.assertEqual([q["id"] for q in common], ["Q01", "Q02", "N01", "N02"])
        self.assertEqual(common[1]["expected"]["sources"], ["3.3"])
        self.assertEqual(questions[1]["expected"]["sources"], ["3.3", "5.2"])  # the input is not changed

    def test_part_a_and_b(self):
        questions = [question("Q01"), question("Q02"), question("N01", negative=True), question("N02", negative=True)]
        results = {"Q01": {"answerable": True, "recall": 1.0, "precision": 0.5, "f1": 2 / 3},
                   "Q02": {"answerable": False, "recall": 0.0, "precision": 0.0, "f1": 0.0},
                   "N01": {"empty": True}, "N02": {"empty": False}}
        a = m.part_a(questions, results)
        self.assertEqual((a["questions"], a["answerable"]), (2, 1))
        self.assertAlmostEqual(a["f1"], 1 / 3)
        b = m.part_b(questions, results)
        self.assertEqual((b["empty"], b["share"], b["non_empty"], b["passes"]), (1, 0.5, ["N02"], False))


class QueriesFileTest(unittest.TestCase):
    TEXT = """// Queries for version x.
// Q01 start: section:3
MATCH (s:Slide) RETURN s;

// Q02 not answerable: the model has no such relation
// N01 start: concept:Glukagon
MATCH (c:Concept {name: "Glukagon"})
// a comment inside the query
RETURN c
"""

    def test_parse(self):
        blocks = m.parse_queries(self.TEXT, ["Q01", "Q02", "N01"])
        self.assertEqual(blocks["Q01"], {"start": "section:3", "reason": None, "query": "MATCH (s:Slide) RETURN s"})
        self.assertEqual(blocks["Q02"]["reason"], "the model has no such relation")
        self.assertEqual(blocks["Q02"]["query"], "")
        self.assertIn("// a comment inside the query", blocks["N01"]["query"])

    def test_missing_and_unknown_blocks(self):
        with self.assertRaisesRegex(ValueError, "Q03: no block.*N01: not in the question set"):
            m.parse_queries(self.TEXT, ["Q01", "Q02", "Q03"])

    def test_not_answerable_with_query(self):
        with self.assertRaisesRegex(ValueError, "Q01: a question that is not answerable has no query"):
            m.parse_queries("// Q01 not answerable: x\nMATCH (n) RETURN n", ["Q01"])


class Node:
    def __init__(self, eid, labels, props):
        self.element_id, self.labels, self._props = eid, labels, props

    def items(self):
        return self._props.items()


class Rel:
    def __init__(self, eid, type_, start, end, props):
        self.element_id, self.type, self.start_node, self.end_node, self._props = eid, type_, start, end, props

    def items(self):
        return self._props.items()


class Path:
    def __init__(self, nodes, relationships):
        self.nodes, self.relationships = nodes, relationships


class ResultTest(unittest.TestCase):
    def test_to_plain_and_collect(self):
        a = Node("e1", {"Content", "Statement"}, {"id": "S001"})
        b = Node("e2", {"Content", "Concept"}, {"id": "concept:Urin", "name": "Urin"})
        r = Rel("e3", "SUBJECT", a, b, {"operator": "=", "value": "++"})
        row = [m.to_plain(Path([a, b], [r])), m.to_plain({"x": [b]}), 5]
        self.assertEqual(row[0]["relationships"][0],
                         {"__neo4j__": "rel", "eid": "e3", "type": "SUBJECT", "start": "e1", "end": "e2",
                          "props": {"operator": "=", "value": "++"}})
        self.assertEqual(row[0]["nodes"][0]["labels"], ["Content", "Statement"])
        nodes, rels = {}, {}
        m.collect(row, nodes, rels)
        self.assertEqual(sorted(nodes), ["e1", "e2"])
        self.assertEqual(list(rels), ["e3"])


class ProvenanceTest(unittest.TestCase):
    def test_stages_one_and_two(self):
        texts = {"seg1": ["Über 3 mmol/l medizinischer Notfall"], "seg2": ["Normalbefund"]}
        links = [("S1", "seg1", "Über 3 mmol/l", "4.1"),
                 ("S2", "seg1", "Über 3 mmol/l", "4.1"), ("S2", "seg2", "nicht im Text", "4.1"),
                 ("S3", None, None, None)]
        checked = m.check_links(links, texts)
        self.assertEqual(checked["S1"], {"stage1": True, "stage2": True})
        self.assertEqual(checked["S2"], {"stage1": True, "stage2": False})
        self.assertEqual(checked["S3"], {"stage1": False, "stage2": False})

    def test_sample_is_drawn_by_hash(self):
        ids = [f"S{i:03d}" for i in range(1, 51)]
        drawn = m.sample(reversed(ids), size=5)
        digest = lambda i: hashlib.sha256(f"graph-metric:{i}".encode("utf-8")).hexdigest()
        self.assertEqual(drawn, sorted(ids, key=digest)[:5])
        self.assertEqual(m.sample(ids, size=100), sorted(ids, key=digest))

    def test_stage3_summary(self):
        entries = [{"fact": "S1", "rater_1": "supported", "rater_2": "supported", "agreed": "supported"},
                   {"fact": "S2", "rater_1": "supported", "rater_2": "not_supported", "agreed": "partially_supported"},
                   {"fact": "S3", "rater_1": None, "rater_2": None, "agreed": None}]
        s = m.stage3(entries, ["S1", "S2", "S3"])
        self.assertEqual((s["complete"], s["judged"], s["agreement"]), (False, 2, 0.5))
        self.assertEqual((s["supported"], s["partially_supported"], s["not_supported"]), (1, 1, 0))
        with self.assertRaisesRegex(ValueError, "differ from the sample"):
            m.stage3(entries, ["S1", "S2"])
        with self.assertRaisesRegex(ValueError, "unknown verdict"):
            m.stage3([{"fact": "S1", "rater_1": "ok"}], ["S1"])

    def test_verdict_template(self):
        template = m.verdict_template(["S2"], [("S2", "seg1", "Zitat", "4.1")])
        self.assertEqual(template["verdicts"], [{"fact": "S2", "evidence": [{"slide": "4.1", "quote": "Zitat"}],
                                                 "rater_1": None, "rater_2": None, "agreed": None}])

    def test_qualifies(self):
        b = {"passes": True}
        c = {"facts": 2, "stage1_pass": 2, "stage2_pass": 2,
             "stage3": {"complete": True, "not_supported": 0}}
        self.assertTrue(m.qualifies(b, c))
        self.assertIsNone(m.qualifies(b, {**c, "stage3": {"complete": False, "not_supported": 0}}))
        self.assertFalse(m.qualifies(b, {**c, "stage2_pass": 1}))
        self.assertFalse(m.qualifies({"passes": False}, c))


class ReportedTest(unittest.TestCase):
    def test_without_function(self):
        nodes = {"e1": ["Statement"], "e2": ["Concept"], "e3": ["Concept"], "e4": ["Slide", "Structure"],
                 "e5": ["Slide", "Structure"]}
        counts = m.without_function(nodes, facts={"e1"}, referenced={"e2"}, returned={"e4"})
        self.assertEqual(counts, {"Concept": 1, "Slide:Structure": 1})


if __name__ == "__main__":
    unittest.main()
