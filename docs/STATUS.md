# STATUS

**Phase:** F (Foundations) — not started
**Current step:** F0 — close environment gaps
**Plan:** `docs/GRANDPLAN.md` (the step ladder). Spec: the Project Sentinel build document.

## Next 3 steps
1. **F0** — install kind, helm, uv, JDK 21; start Docker Desktop (16 GB); obtain Groq + OpenAI + Anthropic keys
2. **F1** — git init, repo skeleton, .gitignore, README stub
3. **F2** — uv project, Python 3.12, dependency groups

## Done
- Environment audited (2026-08-24)
- `docs/GRANDPLAN.md` written — ~130 steps across Phases F, 0, 1, 2, 2.5, 3, 4, 5, 5.5a, 5.5b, 6

## Open questions
- **WSL2 vs Git Bash** for the dev environment — decide in F0, record as ADR-002. A mid-project switch costs a day
- **k6 vs Locust** for load generation — decide at P1.11
- Which frontier provider is ranker (A) vs judge (B) — decide at P0.7 from Phase 0 conformance data

## Blockers
- Docker daemon not running
- No API keys set (need three: Groq, OpenAI, Anthropic)
- Java 17 installed; spec wants 21

## Environment (measured 2026-08-24)
32 GB RAM / 16 CPU — full profile viable. Docker 24.0.7, kubectl 1.28.2, Maven 3.9.6, Node 20.10.0, git 2.43.0.
Missing: kind, helm, uv, k6, JDK 21.
