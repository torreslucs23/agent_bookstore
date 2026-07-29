# Virtual Library API

A FastAPI service for registering and searching books in a virtual library,
plus a LangChain/LangGraph chatbot that answers Python programming questions
and can search a semantic index of Python articles and the book catalog
(RAG) to ground its answers. Built with FastAPI, SQLModel/SQLite,
LangChain/LangGraph and FAISS, following a router → service →
repository/agent layering.

This covers all three parts of a technical assessment: a REST API (books),
a conversational agent (chatbot), and semantic search over a document
corpus (RAG), combined into a single application.

## Features

### Books

- Register books (title, author, publication date, summary)
- List books with pagination
- Search books by title or author
- Get, update and delete a book by id

### Chatbot

- Ask Python programming questions and get answers from an OpenAI model
- Conversation memory per `thread_id`, persisted in Redis via a LangGraph
  checkpointer (falls back to in-memory if Redis is unreachable)
- Fetch the full message history of a thread
- Can search the semantic index (see below) as a tool, to answer questions
  about a specific book or about topics covered by the indexed articles

### Semantic search (RAG)

- A small corpus of Python articles (`app/ai/documents/articles/`) plus the
  current book catalog (title, author, summary) are embedded and indexed in
  a FAISS vector store
- Embeddings are generated locally (CPU, no external API call) with
  `fastembed`, using a small multilingual model — no OpenAI key needed for
  search itself, only for the chatbot's final answer
- The index is built lazily, on the first search, and cached in memory for
  the life of the process
- Documents are chunked with `RecursiveCharacterTextSplitter` (800 chars,
  120 overlap) before embedding, so long content stays precise instead of
  being averaged into one blurry vector; each chunk keeps `parent_id` +
  `chunk_index`/`chunk_count` metadata to trace it back to its source
- `POST /books/{book_id}/content` uploads a PDF with a book's full content —
  its text is extracted (`pypdf`), chunked and added to the *same* index (no
  rebuild), with every chunk tagged `book_id` so search results can be
  linked back to that book
- `GET /documents/search` exposes search directly (results include
  `book_id`/`chunk_index` when applicable); the chat agent uses the same
  index as a tool, now retrieving up to 6 chunks instead of 4
- **Multi-query search**: each search also runs against an English
  translation of the query (via the OpenAI model, when a key is configured),
  merging both result sets and keeping each chunk's best score. This helps
  a lot when the indexed content is in a different language than the
  question — e.g. an English book searched with a Portuguese question — since
  the local multilingual embedding model's cross-lingual alignment alone
  isn't always strong enough. Falls back to single-language search if no
  `OPENAI_API_KEY` is set. The extra call is a single short translation
  (a few dozen tokens), so the added cost per search is negligible
- `GET /documents` lists every chunk currently indexed (optionally filtered
  by `book_id`) — useful to inspect what's actually in the index, since
  FAISS itself has no browser/admin UI
- `DELETE /books/{book_id}/content` removes every indexed chunk for that
  book (both its summary and any uploaded PDFs) from the vector store; the
  book record itself is untouched

Interactive API docs at `/docs` (Swagger) and `/redoc`.

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (or `pip`, using `requirements.txt`)
- Redis (only needed for persistent chat memory; optional for local dev)
- An OpenAI API key (only needed to get real answers from `/chat`; semantic
  search works without it)

## Running locally

1. Copy the environment file and set `OPENAI_API_KEY`:

```bash
cp .env.example .env
```

2. Sync dependencies:

```bash
uv sync
```

3. Run the application:

```bash
uv run uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`, with docs at
`http://localhost:8000/docs`. On startup, the SQLite database and the
`books` table are created automatically — no migrations needed. The first
call to `/documents/search` or `/chat` downloads the local embedding model
(a few hundred MB, cached afterwards), so it's noticeably slower than
subsequent calls.

## Running with Docker

Runs the API together with Redis (used for chat memory):

```bash
docker compose up --build
```

## Running tests

```bash
uv run pytest
```

The book test suite runs fully offline (SQLite in-memory) and never
triggers the embedding model, so it stays fast. Chat and semantic search
endpoints are not covered by this automated suite — chat needs a real
OpenAI key, and the embedding model is heavy to pull into CI — but both
were verified manually end-to-end (real FAISS search, and a fake LLM
standing in for OpenAI to test the tool-calling flow).

## Example: chatbot usage

```bash
# Start a new conversation
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Como criar uma lista em Python?"}'
# -> {"thread_id": "…", "answer": "..."}

# Continue the same conversation
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "E uma tupla?", "thread_id": "<thread_id from above>"}'

# Fetch the full history of a thread
curl http://localhost:8000/chat/<thread_id>
```

## Example: semantic search

```bash
curl "http://localhost:8000/documents/search?query=como%20usar%20decorators&k=2"
```

Returns the most relevant indexed chunks (articles/books) with a similarity
score (FAISS L2 distance — lower means more similar), plus `book_id` and
`chunk_index`/`chunk_count` when the result comes from a book.

## Example: uploading content for a book

```bash
curl -X POST http://localhost:8000/books/1/content \
  -F "file=@artigo.pdf;type=application/pdf"
# -> {"book_id": 1, "chunks_indexed": 9}
```

Only PDF is accepted. Text is extracted page by page, then chunked and
merged into the existing FAISS index immediately — no restart needed for it
to show up in `/documents/search` or in the chatbot's answers. Scanned PDFs
without a text layer (image-only pages) return no extractable text and a
400 error, since there's no OCR step.

## Example: inspecting and clearing a book's indexed content

```bash
# See everything currently indexed for a given book
curl "http://localhost:8000/documents?book_id=1"

# See the whole index (articles + every book)
curl "http://localhost:8000/documents"

# Remove all indexed chunks for a book (e.g. before re-uploading a new PDF)
curl -X DELETE http://localhost:8000/books/1/content
# -> {"book_id": 1, "chunks_deleted": 3}

# Wipe the ENTIRE index (sample articles included) to start from a blank
# slate and only index your own uploaded PDFs from then on
curl -X DELETE http://localhost:8000/documents
# -> {"chunks_deleted": 12}
```

The sample articles are only loaded the first time the index is built; once
cleared, nothing reloads them automatically — restart the app if you want
them back.

## Project structure

```
app/
  ai/          # LangChain/LangGraph chat agent, RAG tool and FAISS index
    documents/articles/  # sample article corpus for semantic search
  core/        # settings and database session
  models/      # SQLModel entities (books)
  repositories/ # data access layer
  schemas/     # request/response DTOs (pagination, chat, document search)
  services/    # business logic
  routers/     # FastAPI route definitions
tests/         # pytest test suite
```
