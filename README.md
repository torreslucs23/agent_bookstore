# Virtual Library API

A FastAPI service for registering and searching books in a virtual library,
plus a LangChain-powered chatbot that answers Python programming questions.
Built with FastAPI, SQLModel/SQLite and LangChain/LangGraph, following a
router → service → repository (or agent) layering.

This is part of a larger technical assessment; a RAG-powered semantic search
over book/article content is planned to build on top of this same API.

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

Interactive API docs at `/docs` (Swagger) and `/redoc`.

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (or `pip`, using `requirements.txt`)
- Redis (only needed for persistent chat memory; optional for local dev)
- An OpenAI API key (only needed to get real answers from `/chat`)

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
`books` table are created automatically — no migrations needed.

## Running with Docker

Runs the API together with Redis (used for chat memory):

```bash
docker compose up --build
```

## Running tests

```bash
uv run pytest
```

The book test suite runs fully offline (SQLite in-memory). Chat endpoints
are not covered by automated tests since they require a real OpenAI key;
they were verified manually and with a fake LLM standing in for OpenAI.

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

## Project structure

```
app/
  ai/          # LangChain/LangGraph chat agent
  core/        # settings and database session
  models/      # SQLModel entities (books)
  repositories/ # data access layer
  schemas/     # request/response DTOs (pagination, chat)
  services/    # business logic
  routers/     # FastAPI route definitions
tests/         # pytest test suite
```
