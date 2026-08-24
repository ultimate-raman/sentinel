#!/usr/bin/env python3
"""Keep the per-tool agent instruction files in sync with AGENTS.md.

**The problem this solves.** Different coding agents look for different files.
`AGENTS.md` is the cross-tool standard and most agents read it natively, but
Claude Code prefers `CLAUDE.md` and Gemini CLI reads *only* `GEMINI.md`. The
obvious approach -- copy the guidance into each -- guarantees that whichever
file the current tool doesn't read goes stale, silently, and the next agent
works from outdated instructions.

So there is exactly one source of truth, `AGENTS.md`, and every per-tool file is
a generated pointer with no content of its own. `--check` fails if any pointer
has drifted, which turns "remember to keep them in sync" into a pre-commit hook.

    python scripts/sync_agent_docs.py           # regenerate pointers
    python scripts/sync_agent_docs.py --check   # fail if any pointer drifted

Stdlib only, and deliberately so: this runs as a pre-commit hook under whatever
bare `python` is on PATH, with no venv and no dependency on uv.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = "AGENTS.md"

# tool file -> the tool it exists for.
#
# Two harnesses, deliberately: Codex reads AGENTS.md directly, and Claude Code
# loads AGENTS.md because CLAUDE.md imports it. Nothing else is in scope. Adding
# a third tool later is one line here plus one path in the hook's `files` regex --
# which is the argument for not carrying a speculative one now.
POINTERS: dict[str, str] = {
    "CLAUDE.md": "Claude Code",
}

# The bare `@AGENTS.md` line is an import directive: tools that support it inline
# the file's contents rather than relying on the model to choose to go and read
# it. That is strictly stronger than prose saying "read AGENTS.md", so it comes
# first. The prose below it is the fallback for tools that do not import.
TEMPLATE = """<!-- GENERATED FILE -- DO NOT EDIT.
     Source: {source}
     Regenerate: python scripts/sync_agent_docs.py
     A pre-commit hook fails if this file drifts from the generator. -->

# {title}

@{source}

If your tool did not resolve that import, read [{source}]({source}) now — it is
this repository's session contract and the single source of truth.

<!-- Generated for {tool}. Add nothing here: the generator overwrites it and a
     pre-commit hook fails on drift. Guidance goes in {source}. Machine-local
     overrides go in a gitignored *.local.md, never here. -->
"""


def render(filename: str, tool: str) -> str:
    return TEMPLATE.format(source=SOURCE, title=Path(filename).stem, tool=tool)


def main(argv: list[str]) -> int:
    check_only = "--check" in argv

    if not (ROOT / SOURCE).exists():
        print(f"error: {SOURCE} is missing — it is the source of truth", file=sys.stderr)
        return 1

    drifted: list[str] = []
    for filename, tool in POINTERS.items():
        path = ROOT / filename
        expected = render(filename, tool)
        actual = path.read_text(encoding="utf-8") if path.exists() else None

        if actual == expected:
            continue

        if check_only:
            reason = "missing" if actual is None else "drifted from the generator"
            drifted.append(f"  {filename}  ({reason})")
        else:
            path.write_text(expected, encoding="utf-8", newline="\n")
            print(f"  wrote {filename}")

    if check_only and drifted:
        print("Per-tool agent docs are out of sync with the source:", file=sys.stderr)
        print("\n".join(drifted), file=sys.stderr)
        print(
            f"\nGuidance belongs in {SOURCE}, never in a per-tool file.\n"
            "Fix with: python scripts/sync_agent_docs.py",
            file=sys.stderr,
        )
        return 1

    if check_only:
        print(f"Per-tool agent docs are in sync with {SOURCE}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
