#!/usr/bin/env python3
"""Consistency checks for the harness-agnostic AI-agent docs.

Fails (exit 1) if:
  * a root pointer file is missing or no longer points at docs/ai/index.md;
  * a relative Markdown link inside docs/ai/ targets a file that does not exist.

Standard library only, so it runs anywhere with no install.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs" / "ai"
INDEX_REF = "docs/ai/index.md"

POINTER_FILES = [
    "CLAUDE.md",
    "AGENTS.md",
    "GEMINI.md",
    ".cursorrules",
    ".clinerules",
    ".windsurfrules",
    ".github/copilot-instructions.md",
]

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def check_pointers() -> list[str]:
    problems: list[str] = []
    for name in POINTER_FILES:
        path = REPO_ROOT / name
        if not path.is_file():
            problems.append(f"missing pointer file: {name}")
            continue
        if INDEX_REF not in path.read_text(encoding="utf-8"):
            problems.append(f"pointer file does not reference {INDEX_REF}: {name}")
    return problems


def check_internal_links() -> list[str]:
    problems: list[str] = []
    for md_file in sorted(DOCS_DIR.rglob("*.md")):
        for raw_target in LINK_RE.findall(md_file.read_text(encoding="utf-8")):
            target = raw_target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md_file.parent / target).resolve()
            if not resolved.exists():
                rel = md_file.relative_to(REPO_ROOT)
                problems.append(f"broken link in {rel}: {raw_target}")
    return problems


def main() -> int:
    if not DOCS_DIR.is_dir():
        print(f"error: {DOCS_DIR.relative_to(REPO_ROOT)} does not exist", file=sys.stderr)
        return 1

    problems = check_pointers() + check_internal_links()
    if problems:
        print("AI-docs consistency check failed:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    print("AI-docs consistency check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
