# Development environment

Reference detail that a session needs *occasionally*. The handful of facts needed **every**
session live in `AGENTS.md` §5; this file holds the rest, so the always-loaded contract stays
short.

## Shell and OS

Windows 11, **Git Bash with Windows-native binaries**, repository on NTFS at
`C:\Elysium\Sentinel`. The decision and its rejected alternatives are in
[ADR-002](decisions/ADR-002-dev-environment.md).

kind runs its nodes on Docker Desktop's Linux backend, so the *cluster* is genuine Linux even
though the tooling is not. That distinction is what makes the choice defensible: the thing
under evaluation is the cluster.

## Why `source scripts/env.sh` is mandatory

Two separate problems, both of which look like a broken install:

1. **Stale PATH.** winget writes the toolchain into the *persisted* user PATH, but a process
   started before the install keeps its inherited environment for its whole life, and every
   shell it spawns inherits the stale copy in turn. A tool can be installed and still be
   invisible to the current session.
2. **Drive-letter colons.** `PATH` is colon-separated, so a raw `C:\Users\...` entry splits
   in two at its own colon and neither half is a directory. Every Windows path entering
   `PATH` goes through `cygpath -u` first.

The lesson generalises: verify a path with `command -v`, not `[ -d ]` — a path that *tests*
fine can still be unusable in a colon-separated list. See `what-didnt-work.md`.

## Toolchain

| Tool | Version | Notes |
|---|---|---|
| JDK | 21.0.12 (Temurin) | **Pinned per-project** by `scripts/env.sh`. The user-level global `JAVA_HOME` still points at `jdk-17` and is deliberately untouched — repointing a machine-wide toolchain to fix one project breaks an unrelated build weeks later with no trail back |
| Python | 3.12.7 | Managed by `uv`. Run things as `uv run <cmd>` |
| kind | 0.32.0 | Kubernetes distribution *inside a container* |
| Helm | 4.2.4 | Templating engine + release manager |
| uv | 0.12.5 | Resolver + venv manager |
| k6 | 2.2.0 | Load generation (or Locust — decided at P1.11) |
| GNU make | 4.4.1 (ezwinports) | Resolves `/usr/bin/sh` correctly from Git Bash |
| Docker Desktop | server 29.7.2 | 16 GB, 16 CPUs, WSL2 backend, overlayfs |
| kubectl | 1.28.2 | Slightly behind the kind node version — acceptable |
| Maven | 3.9.6 | |
| Node | 20.10.0 | Phase 6 only |

Host: 32 GB RAM, 16 logical CPUs — the full profile is viable; the `lite` profile is built as
a deliverable rather than a necessity.

## Python project

`package = false` — this is a repo of coordinated subsystems, not a distribution. `pytest`
sets `pythonpath = ["."]`, so `sentinel/`, `faults/`, `eval/`, `agent/` and `mcp/` import as
top-level packages without an editable install.

PEP 735 dependency groups: `agent`, `eval`, `ml`, `dev`. **The eval path must never need
torch** — a harness run on a laptop should not drag a CUDA wheel behind it, and the `ml`
group is Phase 5.5a/6 only. Groups are the mechanism that keeps that true rather than merely
intended.

A note on `platform/`: it shadows a stdlib module name, and is safe because it has no
`__init__.py`. It is only a namespace-package portion, and regular modules always beat
namespace portions in the import system's resolution order.

## Session commands

`AGENTS.md` §1 covers *when* to run these three; this is *what each one actually touches*.

| Command | Reads | Writes | Blocks on |
|---|---|---|---|
| `make status` | git log + `docs/agent-handoff.md` + `docs/GRANDPLAN.md`, live | nothing | never |
| `make checkpoint STEP=<id>` | that step's Build/Proof from `docs/GRANDPLAN.md` | appends a block to `docs/agent-handoff.md` | never — scaffolds, does not verify |
| `make checkpoint` (no STEP) | the latest OPEN/BLOCKED block | refreshes `PROGRESS.md` if stale | any field in the block still reads `TODO` |
| `make progress` | git log | regenerates `PROGRESS.md` | never |
| `make verify` | — | — | any test, lint, format, or drift check |

`make status` never writes anything — it derives "which steps are done" straight from commit
subjects (`scripts/progress.py`), the same computation that produces `PROGRESS.md`, so the two
can't disagree. `PROGRESS.md` on disk is only a cached copy of that computation, refreshed by
`make progress` or by `make checkpoint`'s verify path.

**Direction of the handoff block matters.** It is written by the session that is *stopping* —
`make checkpoint --verify` blocks that session from reporting success while any field still reads
`TODO`. The session that starts next only *reads* it; nothing technically forces that session to
finish it before starting something else, which is why AGENTS.md states that half as a rule
rather than a second hook.

**Commit subjects gate all of the above.** `scripts/check_commit_msg.py`, run by the
`commit-msg` hook, accepts four shapes: a real step ID (`P0.3:`), `wip:` plus anything, `ADR-NNN:`,
or a housekeeping prefix (`docs:`, `chore:`, `test:`, `fix:`, `refactor:`, `meta:`). Only the
first shape ticks a step in `PROGRESS.md` — `wip:` and `ADR-NNN:` are accepted by the hook but
match nothing in `scripts/progress.py`'s step-detection regex, so they tick nothing. That is
deliberate: neither one is a finished step.

## Guardrails

`pre-commit` runs on every commit:

| Hook | What it catches |
|---|---|
| ruff format / ruff check | Style and lint. Both autofix, which means a first commit attempt can fail and need re-staging — that is normal |
| detect-secrets | Credentials, against a committed baseline. **Covers prose too** — do not paste an example key into a Markdown file |
| detect-private-key, check-added-large-files (1 MB), check-yaml, check-merge-conflict | The usual |
| agent-docs-in-sync | `CLAUDE.md` matches the `AGENTS.md` generator |
| progress-derived-from-git | `PROGRESS.md` matches git history |
| commit-msg-names-step | Commit subject names a real ladder step |

`make verify` runs the equivalent set on demand, which is what to use before handing off.

## Provider tiers

Development runs entirely on free tiers; the paid frontier pair is used only for the final
scored suite. `SENTINEL_RUN_TIER=dev|final` selects, and is stamped on every ledger line.
Full reasoning in [ADR-007](decisions/ADR-007-one-api-per-role.md), which supersedes ADR-006.
