# STATUS

**Phase:** F (Foundations) — one item from closing; Phase 0 underway in parallel
**Current step:** P0.3 (agent work, BLOCKED on keys) · F0 (finish, human) — API keys are now the critical path
**Read first:** [`AGENTS.md`](../AGENTS.md) — the session contract, tool-agnostic
**Source spec:** [`docs/SPEC.md`](SPEC.md) · **Ladder:** [`docs/GRANDPLAN.md`](GRANDPLAN.md) · **Checkboxes:** [`PROGRESS.md`](../PROGRESS.md)
**Session start:** `source scripts/env.sh` first — the toolchain is not on a fresh shell's PATH.

## Next 3 steps

> **P0.2 is done.** The next agent step, P0.3, is the first one that makes an LLM call — so
> the key blocker below is now on the critical path rather than running in parallel.

1. **F0 (finish) — HUMAN, now blocking** — `cp .env.example .env` and add **two free keys**: Groq (console.groq.com) and Gemini (aistudio.google.com). Neither needs a card. Verify: `make check-keys` exits 0. Then **tag `v0.0-foundations`** and Phase F closes
2. **P0.3 — AGENT, needs the keys above** — provider abstraction, `sentinel/common/llm.py`: one `structured_call(model_id, schema, system, user)` over OpenAI, Anthropic, Groq, Ollama; retry-once-on-parse-failure; every call ledgered with a real `node`. Proof: the same schema round-trips through all four providers in one test run
3. **P0.4 — AGENT, needs the keys** — `spike/schema_conformance.py`, 20 calls × 4 schemas × 4 models. Note for whoever runs it: `Hypothesis` is the only one of the four whose schema emits a `$ref`/`$defs` (from `RootCauseClass`); if a provider fails on that schema alone, suspect `$ref` resolution before suspecting the model

## Done
- Environment audited (2026-08-24)
- `docs/GRANDPLAN.md` written — 117 steps across Phases F, 0, 1, 2, 2.5, 3, 4, 5, 5.5a, 5.5b, 6
- **F0 (tooling)** — JDK 21, kind 0.32.0, Helm 4.2.4, uv 0.12.5, k6 2.2.0, GNU make 4.4.1 installed and verified. ADR-002 records the Git Bash decision
- **F0 (Docker)** — Docker Desktop first run completed 2026-08-25. Server 29.7.2, **16 GB / 16 CPUs**, `docker-desktop` WSL distro running, `docker run hello-world` passed
- **F1** — git init, directory tree, `.gitignore`, README stub
- **F2** — uv project, Python 3.12.7, PEP 735 dependency groups (agent/eval/ml/dev)
- **F3** — Makefile, all 44 targets stubbed and grouped
- **F4** — `sentinel/common/config.py`, `.env.example`, `make check-keys`, secret-leak tests
- **F5** — `sentinel/common/ledger.py`, price table, `make cost-report`
- **F6** — ADR template, ADR-000 (goals/constraints/non-goals), ADR-002 (dev environment)
- **ADR-006 (2026-08-25)** — two-tier provider strategy: develop free (Gemini + Groq + Cerebras + Ollama), pay ~$10-15 only for the final scored run. `SENTINEL_RUN_TIER=dev|final`, stamped on every ledger line so the tiers can never be silently averaged. Resolves the spec's own §0.4-vs-§2.2 contradiction
- **F7** — STATUS, learning-log, what-didnt-work, interview-defense, PROGRESS
- **F8** — pre-commit (ruff format, ruff check, detect-secrets, large-file and private-key checks). Proof passed: a commit carrying a well-known example AWS access-key id was rejected and HEAD did not move. (The literal key is deliberately not written here — the scanner blocks this file if it is, which is itself a nice confirmation)
- **Spec saved and reconciled (2026-08-25)** — `docs/SPEC.md` added as the read-only source document; the F1 tree and F3 Makefile were built from GRANDPLAN's *references* to it and had drifted. Both now match: §3 layout exactly, and all 35 of §17's targets present
- **P0.2** — `agent/schemas.py`: `TriageResult`, `Evidence`, `Hypothesis`, `Remediation` per SPEC §6.4, all `extra="forbid"`. `tests/test_schemas.py` asserts the constraints reach the *emitted* JSON Schema (`maxLength: 400`, confidence `minimum`/`maximum`, `minItems: 1` on `supporting_evidence`), not merely that Pydantic enforces them. `uv run python -m agent.schemas` prints all four. **`TriageResult`'s field list is derived, not quoted** — the spec never defines it; see GRANDPLAN §2.3. Also established: docstrings are promoted into the emitted schema and are therefore model-facing prose, enforced by a test (see `what-didnt-work.md`)
- **P0.1** — `agent/models.py`: `RootCauseClass` (13-member closed enum) and `MECHANISM_CLASS_REGISTRY` keyed by the four families with held-out variants. `tests/test_models.py` hardcodes the SPEC §5.3 planned catalog's fault→class mapping and asserts full coverage in both directions

## Open questions
- **`TriageResult`'s true shape.** Derived from the §6.2 topology box, not quoted from the spec (GRANDPLAN §2.3). If the spec's own field list ever surfaces, reconcile `agent/schemas.py` against it and **re-run P0.4** rather than assuming the conformance numbers carry over
- **k6 vs Locust** for load generation — decide at P1.11. k6 is installed, so it is the default unless Locust wins on a specific need
- Which frontier provider is ranker (A) vs judge (B) — decide at P0.7 from conformance data, record as ADR-004
- ~~WSL2 vs Git Bash~~ — **decided in F0**, see ADR-002

## Blockers
- **Free-tier API keys.** `GROQ_API_KEY` and `GOOGLE_API_KEY` are unset. Both are no-card signups. `cp .env.example .env`, fill in, verify with `make check-keys`. **Now the critical path**: P0.1 and P0.2 are done and made no LLM calls, so P0.3 onward is fully blocked on this. It is also the only thing left in Phase F.
  The paid pair (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) is **not** a blocker: per ADR-006 it is needed only for the final scored suite, and `make check-keys` does not fail on it. `make check-keys FINAL=1` when that day comes
- ~~Docker daemon~~ — **cleared 2026-08-25**
- ~~Spec §16 not in repo~~ — **cleared 2026-08-25**, `docs/SPEC.md` added and §16 copied into `interview-defense.md` verbatim

## Environment (measured 2026-08-25)
32 GB RAM / 16 CPU host — full profile viable. Windows 11, Git Bash, repo on NTFS (ADR-002).
Docker Desktop: server 29.7.2, 16 GB allocated, 16 CPUs, overlayfs, WSL2 backend.
Installed: JDK 21.0.12 (pinned per-project via `scripts/env.sh`; global `JAVA_HOME` still points at jdk-17 and is deliberately untouched), kind 0.32.0, Helm 4.2.4, uv 0.12.5, k6 2.2.0, GNU make 4.4.1, kubectl 1.28.2, Maven 3.9.6, Node 20.10.0, git 2.43.0, Python 3.12.7 via uv.
