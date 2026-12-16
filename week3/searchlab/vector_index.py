"""Tiny vector store: records = vector + metadata payload, plus index-level metadata
that records WHICH embedding model built it (queries must use the same model)."""
import datetime
import json

from .maths import cosine


class ModelMismatchError(Exception):
    pass


class VectorIndex:
    def __init__(self, metadata, records):
        self.metadata = metadata
        self.records = records

    @classmethod
    def build(cls, docs, embedder):
        records = []
        for d in docs:
            text = d["title"] + ". " + d["description"]      # searchable (embedded) content
            records.append({"id": d["id"], "vector": embedder.embed(text),
                            "payload": {"title": d["title"], "category": d["category"],
                                        "date": d["date"], "description": d["description"]}})
        meta = {"schema_version": 1, "embedding_model": embedder.name,
                "provider": "local-simulated" if embedder.simulated else "external",
                "simulated": embedder.simulated, "dimension": embedder.dimension,
                "metric": "cosine", "embedded_text": "title + '. ' + description",
                "doc_count": len(records),
                "created_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        return cls(meta, records)

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"metadata": self.metadata, "records": self.records}, fh, indent=1)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as fh:
            blob = json.load(fh)
        return cls(blob["metadata"], blob["records"])

    def search(self, query_vector, query_model, k=3, category=None, date_from=None, date_to=None):
        if query_model != self.metadata["embedding_model"]:
            raise ModelMismatchError(
                f"Index was built with {self.metadata['embedding_model']!r} but the query used "
                f"{query_model!r}; vectors from different models are not comparable.")
        hits = []
        for r in self.records:
            p = r["payload"]
            if category and p["category"].lower() != category.lower():
                continue                                   # metadata filter
            if date_from and p["date"] < date_from:
                continue
            if date_to and p["date"] > date_to:
                continue
            hits.append({"id": r["id"], "score": round(cosine(query_vector, r["vector"]), 4), **p})
        return sorted(hits, key=lambda h: (-h["score"], h["id"]))[:k]
