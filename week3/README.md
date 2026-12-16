# Week 3 - Semantic Document Search Engine (fictional workshops)

An independent search engine over **eight fictional workshop descriptions** (fields: `id`, `title`, `category`,
`date`, `description`). It embeds each workshop, stores vectors plus metadata in a small vector index, ranks by
**cosine similarity**, hides results below a score threshold, and supports category/date metadata filters.
A lexical (exact-keyword) baseline runs side by side for comparison.

## Execution mode: SIMULATED embeddings (offline)

> **No real OpenAI/Gemini or neural embedding model was called.** Vectors come from `ToyConceptEmbedder`
> (`searchlab/embedder.py`), a hand-written word->concept lexicon (14 dimensions). It is a stand-in so the full
> pipeline runs offline with only the Python standard library. The OpenAI/Gemini indexing/querying code is given as
> **pseudocode only, not executed** (`docs/embedding_pseudocode.md`). Index metadata marks `"simulated": true`.

## How to run (Python 3.9+, no dependencies)

```bash
cd week-03
python run_eval.py              # builds index/, runs dev+test queries, writes evaluation.csv
python run_math.py              # vector/cosine exercises -> outputs/math_exercises.txt, outputs/vector_sketch.svg
python run_paraphrases.py       # lexical vs semantic paraphrase comparison -> outputs/lexical_vs_semantic.txt
python search_cli.py "how to speak to a crowd without fear" [--category Wellbeing] [--from 2026-04-01]
python -m unittest discover -s tests -t . -v
```

## Folder layout

```
README.md  evaluation.csv  requirements.txt
run_eval.py  run_math.py  run_paraphrases.py  search_cli.py
searchlab/   embedder.py (SIMULATED)  lexical.py  maths.py  vector_index.py  engine.py  config.py
data/        workshops.json  queries_dev.json  queries_test.json
docs/        embedding_pseudocode.md  vector_db_schema.md
outputs/     math_exercises.txt  vector_sketch.svg  lexical_vs_semantic.txt  sample_cli_output.txt
index/       workshop_index.json (generated; records the embedding model in its metadata)
tests/       test_week3.py
```

## Requirement 3 - Lexical match vs semantic match (two paraphrases)

Actual output of `python run_paraphrases.py` (`outputs/lexical_vs_semantic.txt`):

| Paraphrase query | Expected semantic match | Lexical result | Semantic result (simulated) |
|---|---|---|---|
| "How do I handle finances for my fledgling company?" | W01 Budgeting for Early-Stage Ventures | score 0.00, no shared word, nothing retrieved | W01, cosine 0.632 (rank 1) |
| "Ways to relax and reduce anxiety before tests" | W05 Mindful Stress Management for Students | W05 score 0.00 (not retrieved); **wrong top hit W08** because of the shared word "reduce" | W05, cosine 0.904 (rank 1) |

**Where lexical matching fails:** (1) *vocabulary mismatch* - the same idea in different words (finances/budgeting,
fledgling company/startup, relax/calm) shares no tokens; (2) *no morphology/synonyms* - "tests" vs "exams", "calming" vs "calm";
(3) *false positives* - a common word ("reduce") can outrank the truly relevant document; (4) it ignores meaning, word order
and context. Stemming or a synonym list patches some cases but cannot cover them all; embeddings place similar meanings close
together. Caveat: the semantic column is produced by a toy lexicon, so it only shows the *method*, not real-model quality.

## Requirement 4 and 6 - Vectors, cosine vs Euclidean (computed by `run_math.py`)

Query Q = (4,4); candidates A = (1,1), B = (4,1), C = (1,5):

| Point | cosine(Q, .) | Euclidean(Q, .) |
|---|---|---|
| A (1,1) | **1.0000** (closest by cosine) | 4.2426 |
| B (4,1) | 0.8575 | **3.0000** (closest by Euclidean) |
| C (1,5) | 0.8321 | 3.1623 |

Sketch: `outputs/vector_sketch.svg`. A has the same direction as Q but is short, so cosine ranks it first while Euclidean
ranks it last. Cosine compares direction (topic); Euclidean also penalises length.

Cosine exercise: cos((1,0),(1,1)) = 1/sqrt(2) = **0.7071**; cos((1,0),(0,1)) = **0.0000** (orthogonal, unrelated);
also cos((1,1),(0,1)) = 0.7071. So (1,1) is more similar to (1,0) than (0,1) is.

## Requirement 5 - OpenAI / Gemini pseudocode

