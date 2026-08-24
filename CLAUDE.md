<!-- GENERATED FILE -- DO NOT EDIT.
     Source: AGENTS.md
     Regenerate: python scripts/sync_agent_docs.py
     A pre-commit hook fails if this file drifts from the generator. -->

# CLAUDE

Read **[AGENTS.md](AGENTS.md)** — the session contract for this repository. It is
tool-agnostic on purpose, and it is the single source of truth.

It covers: the session-start sequence, what each document in the set is for and
who writes it, the non-negotiable session-end checklist, the project invariants,
and the environment facts a fresh session cannot guess.

**Do not add guidance to this file.** It exists only so Claude Code finds its way to
`AGENTS.md`, and it is overwritten by the generator. If something needs to
change, change `AGENTS.md`.
