"""Query facade: embed query -> search index -> apply display threshold."""
from .config import DISPLAY_THRESHOLD, TOP_K


class SemanticSearchEngine:
    def __init__(self, index, embedder, threshold=DISPLAY_THRESHOLD):
        self.index, self.embedder, self.threshold = index, embedder, threshold

    def query(self, text, k=TOP_K, **filters):
        hits = self.index.search(self.embedder.embed(text), self.embedder.name, k=max(k, 1), **filters)
        top = hits[0] if hits else None
        display = bool(top and top["score"] >= self.threshold)
        shown = [h for h in hits if h["score"] >= self.threshold] if display else []
        return {"query": text, "top": top, "display": display, "results": shown,
                "message": None if display else "No sufficiently relevant workshop found."}
