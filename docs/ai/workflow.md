# Task workflow

This is the required loop for **any implementation or fix task**. Work through
the phases in order. Do not skip ahead.

Small talk, questions, explanations and read-only investigation are exempt —
just respond. Everything that edits code follows all four phases.

## Version control is the human's

By default the agent does **not** touch git — no `git add`, `commit`, `push`,
`checkout`, `reset`, `rebase`, `merge`, or branch operations. The task ends at
the Phase 4 summary with a *suggested* commit message; the human stages and
commits after reviewing the diff.

Exception: when the human **explicitly asks** the agent to deal with git — fix
a bad merge, sort out a conflict, recover a lost commit, rewrite a message,
craft a branch — the agent does it. Even then: read the repo state first
(`git status`, `git log`, `git diff`), explain what you are about to run and
why before running anything history-changing (`reset --hard`, `push --force`,
`rebase`, `filter-branch`), and never force-push a shared branch without a
clear go-ahead.

---

## Phase 1 — Plan (stop for approval)

Produce a short plan and present it to the human. Do **not** write or edit code
yet. The plan contains:

1. **Goal** — the task restated in one or two sentences.
2. **Files to touch** — each path with a one-line reason.
3. **Steps** — the ordered list of changes.
4. **Tests** — which tests will be added or updated, and the cases they cover
   (see [`conventions/testing.md`](conventions/testing.md)).
5. **Risks / assumptions / open questions** — anything ambiguous, anything you
   are guessing, anything that could break elsewhere.

Then stop and wait. The human approves the plan or adjusts it. Only start
Phase 2 once they have.

## Phase 2 — Implement

- Follow the approved plan. If reality forces a material deviation, pause and
  say so before continuing.
- Apply [`conventions/code-style.md`](conventions/code-style.md) and the
  relevant `architecture/` document.
- One logical change at a time. Keep the diff minimal — no drive-by
  reformatting or unrelated refactors.

## Phase 3 — Test

- Write or update tests per [`conventions/testing.md`](conventions/testing.md).
- Run the suite and lint yourself:

  ```bash
  uv run pytest                       # full offline suite (auto-excludes -m e2e)
  uv run ruff check .                 # lint gate
  uv run ruff format app/<files> tests/<files>   # format only the files you touched
  ```

  (`ruff format` is not yet enforced repo-wide — do not reformat files you did
  not otherwise change.)

- Do not hand back work with failing or unrun tests. If a piece genuinely
  cannot be covered by an automated test (needs a real LLM, embedding model or
  live Redis), state that explicitly and describe how you verified it by hand.

## Phase 4 — Summary

Close the task with a written summary containing:

1. **What changed** — files and the behaviour difference.
2. **Tests** — what was added, and the actual result of the run (`N passed`).
3. **Lint** — result of the ruff run.
4. **Skipped / assumed / follow-up** — anything left out, guessed, or worth a
   later ticket. Include any doc in `docs/ai/` that should be updated.
5. **Suggested commit message** — Conventional Commits style, matching the
   repo history (`feat:`, `fix:`, `chore:` …).
