# Virtual Library API

A FastAPI service that combines three parts into one application:

1. **Books CRUD** — a REST API backed by SQLite to register and manage books.
2. **Chat agent** — a LangChain/LangGraph agent that answers general Python
   questions and questions about the library catalog, with per-user
   conversation memory persisted in Redis (4h idle session expiry).
3. **Book content RAG** — PDFs can be uploaded for any book; their text is
   chunked, embedded and indexed in a FAISS vector store, keyed to the book's
   id, so both a direct search endpoint and the chat agent can retrieve from
   it.

Layering: `router → service → repository` for the CRUD part, `router →
service → agent/vector store` for the AI parts.

## Project structure

```
app/
  ai/                     # chat agent, RAG tool, PDF loader, FAISS index
    chat_agent.py         # LangGraph agent: system prompt, summarization, Redis checkpointer
    vector_store.py        # chunking, embeddings, FAISS index (starts empty; user uploads populate it)
    pdf_loader.py           # PDF -> raw text extraction
    query_translation.py    # optional EN translation for cross-language retrieval
    tools.py                # search_knowledge_base tool exposed to the agent
  core/                   # settings, DB engine/session
  models/                 # SQLModel entities (Book)
  repositories/           # data access layer (Book)
  schemas/                # request/response DTOs
  services/               # business logic (Book, Chat, Document)
  routers/                # FastAPI route definitions
tests/                    # pytest suite (Books CRUD, fully offline)
```

## Part 1 — Books CRUD (SQLite)

Entity `Book` (`app/models/book.py`): `title`, `author`, `publication_date`,
`summary`, plus an auto-generated `id`. Stored in SQLite via SQLModel
(`app/core/database.py`); the engine and tables are created automatically on
startup — no migrations required.

Endpoints (prefix `/books`):

| Method | Path                     | Description                          |
|--------|--------------------------|---------------------------------------|
| GET    | `/books`                 | Paginated list (`skip`, `limit`)      |
| GET    | `/books/search/title`    | Paginated search by title (`ilike`)   |
| GET    | `/books/search/author`   | Paginated search by author (`ilike`)  |
| GET    | `/books/{book_id}`       | Get one book                          |
| POST   | `/books`                 | Create a book                         |
| PATCH  | `/books/{book_id}`       | Partial update                        |
| DELETE | `/books/{book_id}`       | Delete a book                         |

Pagination always returns `{ items, total, skip, limit }` (`Page[T]`,
`app/schemas/pagination.py`), so the client knows the total count regardless
of the page size requested.

## Part 2 — Chat agent (Python tutor + Redis sessions)

### Agent flow

```mermaid
flowchart TD
    User -->|"POST /chat {thread_id, message}"| ChatService
    ChatService --> ChatAgent["ChatAgent (LangGraph)"]

    ChatAgent <-->|"load/save state, TTL 4h"| Redis[(Redis checkpointer)]
    ChatAgent -->|"thread hits 15 msgs"| Summarizer[SummarizationMiddleware]
    Summarizer -->|"collapses old messages"| Redis

    ChatAgent -->|"question about uploaded book content?"| Tool[search_knowledge_base tool]
    Tool --> DocumentService
    DocumentService --> FAISS[(FAISS index)]
    FAISS -->|"top-k chunks"| DocumentService --> Tool --> ChatAgent

    ChatAgent -->|"final answer"| ChatService --> User
```

`app/ai/chat_agent.py` builds a LangGraph `create_agent` (via
`langchain.agents`) with:

- **System prompt**: instructs the model to act as the library's assistant,
  specialized in Python, answering in Portuguese, and to use the
  `search_knowledge_base` tool only when a question could be answered by
  indexed content (a book whose content was uploaded) — not for generic
  Python questions.
- **Per-thread memory**: every conversation is identified by a `thread_id`.
  State (message history) is persisted through a LangGraph checkpointer, so
  the same `thread_id` continues the same conversation across requests/process
  restarts.

### Session storage & 4h idle expiry (Redis)

The checkpointer is `RedisSaver` (`langgraph-checkpoint-redis`), configured
with:

```python
RedisSaver(
    redis_url=redis_url,
    ttl={"default_ttl": SESSION_TTL_MINUTES, "refresh_on_read": True},  # 240 min = 4h
)
```

