"""Exercise 3: lexical match vs semantic match for two paraphrases (results are computed)."""
import json
import os

from searchlab.embedder import ToyConceptEmbedder
from searchlab.lexical import lexical_scores
from searchlab.maths import cosine

ROOT = os.path.dirname(os.path.abspath(__file__))
PAIRS = [("P1", "How do I handle finances for my fledgling company?", "W01"),
         ("P2", "Ways to relax and reduce anxiety before tests", "W05")]


def main():
    with open(os.path.join(ROOT, "data", "workshops.json"), encoding="utf-8") as fh:
        docs = {d["id"]: d for d in json.load(fh)}
    emb = ToyConceptEmbedder()
    lines = ["Lexical (exact words) vs semantic (SIMULATED toy embedder) for two paraphrases", ""]
    for pid, query, target in PAIRS:
        lex = lexical_scores(query, list(docs.values()))
        lex_by_id = {r["id"]: r for r in lex}
        sem = sorted(((cosine(emb.embed(query), emb.embed(d["title"] + ". " + d["description"])), i)
                      for i, d in docs.items()), key=lambda t: (-t[0], t[1]))
        lex_rank = ([r["id"] for r in lex].index(target) + 1) if lex_by_id[target]["score"] > 0 \
            else "not retrieved (score 0, no shared word)"
        sem_rank = [i for _, i in sem].index(target) + 1
        lines += [f"{pid}: query = {query!r}",
                  f"    expected semantic match: {target} - {docs[target]['title']}",
                  f"    LEXICAL : score for {target} = {lex_by_id[target]['score']:.2f} "
                  f"(shared words: {lex_by_id[target]['shared'] or 'none'}); "
                  f"top = " + (f"{lex[0]['id']} ({lex[0]['score']:.2f}, shared: {lex[0]['shared']})" if lex[0]['score'] > 0 else "none (every document scores 0)") + "; "
                  f"rank of {target} = {lex_rank}",
                  f"    SEMANTIC: score for {target} = {sem[[i for _, i in sem].index(target)][0]:.3f}; "
                  f"top = {sem[0][1]} ({sem[0][0]:.3f}); rank of {target} = {sem_rank}", ""]
    text = "\n".join(lines)
    print(text)
    with open(os.path.join(ROOT, "outputs", "lexical_vs_semantic.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")


if __name__ == "__main__":
    main()
