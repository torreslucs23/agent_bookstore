# Chat agent & RAG

Everything under `app/ai/` is an **adapter over an external system**. The rest
of the app depends on these classes, not on LangChain/FAISS/OpenAI directly.
Full behavioural notes are in `README.md`; this is what an agent must not
break.

## Vector store — `app/ai/vector_store.py`

- FAISS index, created **lazily** on the first `add_book_content`. Importing
  the app or running the CRUD tests must never load the embedding model.
- **Starts empty and stays honest**: the only way documents enter is an
  explicit upload (`POST /books/{book_id}/content`). No auto-seeding from disk
  or from the SQLite catalog. Do not add any.
- Every chunk's metadata carries `book_id` so results trace back to a book;
  also `parent_id` (`book:<id>`), `chunk_index`, `chunk_count`.
- Chunking: `RecursiveCharacterTextSplitter`, `CHUNK_SIZE = 800`,
  `CHUNK_OVERLAP = 120`.
- Mutations go through `self._lock` (the store is shared across requests).
- Indexing failures are swallowed with `logger.warning(..., exc_info=True)`
  and reported as `0` chunks — a bad upload does not 500.

## Retriever — `DocumentService.search` (`app/services/document_service.py`)

- `similarity_search_with_score` (L2 distance, lower = closer) on the query
  as-is.
- If a `QueryTranslator` is configured, the query is also translated to
  English and searched again; results are merged and de-duplicated by chunk
  id, keeping each chunk's best (lowest) score. No key → this step is skipped
  silently.
- The chat agent retrieves through the **same** path via the
  `search_knowledge_base` tool (`app/ai/tools.py`), top `k = 6`.

## Chat agent — `app/ai/chat_agent.py`

- LangGraph `create_agent` with a guardrailed system prompt (library + Python
  only, answers in Portuguese).
- Redis checkpointer (`RedisSaver`) with a native 4h TTL, `refresh_on_read`
  (sliding window). Falls back to `InMemorySaver` if Redis is down.
- `SummarizationMiddleware` collapses history once a thread hits
  `SUMMARIZATION_TRIGGER_MESSAGES = 15`.
- `ChatOpenAI` is constructed with `api_key or "not-configured"` so an absent
  key never blocks app startup — only an actual chat request fails. Keep this.

## Rules for changing `app/ai/`

- Anything that calls an external API must be **injectable** (constructor
  argument) so tests can pass a fake — follow how `DocumentService` takes
  `translator` and `ChatService` takes `agent`. See
  [`conventions/testing.md`](../conventions/testing.md).
- Failure of an optional external system is logged and degraded, never raised
  into a request path that did not need it.
- New tunables (chunk size, k, TTL, trigger counts) are module-level constants
  with an explaining comment, like the ones already there — not literals
  inline.
