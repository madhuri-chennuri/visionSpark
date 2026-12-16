"""Interactive-style CLI:  python search_cli.py "query" [--category Finance] [--from 2026-04-01]"""
import argparse
import os

from searchlab.embedder import ToyConceptEmbedder
from searchlab.engine import SemanticSearchEngine
from searchlab.vector_index import VectorIndex

ROOT = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--category")
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("-k", type=int, default=3)
    a = ap.parse_args()
    index = VectorIndex.load(os.path.join(ROOT, "index", "workshop_index.json"))
    print(f"[index model: {index.metadata['embedding_model']} | SIMULATED embeddings]")
    res = SemanticSearchEngine(index, ToyConceptEmbedder()).query(
        a.query, k=a.k, category=a.category, date_from=a.date_from, date_to=a.date_to)
    if not res["display"]:
        print(res["message"], f"(best score {res['top']['score'] if res['top'] else 'n/a'})")
        return
    for r in res["results"]:
        print(f"{r['score']:.3f}  {r['id']}  {r['title']}  [{r['category']}, {r['date']}]")


if __name__ == "__main__":
    main()
