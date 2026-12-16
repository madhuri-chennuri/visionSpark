import csv
import json
import math
import os
import tempfile
import unittest

from searchlab.embedder import ToyConceptEmbedder
from searchlab.engine import SemanticSearchEngine
from searchlab.maths import cosine, euclidean
from searchlab.vector_index import ModelMismatchError, VectorIndex

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as fh:
        return json.load(fh)


class MathTests(unittest.TestCase):
    def test_cosine_exercise(self):
        self.assertAlmostEqual(cosine((1, 0), (1, 1)), 1 / math.sqrt(2))
        self.assertAlmostEqual(cosine((1, 0), (0, 1)), 0.0)

    def test_cosine_and_euclid_disagree(self):
        q, cands = (4, 4), {"A": (1, 1), "B": (4, 1), "C": (1, 5)}
        self.assertEqual(max(cands, key=lambda n: cosine(q, cands[n])), "A")
        self.assertEqual(min(cands, key=lambda n: euclidean(q, cands[n])), "B")

    def test_zero_vector(self):
        self.assertEqual(cosine((0, 0), (1, 1)), 0.0)


class DataTests(unittest.TestCase):
    def test_eight_workshops_with_required_fields(self):
        docs = load("workshops.json")
        self.assertEqual(len(docs), 8)
        for d in docs:
            for f in ("id", "title", "category", "date", "description"):
                self.assertTrue(d[f])

    def test_dev_and_test_queries_disjoint(self):
        dev = {q["query"] for q in load("queries_dev.json")}
        test = {q["query"] for q in load("queries_test.json")}
        self.assertFalse(dev & test)
        self.assertEqual(sum(q["type"] == "relevant" for q in load("queries_dev.json")), 3)
        self.assertEqual(sum(q["type"] == "unrelated" for q in load("queries_dev.json")), 1)


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.emb = ToyConceptEmbedder()
        self.index = VectorIndex.build(load("workshops.json"), self.emb)
        self.engine = SemanticSearchEngine(self.index, self.emb)

    def test_metadata_records_model(self):
        self.assertEqual(self.index.metadata["embedding_model"], self.emb.name)
        self.assertTrue(self.index.metadata["simulated"])
        self.assertEqual(self.index.metadata["dimension"], self.emb.dimension)

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "i.json")
            self.index.save(path)
            self.assertEqual(VectorIndex.load(path).metadata, self.index.metadata)

    def test_model_mismatch_raises(self):
        with self.assertRaises(ModelMismatchError):
            self.index.search(self.emb.embed("python"), "some-other-model")

    def test_filters(self):
        hits = self.index.search(self.emb.embed("stress and anxiety"), self.emb.name, k=8, category="Wellbeing")
        self.assertEqual([h["id"] for h in hits], ["W05"])
        hits = self.index.search(self.emb.embed("stress and anxiety"), self.emb.name, k=8, date_from="2026-04-10")
        self.assertTrue(all(h["date"] >= "2026-04-10" for h in hits))

    def test_unrelated_query_not_displayed(self):
        self.assertFalse(self.engine.query("best biryani restaurant in Hyderabad")["display"])

    def test_relevant_query_displayed(self):
        r = self.engine.query("how to speak to a crowd without fear")
        self.assertTrue(r["display"])
        self.assertEqual(r["top"]["id"], "W06")


class CsvTests(unittest.TestCase):
    def test_status_values_are_only_pass_or_fail_and_consistent(self):
        path = os.path.join(ROOT, "evaluation.csv")
        self.assertTrue(os.path.exists(path), "run `python run_eval.py` first")
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 4)
        for r in rows:
            self.assertIn(r["semantic_status"], ("PASS", "FAIL"))
            exp = r["expected_display"] == "True"
            shown = r["semantic_display"] == "True"
            ok = shown == exp and (not exp or r["semantic_top_id"] == r["expected_top_id"])
            self.assertEqual(r["semantic_status"], "PASS" if ok else "FAIL")


if __name__ == "__main__":
    unittest.main()
