# AI agent standards — start here

This folder is the **single source of truth** for how any AI coding agent works
in this repository. It is written to be harness-agnostic: Claude Code, Cursor,
GitHub Copilot, Codex, Gemini, Cline and any future tool all read the same
documents through a thin pointer file at the repo root (`CLAUDE.md`,
`AGENTS.md`, `GEMINI.md`, `.cursorrules`, `.github/copilot-instructions.md`).
Those pointers contain no rules of their own — they only send you here.

## How to use this on every task

1. **Always read** [`philosophy.md`](philosophy.md) and
   [`workflow.md`](workflow.md). They are short and apply to everything.
2. **Then read the documents for the task at hand** from the table below,
   before writing or editing any code.
3. If a rule here conflicts with what you see in the code, the code you are
   editing wins for local style — follow the file you are in. Raise the
   conflict in your final summary so a human can reconcile the docs.

## Task routing

| If the task involves…                                  | Read                                             |
|--------------------------------------------------------|--------------------------------------------------|
| Any change to code (feature or fix)                    | [`workflow.md`](workflow.md)                      |
| Writing code: comments, docstrings, typing, lint       | [`conventions/code-style.md`](conventions/code-style.md) |
| Writing or changing tests                              | [`conventions/testing.md`](conventions/testing.md) |
| Where things live, wiring, settings, optional deps     | [`architecture/overview.md`](architecture/overview.md) |
| Books CRUD, models, pagination, DB access              | [`architecture/crud.md`](architecture/crud.md)   |
| Chat agent, vector store, RAG retrieval, LLM calls     | [`architecture/ai.md`](architecture/ai.md)       |

Questions, explanations and read-only investigation do not need the workflow —
just answer. The workflow is for changes.

## Keeping this current

When you notice the same mistake corrected twice, or a convention that is
followed in the code but not written down here, update the relevant file in
this folder as part of the task and mention it in your summary.

## Adding a new harness

Create a pointer file at the repo root with the name that harness reads, whose
entire content is: "Read `docs/ai/index.md` and follow it before doing
anything." Nothing else goes in that file.
