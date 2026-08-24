# STATUS

**Phase:** F (Foundations) — in progress
**Current step:** F0 (finish) — the two human-gated items are all that is left in Phase F
**Plan:** `docs/GRANDPLAN.md` (the step ladder). Checkboxes: `PROGRESS.md`.
**Session start:** `source scripts/env.sh` first — the toolchain is not on a fresh shell's PATH.

## Next 3 steps
1. **F0 (finish, human-gated)** — complete Docker Desktop first run (accept the subscription agreement, allow the elevation prompt), then set Resources → Memory to ~16 GB. Verify: `docker run hello-world`
2. **F0 (finish, human-gated)** — `cp .env.example .env` and add the three API keys. Verify: `make check-keys` exits 0. Then **tag `v0.0-foundations`** and Phase F closes
3. **P0.1** — define the `RootCauseClass` closed taxonomy, before the first LLM call

> **The tag is deliberately held.** F8 is done and its proof passed, but the plan
> closes a phase only when *every* step in it is done — and F0 is not. Tagging
> `v0.0-foundations` over a partial DoD is exactly the shortcut §12 warns about.

## Done
- Environment audited (2026-08-24)
- `docs/GRANDPLAN.md` written — 117 steps across Phases F, 0, 1, 2, 2.5, 3, 4, 5, 5.5a, 5.5b, 6
- **F0 (tooling half)** — JDK 21, kind 0.32.0, Helm 4.2.4, uv 0.12.5, k6 2.2.0, GNU make 4.4.1 all installed and verified. ADR-002 records the Git Bash decision
- **F1** — git init, directory tree, `.gitignore`, README stub
- **F2** — uv project, Python 3.12.7, PEP 735 dependency groups (agent/eval/ml/dev)
- **F3** — Makefile with all 34 targets stubbed and grouped
- **F4** — `sentinel/common/config.py`, `.env.example`, `make check-keys`, secret-leak tests
- **F5** — `sentinel/common/ledger.py`, price table, `make cost-report`
- **F6** — ADR template, ADR-000 (goals/constraints/non-goals), ADR-002 (dev environment)
- **F7** — this file, `learning-log.md`, `what-didnt-work.md`, `interview-defense.md`, `PROGRESS.md`
- **F8** — pre-commit (ruff format, ruff check, detect-secrets, large-file and private-key checks). Proof passed: a commit carrying a well-known example AWS access-key id was rejected and HEAD did not move. (The literal key is deliberately not written here — the scanner blocks this file if it is, which is itself a nice confirmation)

## Open questions
- **k6 vs Locust** for load generation — decide at P1.11. k6 is installed, so the default is k6 unless Locust wins on a specific need
- Which frontier provider is ranker (A) vs judge (B) — decide at P0.7 from Phase 0 conformance data, record as ADR-004
- ~~WSL2 vs Git Bash~~ — **decided in F0**, see ADR-002

## Blockers
- **Docker daemon.** Docker Desktop 4.87.0 was installed 2026-08-24 and has never completed first run: `%APPDATA%\Docker` holds only a `.trackid`, there is no engine log, and no `docker-desktop` WSL distro exists. The pipe answers but every API call returns 500. Completing first run requires accepting the Docker Subscription Service Agreement and an elevation prompt — **a human has to do this**. Afterwards, set Resources → Memory to ~16 GB. Gates all of Phase 1
- **API keys.** None of `GROQ_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` are set. `cp .env.example .env` and fill in; verify with `make check-keys`. Gates Phase 0
- **Spec §16 not in repo.** `docs/interview-defense.md` is a scaffold; F7 calls for §16 pasted verbatim with placeholders intact. Drop the spec document into the repo and reconcile the question numbering

## Environment (measured 2026-08-24)
32 GB RAM / 16 CPU — full profile viable. Windows 11, Git Bash, repo on NTFS (ADR-002).
Installed: JDK 21.0.12 (pinned per-project via `scripts/env.sh`; global `JAVA_HOME` still points at jdk-17 and is deliberately untouched), kind 0.32.0, Helm 4.2.4, uv 0.12.5, k6 2.2.0, GNU make 4.4.1, kubectl 1.28.2, Maven 3.9.6, Node 20.10.0, git 2.43.0, Python 3.12.7 via uv.
