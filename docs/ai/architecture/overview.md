# Architecture overview

FastAPI service with three parts: Books CRUD, a chat agent, and book-content
RAG. Full behavioural detail is in `README.md`; this document is the map an
agent needs before changing code.

## Two pipelines

```
Books CRUD:   router → service → repository → SQLite (SQLModel)
Chat / RAG:   router → service → (ChatAgent | VectorStoreIndex) → OpenAI / FAISS / Redis
```

Keep the arrows one-directional. A router never talks to a repository; a
service never builds an HTTP response.

## Folder map

| Path                | Responsibility                                            |
|---------------------|----------------------------------------------------------|
| `app/routers/`      | FastAPI routes: validation, status codes, `response_model` |
| `app/services/`     | business logic, orchestration, `HTTPException` for client errors |
| `app/repositories/` | data access (SQLModel `Session`), no HTTP knowledge       |
| `app/models/`       | SQLModel entities and their `Create`/`Update`/`Read` schemas |
| `app/schemas/`      | request/response DTOs that are not entities (`Page`, chat, document) |
| `app/core/`         | `settings`, DB engine/session, logging config             |
| `app/ai/`           | adapters over external systems: agent, vector store, PDF, translation |
| `tests/`            | pytest suite (offline)                                    |

## Wiring

Services are constructed once in the `lifespan` in `app/main.py`, stored on
`app.state`, and pulled into routes with a `Depends(get_*_service)` helper
defined in the router module. Any new cross-request singleton follows the same
pattern — construct in `lifespan`, expose via `app.state`, inject via `Depends`.
This is also the seam tests use to substitute fakes.

## Settings

`app/core/settings.py` — a frozen dataclass loaded from environment variables,
each with a default. Add new configuration there, give it a safe default, and
document it in `.env.example`.

## Optional dependencies degrade, they do not block

- **No Redis** → chat memory falls back to `InMemorySaver` (lost on restart, no
  TTL).
- **No `OPENAI_API_KEY`** → cross-language query translation is skipped;
  `ChatAgent` still constructs with a placeholder key and only fails on an
  actual chat request.
- **No upload yet** → the FAISS store is not even created; the embedding model
  is never loaded.

Preserve this property when adding features: importing the app and running the
test suite must never require a network call or a heavy model download.
