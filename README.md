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
│   ├── consulta-semantica.md      # query spec
│   └── servidor-mcp.md            # MCP server spec
├── src/
│   ├── config.py                  # parameters (model, chunk, top_k, table) + secrets from .env
│   ├── notes.py                   # read .md, parse frontmatter, chunking
│   ├── db.py                      # pgvector connection, schema, upsert, sync
│   ├── index.py                   # indexing script (Phase 1)
│   ├── query.py                   # semantic query (Phase 2)
│   └── mcp_server.py              # MCP server exposing the search as a tool
├── data/notes/                    # the devotionals to index (.md)
├── tests/                         # tests for the deterministic parts (parsing/chunking)
└── evals/                         # golden set + quality measurement (to be built)
```

## Using via MCP

The semantic search is also exposed as an **MCP tool**, so any MCP client
(Claude Code, Claude Desktop, an agent) can query the devotionals in natural
language. The server only *retrieves* — the client's LLM writes the answer.
Spec: [`specs/servidor-mcp.md`](specs/servidor-mcp.md).

**Tool:** `buscar_devocionais(pergunta: str, k: int = 3)`

- `pergunta`: the question (non-empty). `k`: 1 to `MCP_K_MAX` (10); default `TOP_K`.
- Returns a list sorted by `score` (desc), each item with `dia`, `data`, `trecho`
  and `score` (cosine similarity, 3 decimals). Text only, never vectors.
- Results are not cut by `SCORE_MIN`; the tool description tells the client that
  scores below it are weak matches.
- Errors (empty question, `k` out of range, DB or embeddings failure) come back as
  short messages — no stack trace, connection string or key.

**Requirements:** Python 3.10+ (the `mcp` SDK 2.x; the project venv uses 3.12).

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

**Run / inspect:**

```bash
.venv/bin/python src/mcp_server.py          # stdio server (a client starts it)
.venv/bin/mcp dev src/mcp_server.py         # MCP Inspector in the browser
```

**Connect to Claude Code** (absolute paths, and the venv's `python`):

```bash
claude mcp add devocionais -- /abs/path/.venv/bin/python /abs/path/src/mcp_server.py
```

Then, in a new Claude Code session in this folder, ask something like
*"O que eu já refleti sobre ansiedade nos meus devocionais?"* — Claude calls
`buscar_devocionais` and cites the `dia`/`data` of the passages it used.

**Example** — a real call (`k=1`, trecho truncated; only `dia-001` is public in
this repo, the other devotionals are personal and git-ignored):

```text
buscar_devocionais(pergunta="como lidar com a ansiedade?", k=1)
```

```json
[
  {
    "dia": 1,
    "data": "2026-01-01",
    "trecho": "**Versículo:** \"Não andeis ansiosos por coisa alguma; antes, em tudo, sejam os vossos pedidos conhecidos diante de Deus pela oração e súplica, com ações de graç…",
    "score": 0.524
  }
]
```

In a real Claude Code session, the question *"O que eu já refleti sobre medo nos
meus devocionais?"* made Claude call `buscar_devocionais` twice on its own (two
phrasings, `k=8` and `k=5`), cite `dia`/`data` for every passage it used, and
discard two weak matches it judged off-topic.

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
