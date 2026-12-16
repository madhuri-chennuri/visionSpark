# Indexing and querying with OpenAI / Gemini embeddings (PSEUDOCODE)

> This is **pseudocode only. It was not executed** and no API was called in this project (the
> runnable code uses a simulated embedder). Model names below are placeholders: check each
> provider's documentation for the current model id, default dimension and task-type options.

```text
CONFIG
    PROVIDER   = "openai" | "gemini"                 # chosen once, stored in index metadata
    MODEL_NAME = e.g. "text-embedding-3-small"       # OpenAI example placeholder
               | e.g. "gemini-embedding-001"         # Gemini example placeholder
    API_KEY    = read from environment variable      # never hard-code, never commit

FUNCTION embed(texts, kind):                         # kind = "document" | "query"
    IF PROVIDER == "openai":
        resp = openai.embeddings.create(model=MODEL_NAME, input=texts)
    ELSE IF PROVIDER == "gemini":
        task = "RETRIEVAL_DOCUMENT" if kind == "document" else "RETRIEVAL_QUERY"
        resp = gemini.embed_content(model=MODEL_NAME, contents=texts, task_type=task)
    vectors = resp.vectors
    RETURN L2_normalise(vectors)                     # so dot product == cosine similarity

FUNCTION build_index(workshops):
    texts   = [w.title + ". " + w.description FOR w IN workshops]   # embedded content only
    vectors = []
    FOR batch IN chunks(texts, size=100):            # respect provider batch limits
        vectors += RETRY_WITH_BACKOFF(embed(batch, "document"))
    index = {
        metadata: {
            provider:      PROVIDER,
            embedding_model: MODEL_NAME,             # <-- the selected model is recorded here
            dimension:     len(vectors[0]),
            metric:        "cosine",
            embedded_text: "title + '. ' + description",
            doc_count:     len(workshops),
            created_at:    now_utc(),
            schema_version: 1
        },
        records: [ {id: w.id, vector: v,
                    payload: {title, category, date, description}}  FOR w, v IN zip(workshops, vectors) ]
    }
    SAVE index
    RETURN index

FUNCTION query_index(index, user_query, k, threshold, category=None, date_from=None):
    IF (PROVIDER, MODEL_NAME) != (index.metadata.provider, index.metadata.embedding_model):
        RAISE "Model mismatch: re-index or switch config"   # vectors from different models are incomparable
    q = embed([user_query], "query")[0]
    candidates = [r FOR r IN index.records
                  IF (category IS NONE OR r.payload.category == category)
                  AND (date_from IS NONE OR r.payload.date >= date_from)]      # metadata pre-filter
    scored = SORT_DESC([(dot(q, r.vector), r) FOR r IN candidates])[:k]
    IF scored IS EMPTY OR scored[0].score < threshold:
        RETURN "No sufficiently relevant result"            # unrelated query -> show nothing
    RETURN [r.payload + score FOR (score, r) IN scored IF score >= threshold]
```

Notes
- Re-index whenever the model, dimension or `embedded_text` template changes; the metadata makes that detectable.
- Embed queries and documents with the same model (and, for Gemini, matching document/query task types).
- Thresholds are model-specific: cosine scores from a real model are distributed differently from this
  project's simulated embedder, so the threshold must be re-chosen on dev data for each model.
