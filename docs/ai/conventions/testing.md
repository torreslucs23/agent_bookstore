# Testing

Keep it simple. The whole suite must stay **fast, offline and deterministic**,
and it ships with the change (see [`workflow.md`](../workflow.md) Phase 3).
No TDD mandate — tests can come right after the code, in the same task.

## Layout

```
tests/
  conftest.py            # shared fixtures + offline fakes (root, visible to both folders)
  unit/                  # one function, called directly with fakes, no HTTP
  integration/           # an endpoint hit through the TestClient
```

A new test file goes in `tests/unit/` or `tests/integration/` by its kind —
never loose in `tests/`. Shared fixtures stay in `tests/conftest.py`; do not
add a per-folder `conftest.py` unless a fixture is genuinely specific to one
kind.

## Two kinds of test, and when to write which

| Kind | What it looks like here | Write one for… |
|------|-------------------------|----------------|
| **Integration** (most of the suite) | hit an endpoint through the `TestClient` and assert the HTTP response — see `tests/integration/test_book.py`, `test_chat.py`, `test_documents.py` | **every endpoint**: happy path + one validation failure (422/400) + not-found where the route has that path |
| **Unit** | call one function directly with fakes, no HTTP — see `tests/unit/test_document_service.py`, `test_pdf_loader.py` | any real logic in a service or `app/ai/` adapter: branching, merging, parsing, edge cases |

If you are unsure which to write: an endpoint gets an integration test; a
function with an `if` in it gets a unit test.

## Never hit a real external system

No test calls a real LLM, embedding model, Redis, or the network. The fakes
live in `tests/conftest.py` and are injected with FastAPI dependency
overrides:

| Real thing | Fixture / fake |
|------------|----------------|
| database | `session` (in-memory SQLite) via the `client` / `document_client` fixtures |
| `ChatAgent` / OpenAI | `fake_chat_agent` + the `chat_client` fixture (real `ChatService`, fake agent) |
| `DocumentService` / FAISS (router tests) | `fake_document_service` + the `document_client` fixture |
| `VectorStoreIndex`, `QueryTranslator` (unit tests) | small local fakes in the test module, e.g. `FakeIndex` in `tests/unit/test_document_service.py` |

Prefer a fake passed through a fixture over `monkeypatch` of internals — the
seams already exist (`app/main.py` builds the services, routers read them via
`Depends`). `monkeypatch` is fine for a module-level function with no seam
(see `PdfReader` in `tests/unit/test_pdf_loader.py`).

## Shape of a test

Arrange / Act / Assert, blank line between the sections, one behaviour per
test, named `test_<unit>_<condition>`:

```python
def test_send_message_rejects_empty_message(chat_client):
    response = chat_client.post("/chat", json={"message": ""})

    assert response.status_code == 422
```

Reuse a factory helper when a payload repeats (`_payload` in
`tests/integration/test_book.py`).

## Heavy / e2e tests

A test that genuinely needs a real key or the embedding model is marked and
excluded from the default run:

```python
@pytest.mark.e2e
def test_real_rag_roundtrip(): ...
```

`pytest` (local and CI) runs `-m "not e2e"` automatically. Run them on purpose
with `uv run pytest -m e2e`. If a behaviour can only be checked this way, say
so in the task summary and describe the manual check you did.

## Running

```bash
uv run pytest                        # full offline suite, fast
uv run pytest tests/unit             # only the unit tests (tight inner loop)
uv run pytest tests/integration      # only the endpoint tests
uv run pytest tests/integration/test_chat.py   # one module
uv run pytest --cov=app --cov-report=term-missing   # with coverage (CI does this)
```

Coverage is a **signal, not a target**: it shows what is untested, not what is
well tested. CI fails if total coverage drops below the floor in
`.github/workflows/ci.yml`. Aim high in `services/` and `repositories/` (that
is the logic); `app/ai/` will be lower because its real value is the
mocked-boundary tests plus manual checks.
