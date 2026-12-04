"""Tests for the v2 adapter of the metric.

Run from the repository root: python -m unittest discover -s prototype/metric/v2
"""

import unittest

import adapter


def node(labels, **props):
    return {"__neo4j__": "node", "labels": labels, "props": props}


def rel(type_, start, **props):
    return {"__neo4j__": "rel", "type": type_, "start": start, "end": "x", "props": props}


class AdaptTest(unittest.TestCase):
    NODES = {
        "n1": node(["Concept", "Content"], id="concept:Urin", name="Urin"),
        "n2": node(["Content", "Statement"], id="S048", predicate="INDICATES"),
        "n3": node(["Segment", "Structure"], id="6UtlsKOKyoH", kind="popup"),
        "n4": node(["Slide", "Structure"], id="6jJoqfZlha1", number="3.3"),
        "n5": node(["Slide", "Structure"], id="6dULWBnDQEL"),
    }
    RELS = {
        "r1": rel("SUBJECT", "n2", operator="=", value="++", qualifier="x"),
        "r2": rel("CONDITION", "n2", operator=">=", value=200, unit="mg/dl", alt="11,1 mmol/l", approx=True),
        "r3": rel("OBJECT", "n2", operator=">", value=1),
        "r4": rel("CONDITION", "n2", negated=True),
        "r5": rel("EVIDENCE", "n2", quote="++"),
    }

    def test_lists(self):
        lists = adapter.adapt(self.NODES, self.RELS, {"6UtlsKOKyoH": "4.1"})
        self.assertEqual(lists["concepts"], [("Urin", "n1")])
        # Only constraints on subject and condition edges; alt, approx and qualifier are not compared.
        self.assertEqual(lists["values"], [({"operator": "=", "value": "++"}, "n2"),
                                           ({"operator": ">=", "value": 200, "unit": "mg/dl"}, "n2")])
        # A segment counts by the slide that contains it; a slide without a number by its ID.
        self.assertEqual(lists["sources"], [("4.1", "n3"), ("3.3", "n4"), ("6dULWBnDQEL", "n5")])

    def test_empty_result(self):
        self.assertEqual(adapter.adapt({}, {}, {}), {"concepts": [], "values": [], "sources": []})


class UnitTextsTest(unittest.TestCase):
    def test_segments_with_their_text_blocks(self):
        layer = lambda kind, layer_id, *texts: {"kind": kind, "layer_id": layer_id,
                                                "texts": [{"text": t} for t in texts]}
        extracted = {"scenes": [{"scene_id": "sc", "menu_title": "Kapitel", "slides": [
            {"slide_id": "sl", "menu_title": "Folie", "layers": [
                layer("base", None, "Über 3 mmol/l", "Normalbefund"),
                layer("popup", "pop", "Urin"),
                layer("feedback", "fb", "Richtig!")]}]}]}
        self.assertEqual(adapter.unit_texts(extracted),
                         {"sl:base": ["Über 3 mmol/l", "Normalbefund"], "pop": ["Urin"]})

    def test_unmappable_counts_the_log(self):
        self.assertGreater(adapter.unmappable(), 0)


if __name__ == "__main__":
    unittest.main()
