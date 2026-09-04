# Software philosophy

Non-negotiable principles for this codebase. When a decision is not covered by
a more specific document, decide with these.

## 1. Readable over clever

Write code the next person can read top to bottom without running it. A longer,
obvious solution beats a short, dense one. If a line needs a comment to be
understood, first try to make the line not need one.

## 2. Match the surrounding code

Consistency inside a file beats any global rule. Copy the naming, layering,
quote style, and error handling already used in the module you are editing.
New modules follow the closest existing sibling.

## 3. Handle errors at the edges

Each layer owns its kind of failure:

- **Routers** turn bad input and missing resources into HTTP responses
  (`HTTPException`, status codes).
- **Services** carry business rules and raise the error when a rule is broken.
- **Repositories** do data access only — they do not know about HTTP.
- **AI adapters** (`app/ai/`) degrade: an unreachable optional dependency
  (Redis, OpenAI) is logged with `exc_info=True` and falls back, it does not
  crash a request that did not need that dependency.

Use early returns to deal with the failure case first and keep the happy path
unindented.

## 4. No premature abstraction

Duplication is cheaper than the wrong abstraction. Extract a helper on the
third real use, not the first. Do not add a layer, a base class, or a config
knob for a need that does not exist yet.

## 5. Explicit over implicit

Explicit type annotations on every signature. Explicit return values. Explicit
names — full words, no abbreviations. No hidden global state; dependencies are
passed in (the app already injects services through `app.state` and `Depends`).

## 6. Small, focused units

A function does one thing. A module has one responsibility. If you cannot
describe it in one sentence without "and", split it.

## 7. Dependencies are a cost

Every new package is maintenance, supply-chain risk, and install weight. Do not
add one without asking the human first, and prefer the standard library or a
package already in `pyproject.toml`.

## 8. Tests ship with the change

A change is not done when the code works — it is done when it is covered and
the suite passes (see [`workflow.md`](workflow.md) Phase 3). Tests are never a
follow-up task.

## 9. Keep the system honest

Behaviour should reflect only what was asked for. Example already in the code:
the vector store starts empty and is populated *only* by an explicit upload —
nothing is auto-seeded. Preserve properties like this; do not add magic.
