# Books CRUD

Pattern: `router → service → repository → SQLite`. Reference implementation is
the `Book` stack (`app/models/book.py`, `app/repositories/book_repository.py`,
`app/services/book_service.py`, `app/routers/book_router.py`). A new entity
mirrors it end to end.

## Model layer (`app/models/`)

SQLModel with the split used by `Book`:

- `XBase(SQLModel)` — the shared fields, with `Field(index=True)` where lookups
  happen.
- `XCreate(XBase)` — create payload.
- `XUpdate(SQLModel)` — every field `Optional`, for `PATCH` partial updates.
- `XRead(XBase)` — response shape, adds `id`.
- `X(XBase, table=True)` — the table, `__tablename__` set explicitly, `id`
  primary key.

## Repository layer (`app/repositories/`)

- Pure data access. Every method takes `session: Session` as its first
  argument.
- List methods return `tuple[list[X], int]` — the page plus the total count.
- Uses `select`, `session.get`, `func.count`, `.ilike` for search. No
  `HTTPException`, no logging of business events.

## Service layer (`app/services/`)

- Business rules and orchestration.
- Raises `HTTPException` for client-facing errors — this codebase puts the
  404 in the service (`BookService.get_by_id`), keep that placement.
- Wraps list results into `Page[T]` (`app/schemas/pagination.py`).

## Router layer (`app/routers/`)

- Thin. `Query`/`Path` validation with bounds, `response_model`, explicit
  `status_code`, `Depends(get_session)`.
- Register the router in `app/routers/routers.py` with its prefix and tag.

## Pagination

Always return `Page[T]` — `{ items, total, skip, limit }` — so the client
knows the full count regardless of page size. Query bounds match the existing
routes: `skip` `ge=0` (default 0), `limit` `ge=1, le=100` (default 20).

## Database

`app/core/database.py` creates the engine and calls
`SQLModel.metadata.create_all` on startup — no migrations. A new table just
needs its model imported somewhere reachable at import time.
