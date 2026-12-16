# Vector database record design

One record per workshop. The rule: **put in the vector only what a user's *meaning-based* query should
match; keep everything you filter, sort, display or audit by as metadata.**

| Field | Stored as | Why |
|---|---|---|
| `id` | metadata (record key) | Stable identifier for updates, deletes and joins; never embedded. |
| `title` | **vector content** (+ copied to metadata for display) | Short, highly informative text; users search by topic words that appear in titles. |
| `description` | **vector content** (+ metadata copy for display) | The richest semantic text; this is what paraphrased queries should match. |
| `category` | metadata (filter) | Small closed set used for exact filtering ("only Wellbeing"); embedding it would blur semantics and cannot guarantee an exact filter. |
| `date` | metadata (ISO `YYYY-MM-DD`, range filter) | Numbers and dates are poorly captured by embeddings; range filters ("after 1 April") need exact comparison. |
| `embedding` (vector) | the vector itself | Float array produced from `title + ". " + description`; dimension fixed by the model. |
| `embedding_model` | index-level metadata (and optionally per record) | Detects model mismatch between index and queries; tells you when to re-embed. |
| `text_hash` (optional) | metadata | Hash of the embedded text, to skip re-embedding unchanged records. |
| `created_at` / `updated_at` (optional) | metadata | Auditing and incremental re-indexing. |

Implemented in `searchlab/vector_index.py`: vector + `payload` (`title`, `category`, `date`, `description`),
index-level `metadata` (`embedding_model`, `dimension`, `metric`, `embedded_text`, `doc_count`, `created_at`, ...).