- Every checkpoint/write key Redis stores for a thread gets a **native Redis
  TTL of 4 hours**. There's no cron job or background sweep — expired keys are
  simply removed by Redis itself.
- `refresh_on_read=True` means the TTL is reset both when the user **sends a
  new message** (a write happens) and when the history is merely **read**
  (`GET /chat/{thread_id}`). In practice this is a sliding window: as long as
  there's *any* activity on the thread — sending a message or just looking at
  it — the session survives; only 4 hours of complete silence lets it expire.
- Once a thread's keys expire, its history is gone. The *same* `thread_id`
  can still be reused afterward — the agent will simply treat it as a brand
  new, empty conversation rather than erroring out.
- If Redis is unreachable at startup, the app falls back to an in-memory
  checkpointer (`InMemorySaver`) so local dev without Docker still works —
  memory is then lost on process restart and has no TTL behavior.

### Context summarization strategy

Long conversations are handled with `SummarizationMiddleware`:

```python
SUMMARIZATION_TRIGGER_MESSAGES = 15   # trigger once the thread hits 15 messages
SUMMARIZATION_KEEP_MESSAGES = 1       # keep only the most recent message verbatim
```

Once a thread accumulates 15 messages, the middleware asks the same LLM to
collapse everything except the last message into a single summary message,
which replaces the older ones in the state sent to the model going forward.
This keeps the prompt size bounded for long-running conversations instead of
growing unbounded (and re-billing the full history on every turn), while
still preserving the gist of everything discussed earlier in the thread.

Endpoints (prefix `/chat`):

| Method | Path              | Description                                             |
|--------|-------------------|----------------------------------------------------------|
| POST   | `/chat`           | Send a message. Omit `thread_id` to start a new session.  |
| GET    | `/chat/{thread_id}` | Fetch the full message history of a thread (refreshes its TTL). |

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Como criar uma lista em Python?"}'
# -> {"thread_id": "...", "answer": "..."}

curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "E uma tupla?", "thread_id": "<thread_id from above>"}'

curl http://localhost:8000/chat/<thread_id>
```

## Part 3 — Book content RAG (PDF upload → chunks → FAISS)

### How a book gets searchable content

1. **The book must already exist as an entity** (Part 1) — `POST /books`
   creates the row in SQLite and returns its `id`.
2. **Upload the PDF for that book**: `POST /books/{book_id}/content` with a
   `multipart/form-data` file. The route:
   - rejects anything that isn't a PDF,
   - extracts text page by page with `pypdf` (`app/ai/pdf_loader.py`), then
     concatenates all pages into one string,
   - splits that string into overlapping chunks and adds them to the FAISS
     index, **tagging every chunk's metadata with `book_id`** so results can
     always be traced back to the originating book,
   - returns `{ "book_id": ..., "chunks_indexed": <n> }`.

```bash
curl -X POST http://localhost:8000/books/1/content \
  -F "file=@artigo.pdf;type=application/pdf"
# -> {"book_id": 1, "chunks_indexed": 9}
```

Scanned PDFs with no text layer (image-only pages) return no extractable
text and a `400` — there is no OCR step.

### Embedding strategy

- The index **starts completely empty**. Nothing is auto-loaded at startup —
  no sample corpus, no automatic indexing of the SQLite book catalog. The
  only way a document ends up in FAISS is through the upload endpoint
  (`POST /books/{book_id}/content`), which calls `add_book_content`
  explicitly. This keeps the vector store an accurate reflection of exactly
  what the user chose to upload — nothing shows up in `/documents/search` or
  in the chat agent's answers that wasn't put there on purpose.
- Embeddings are generated **locally, on CPU**, using `fastembed` with
  `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
  (`app/ai/vector_store.py`). No external API call and no OpenAI key is
  needed for embedding/search itself — only the chat agent's final answer
  needs `OPENAI_API_KEY`.
- A multilingual model was chosen on purpose: questions are typically in
  Portuguese, while uploaded book content may be in English (or a mix) — a
  multilingual embedding space keeps both close enough in the vector space
  for cross-language matches.
- The underlying FAISS store object itself is only created **lazily**, on
  the first upload — importing/booting the app (and running the CRUD test
  suite) never pays the embedding-model loading cost unless a book's content
  is actually uploaded.
- New content is **appended** to the same FAISS index (`add_documents`)
  instead of rebuilding it from scratch on every upload, so uploads stay
  cheap regardless of how much is already indexed.

