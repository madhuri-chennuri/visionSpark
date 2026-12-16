"""Run the semantic engine AND the lexical baseline on the dev/test queries.
Writes evaluation.csv. The `status` columns are COMPUTED from actual results - never prefilled."""
import argparse
import csv
import json
import os

from searchlab.config import DISPLAY_THRESHOLD
from searchlab.embedder import ToyConceptEmbedder
from searchlab.engine import SemanticSearchEngine
from searchlab.lexical import lexical_scores
from searchlab.vector_index import VectorIndex

ROOT = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["query_id", "split", "query_type", "query", "expected_top_id", "expected_display",
          "semantic_top_id", "semantic_top_score", "semantic_display", "semantic_status",
          "lexical_top_id", "lexical_top_score", "lexical_display", "lexical_status"]


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as fh:
        return json.load(fh)


def status(case, top_id, display):
    if display != case["expected_display"]:
        return "FAIL"
    if case["expected_display"] and top_id != case["expected_top_id"]:
        return "FAIL"
    return "PASS"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()

    docs = load("workshops.json")
    embedder = ToyConceptEmbedder()
    index = VectorIndex.build(docs, embedder)
    if not args.no_write:
        index.save(os.path.join(ROOT, "index", "workshop_index.json"))
    engine = SemanticSearchEngine(index, embedder)

    splits = {"dev": "queries_dev.json", "test": "queries_test.json"}
    rows = []
    for split, fname in splits.items():
        if args.split not in (split, "all"):
            continue
        for case in load(fname):
            res = engine.query(case["query"])
            lex = lexical_scores(case["query"], docs)[0]
            lex_display = lex["score"] > 0          # classic keyword search: any hit is shown
            rows.append({"query_id": case["id"], "split": split, "query_type": case["type"],
                         "query": case["query"], "expected_top_id": case["expected_top_id"] or "",
                         "expected_display": case["expected_display"],
                         "semantic_top_id": res["top"]["id"], "semantic_top_score": res["top"]["score"],
                         "semantic_display": res["display"],
                         "semantic_status": status(case, res["top"]["id"], res["display"]),
                         "lexical_top_id": lex["id"] if lex_display else "",
                         "lexical_top_score": round(lex["score"], 4), "lexical_display": lex_display,
                         "lexical_status": status(case, lex["id"], lex_display)})
    for r in rows:
        print(f"{r['query_id']:4s} {r['split']:4s} sem={r['semantic_top_id']} {r['semantic_top_score']:.3f} "
              f"show={r['semantic_display']!s:5s} {r['semantic_status']} | lex={r['lexical_top_id'] or '-':3s} "
              f"{r['lexical_top_score']:.2f} {r['lexical_status']} | {r['query']}")
    print(f"(display threshold = {DISPLAY_THRESHOLD}; simulated embedder: {embedder.name})")
    if not args.no_write and args.split == "all":
        with open(os.path.join(ROOT, "evaluation.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        print("wrote evaluation.csv")


if __name__ == "__main__":
    main()
