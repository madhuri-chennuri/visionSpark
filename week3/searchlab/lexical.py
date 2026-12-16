"""Lexical (exact-keyword) baseline. Deliberately simple: no stemming, no synonyms."""
from .embedder import tokenize

STOPWORDS = set("a an the and or of to in on for with my me i how do does is are be can your you it at by "
                "from as this that what which who into about before after during using use".split())


def content_tokens(text):
    return {t for t in tokenize(text) if t not in STOPWORDS}


def lexical_scores(query, docs):
    """score = (# query content words found verbatim in doc) / (# query content words)."""
    q = content_tokens(query)
    out = []
    for d in docs:
        shared = q & content_tokens(d["title"] + " " + d["description"])
        out.append({"id": d["id"], "score": len(shared) / len(q) if q else 0.0,
                    "shared": sorted(shared)})
    return sorted(out, key=lambda r: (-r["score"], r["id"]))
