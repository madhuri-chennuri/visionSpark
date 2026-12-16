"""SIMULATED embedding model - NOT a real OpenAI/Gemini/neural embedding.

`ToyConceptEmbedder` maps words to a small hand-written set of concept dimensions
(a mini thesaurus) and returns the L2-normalised concept-count vector. It stands in for a
real embedding model so the whole search pipeline (index, metadata, cosine ranking,
threshold, filters) can run offline. Words missing from its vocabulary are invisible to it,
which is a limitation a real learned model would not have in the same way.
"""
import re

from .maths import normalise

MODEL_NAME = "toy-concept-embedder-v1"

CONCEPT_WORDS = {
    "money": "money finance financial finances budget budgeting cash expense cost fund funding invest investor "
             "revenue profit runway forecast accounting price saving savings payment income spend spending",
    "business": "startup venture company business entrepreneur founder enterprise firm fledgling shop owner",
    "code": "python code coding program programming script software develop developer pandas algorithm",
    "data": "data dataset spreadsheet chart graph analysis analyse analyze statistic visualise visualize plot "
            "table number explore",
    "ai": "ai chatbot assistant prompt language model llm gpt machine artificial intelligence",
    "photo": "photo photograph photography camera image portrait exposure lens picture selfie shoot",
    "person": "people person portrait face selfie human",
    "light": "light sunlight natural window lamp daylight lighting",
    "wellbeing": "stress anxiety anxious calm relax meditation mindful mindfulness breathing sleep wellbeing "
                 "health mental worry nerve tense rest",
    "school": "student exam test study college university school",
    "speaking": "speak speaking talk speech presentation present audience crowd stage public podium pitch "
                "fright fear confident confidence",
    "design": "design layout wireframe sketch colour color typography usability interface ui ux look visual "
              "aesthetic font",
    "mobile": "app application mobile phone smartphone screen android ios interface",
    "environment": "sustainable sustainability environment eco green compost recycle recycling waste rubbish "
                   "garbage trash plastic household climate reduce",
}
CONCEPTS = list(CONCEPT_WORDS)
DIMENSION = len(CONCEPTS)


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def stem(word):
    for suffix in ("ing", "ed", "es", "s", "ly"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


_WORD_TO_DIMS = {}
for _i, _concept in enumerate(CONCEPTS):
    for _w in CONCEPT_WORDS[_concept].split():
        _WORD_TO_DIMS.setdefault(stem(_w), set()).add(_i)


class ToyConceptEmbedder:
    name = MODEL_NAME
    dimension = DIMENSION
    simulated = True

    def concept_counts(self, text):
        vec = [0.0] * DIMENSION
        for tok in tokenize(text):
            for dim in _WORD_TO_DIMS.get(stem(tok), ()):
                vec[dim] += 1.0
        return vec

    def embed(self, text):
        return normalise(self.concept_counts(text))

    def explain(self, text):
        counts = self.concept_counts(text)
        return {CONCEPTS[i]: c for i, c in enumerate(counts) if c}
