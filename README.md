# Context Interpretation — Semantic search / RAG over devotionals

A **semantic search** system over my **devotional** notes: I ask a question in
natural language and retrieve the most relevant passages **by meaning**, not by
exact keyword — surfacing **several different days that share the same sense**.
It's the foundation for a full RAG (Retrieval-Augmented Generation) pipeline.

A learning project from my [AI Engineer journey](AI-Engineer-Journey.md) — the
goal is to feel, in practice, embeddings driving semantic search end to end.

## Why it exists

Keyword search fails when the answer uses different words. Embeddings solve this:
they turn text into vectors in a space where "similar things sit close together."
Asking *"how do I deal with anxiety?"* should surface the passage about
*"do not be anxious about anything"* — even if the question never contains the
word "anxiety."

Guiding principle of the project: **data comes from the system, language comes
from the LLM.** The LLM never receives vectors — it receives text. Vectors only
serve to *find* the right text.

## How it works

The system has two phases:

**1. Indexing (offline — `python src/index.py`)**
1. Load the devotionals (`data/notes/`, `.md` files with `dia`/`data` frontmatter).
2. Split each one into pieces (chunking — currently: 1 day = 1 chunk).
3. Embed each piece (API call to the embedding model).
4. Store vector + text + `dia`/`data` in pgvector (Supabase), via upsert.
5. Sync: remove vectors of devotionals that no longer exist in the folder.

**2. Query (per question) — to be built**
1. Embed the question (API call to the embedding model).
2. Search by cosine similarity in pgvector.
3. Return the `k` closest passages, as text (with `dia`/`data`), by score.

## Stack

- **Python** — indexing and query scripts.
- **pgvector on Supabase** — vector database (direct connection via connection string).
- **Embedding model** — OpenAI `text-embedding-3-small` (1536 dims).

## Structure

```
.
├── CLAUDE.md                      # project conventions (permanent rules)
├── specs/
│   ├── indexacao.md               # indexing spec (what + acceptance criteria)
│   └── consulta-semantica.md      # query spec
├── src/
│   ├── config.py                  # parameters (model, chunk, top_k, table) + secrets from .env
│   ├── notes.py                   # read .md, parse frontmatter, chunking
│   ├── db.py                      # pgvector connection, schema, upsert, sync
│   └── index.py                   # indexing script (Phase 1)
├── data/notes/                    # the devotionals to index (.md)
├── tests/                         # tests for the deterministic parts (parsing/chunking)
└── evals/                         # golden set + quality measurement (to be built)
```

## How quality is measured (evals)

Search is probabilistic, so quality is measured with a **golden set**: a set of
questions paired with the passage that *should* show up. The eval runs the
questions through the query and computes, for example, recall@3 (how often the
right passage appears in the top-3). It's what turns "gut feeling" into a number
— and the number guides every parameter tweak.

## Status

🚧 Under construction. **Phase 1 (Indexing) done.** Current phase: query (Phase 2).

- [x] Conventions (`CLAUDE.md`) and specs (indexing + query)
- [x] Parameters decided (`text-embedding-3-small`/1536, chunk = 1 day, `k=3`)
- [x] Indexing: devotionals → chunks → vectors in pgvector (with sync)
- [ ] Query: question → most relevant passages (`src/query.py`)
- [ ] Eval suite (golden set + recall@k)
- [ ] Full RAG (plug in the LLM to write the final answer)