### Chunking strategy

- `RecursiveCharacterTextSplitter` (`langchain_text_splitters`), `chunk_size
  = 800` chars, `chunk_overlap = 120` chars.
- Splitting by chunks (instead of embedding a whole book/article as one
  vector) keeps each embedding focused on a narrow, coherent piece of text —
  a giant document averaged into a single vector loses the fine-grained
  detail a query is usually looking for.
- The overlap avoids losing a sentence's meaning by cutting it exactly at a
  chunk boundary.
- Every chunk's metadata carries `parent_id` (e.g. `book:3`), `chunk_index`
  and `chunk_count`, so chunks from the same source can be identified,
  ordered, or filtered by book even though they're stored as separate FAISS
  entries, plus `book_id` to trace a chunk back to the book it was uploaded
  for.

### Retriever strategy

- `DocumentService.search` (`app/services/document_service.py`) runs a
  **similarity search with score** (`FAISS.similarity_search_with_score`,
  L2 distance — lower is more similar) against the query as-is.
- **Multi-query / cross-language retrieval**: the same query is also
  translated to English via the OpenAI model (`QueryTranslator`, a very
  small, single call) and searched again. Results from both searches are
  merged, de-duplicated by chunk id, keeping each chunk's best (lowest)
  score. This matters because the local multilingual embedding model's
  cross-lingual alignment isn't always strong enough on its own — e.g. an
  English-only book being asked about in Portuguese. If no `OPENAI_API_KEY`
  is configured, this step is skipped and search silently falls back to the
  single-language query — nothing breaks.
- The chat agent uses the **exact same retriever** as a tool
  (`search_knowledge_base`, `app/ai/tools.py`), requesting the top 6 chunks,
  formatted as `[source] title\ncontent` blocks for the LLM to read. The
  system prompt tells the agent to use this tool only for questions about
  a book whose content was uploaded, not for generic Python knowledge it
  already has — this avoids retrieving irrelevant chunks (and burning
  tokens) for questions the model can already answer directly.

Endpoints (prefix `/documents`):

| Method | Path                | Description                                                        |
|--------|---------------------|----------------------------------------------------------------------|
| GET    | `/documents/search` | Raw semantic search (`query`, `k`), same retriever the agent uses    |
| GET    | `/documents`        | List every indexed chunk, optionally filtered by `book_id`           |
| DELETE | `/documents`        | Wipe the whole index; it stays empty until new content is uploaded   |

Endpoints back on `/books` that manage a book's indexed content:

| Method | Path                        | Description                                             |
|--------|-----------------------------|------------------------------------------------------------|
| POST   | `/books/{book_id}/content`  | Upload a PDF, chunk + embed + index it under `book_id`      |
| DELETE | `/books/{book_id}/content`  | Remove every indexed chunk for that book (book row is kept) |

```bash
curl "http://localhost:8000/documents/search?query=como%20usar%20decorators&k=2"
curl "http://localhost:8000/documents?book_id=1"
curl -X DELETE http://localhost:8000/books/1/content
```

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (or `pip` with `requirements.txt`)
- Redis (only for persistent chat memory across restarts; optional for
  local dev — the app falls back to in-memory otherwise)
- An OpenAI API key (only needed for the chat agent's final answer and for
  the cross-language query translation; semantic search itself works
  without it)

## Running locally

```bash
cp .env.example .env       # set OPENAI_API_KEY
uv sync
uv run uvicorn app.main:app --reload
```

API at `http://localhost:8000`, docs at `http://localhost:8000/docs`
(Swagger) and `/redoc`. SQLite tables are created automatically on startup.
The first call to `/documents/search`, `/books/{id}/content` or `/chat`
downloads the local embedding model (a few hundred MB, cached afterward),
so it's slower than subsequent calls.

## Running with Docker (API + Redis)

```bash
docker compose up --build
```

Starts the API together with a Redis container used for chat session
storage (`REDIS_URL=redis://redis:6379` is wired automatically).

## Running tests

```bash
uv run pytest
```

The suite covers the Books CRUD (Part 1) fully offline against an in-memory
SQLite database, and never triggers the embedding model, so it stays fast.
Chat and semantic search (Parts 2–3) aren't in this automated suite — chat
needs a real OpenAI key and the embedding model is heavy to pull into CI —
but both were verified manually end-to-end.