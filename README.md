# Virtual Library API

A FastAPI service for registering and searching books in a virtual library.
Built with FastAPI, SQLModel and SQLite, following a router → service →
repository layering.

This is the first part of a larger technical assessment; the following
stages (a Langchain-based chatbot and a RAG-powered semantic search over
book/article content) are planned to build on top of this same API.

## Features

- Register books (title, author, publication date, summary)
- List books with pagination
- Search books by title or author
- Get, update and delete a book by id
- Interactive API docs at `/docs` (Swagger) and `/redoc`

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (or `pip`, using `requirements.txt`)

## Running locally

1. Copy the environment file:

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

```bash
docker compose up --build
```

## Running tests

```bash
uv run pytest
```

## Project structure

```
app/
  core/        # settings and database session
  models/      # SQLModel entities and schemas
  repositories/ # data access layer
  services/    # business logic
  routers/     # FastAPI route definitions
tests/         # pytest test suite
```