See `docs/embedding_pseudocode.md` (pseudocode only, not executed). The index metadata records `provider` and
`embedding_model`, and querying raises an error if the query model differs from the index model (tested in
`tests/test_week3.py`; implemented in `searchlab/vector_index.py`).

## Requirement 8 - Vector database fields

See `docs/vector_db_schema.md`. Summary: **embedded (searchable) content** = `title + ". " + description`;
**metadata** = `id`, `category` (exact filter), `date` (range filter), plus display copies of title/description and
index-level `embedding_model`, `dimension`, `metric`.

## Requirement 7 - Evaluation (actual results; statuses are computed by `run_eval.py`, nothing prefilled)

Full table with scores: `evaluation.csv`. "Show?" means whether the result list should be displayed
(cosine >= threshold 0.25). Unrelated queries must NOT be displayed.

**Dev queries** (3 relevant + 1 unrelated; used while building):

| ID | Query | Type | Expected top | Show? (expected) | Semantic top (score) | Shown? | Semantic | Lexical top (score) | Lexical |
|---|---|---|---|---|---|---|---|---|---|
| DQ1 | teach me to make charts from data with code | relevant | W02 | True | W02 (1.000) | True | **PASS** | W02 (0.40) | **PASS** |
| DQ2 | how to speak to a crowd without fear | relevant | W06 | True | W06 (1.000) | True | **PASS** | - (0.00) | **FAIL** |
| DQ3 | taking photos of people using sunlight | relevant | W04 | True | W04 (0.962) | True | **PASS** | - (0.00) | **FAIL** |
| DQ4 | best biryani restaurant in Hyderabad | unrelated | - | False | W01 (0.000) | False | **PASS** | - (0.00) | **PASS** |

**Held-out test queries** (5 relevant + 2 unrelated; written separately and run once, no changes afterwards):

| ID | Query | Type | Expected top | Show? (expected) | Semantic top (score) | Shown? | Semantic | Lexical top (score) | Lexical |
|---|---|---|---|---|---|---|---|---|---|
| TQ1 | learning to trust and verify chatbot output | relevant | W03 | True | W03 (1.000) | True | **PASS** | W03 (0.20) | **PASS** |
| TQ2 | planning the cash I need for my small business | relevant | W01 | True | W01 (0.833) | True | **PASS** | W01 (0.20) | **PASS** |
| TQ3 | designing the look of a phone application | relevant | W07 | True | W07 (0.982) | True | **PASS** | W07 (0.25) | **PASS** |
| TQ4 | start a worm bin and cut down my garbage | relevant | W08 | True | W08 (1.000) | True | **PASS** | W08 (0.33) | **PASS** |
| TQ5 | ways to sleep better and feel less anxious | relevant | W05 | True | W05 (0.949) | True | **PASS** | W05 (0.17) | **PASS** |
| TQ6 | who won the cricket match yesterday | unrelated | - | False | W01 (0.000) | False | **PASS** | - (0.00) | **PASS** |
| TQ7 | how to train a puppy to stay calm at home | unrelated | - | False | W05 (0.949) | True | **FAIL** | W05 (0.40) | **FAIL** |

Totals - semantic: dev 4/4, test 6/7;
lexical baseline: dev 2/4, test 6/7.

## Key observations

1. **Lexical search fails on paraphrase, semantic ranking does not** (dev DQ2/DQ3 and both paraphrase pairs): relevant
   workshops shared no words with the query. On the held-out set the baseline did as well as the semantic engine
   (6/7 each) because most of my test queries happened to reuse a document word
   (chatbot, cash, phone/look, garbage, sleep). The advantage shows on dev and paraphrase tests, not on every query.
2. **A score threshold is what handles unrelated queries**: TQ6/DQ4 score 0.0 and are hidden instead of returning a
   random "top 1".
3. **TQ7 ("train a puppy to stay calm at home") is a genuine failure** for both methods: the shared word "calm" gives W05 a
   high score (0.949 semantic), so an unrelated query is displayed. Reported as FAIL; not tuned away.

## Known limitations

- Embeddings are **simulated**; results show the pipeline, not real embedding-model quality. No real API was called.
- The concept lexicon was written by me, and I also wrote the queries, so scores are optimistic (many are 1.000).
  Words outside the lexicon are invisible to it (e.g. "worm bin" in TQ4 contributed nothing).
- The 0.25 threshold was fixed in advance; dev queries cannot pin it down (relevant >= 0.96, unrelated = 0.0).
  A real model needs a threshold chosen on a larger dev set.
- Tiny data (8 documents, 11 queries): percentages are illustrative only. Brute-force search, no approximate-NN index.
- No screenshots are included; `outputs/` holds text/SVG outputs of the actual runs.
