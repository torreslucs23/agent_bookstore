# Code style

Applies to every code change. Where a file already does something differently,
match the file (see [`philosophy.md`](../philosophy.md) §2).

## Comments

- Default to **no comments**. Code, names and docstrings should carry the
  meaning.
- Add a comment only when something cannot be made obvious in code: a
  non-obvious *why*, a workaround for external behaviour, a subtle invariant, a
  deliberate trade-off. The existing code does this well — see the comments in
  `app/ai/chat_agent.py` and `app/ai/vector_store.py` explaining *why*, not
  *what*.
- Never narrate what the next line does.
- All comments in **English**.

## Docstrings

- Write a docstring for **every module, public class and public function or
  method you add or meaningfully change**.
- Format: triple-quoted, one imperative summary line stating intent. Add a
  short paragraph or `Args:` / `Returns:` / `Raises:` only when it is not
  obvious from the signature. Match the tone already in `app/ai/` and
  `app/core/database.py`.
- Trivial one-line helpers still get the one-line docstring.

## Typing

- Explicit annotations on every function signature — all parameters and the
  return type.
- New modules start with `from __future__ import annotations` (matches
  `app/ai/`, `app/core/settings.py`).
- Prefer `X | None` over `Optional[X]` in new code; `list[str]` over
  `List[str]`. `app/models/book.py` uses `Optional` — match it if you edit
  that file.

## Structure

- Early returns over nested `if`/`else`. Handle the error/edge case first.
- Full-word names, no abbreviations.
- No `print` for debugging — use `logging.getLogger(__name__)`.
- Keep layer boundaries (`architecture/`): routers do HTTP, services do
  business logic, repositories do data access, `app/ai/` adapters wrap
  external systems. Do not reach across a layer.

## Lint & format

`ruff` is a project dependency. `line-length` is 120 (`pyproject.toml`).

- `uv run ruff check .` — the lint gate. Must pass. CI runs it.
- `uv run ruff format <files you changed>` — format your own new/edited files.
  `ruff format` is **not** enforced repo-wide yet (the existing code predates
  it); adopting it is a separate one-time decision. Do not reformat files you
  did not otherwise change.

## Imports

Standard library, then third-party, then local (`app.…`), each group
separated by a blank line — the ordering ruff enforces.
