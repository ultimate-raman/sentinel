# STATUS

**Phase:** F (Foundations) — complete but untagged; Phase 0 underway
**Current step:** P0.3 (agent work, IN PROGRESS — Gemini adapter verified live; Groq client and `_groq_complete` checked locally without an API request; shared `structured_call` remains)
**Read first:** [`AGENTS.md`](../AGENTS.md) — the session contract, tool-agnostic
**Source spec:** [`docs/SPEC.md`](SPEC.md) · **Ladder:** [`docs/GRANDPLAN.md`](GRANDPLAN.md) · **Checkboxes:** [`PROGRESS.md`](../PROGRESS.md)
**Session start:** `source scripts/env.sh` first — the toolchain is not on a fresh shell's PATH.

## Next 3 steps

> **ADR-007 replaced the provider strategy on 2026-08-25**, mid-P0.3. Two APIs, not four:
> **Gemini** for the entire main path, **Groq** for the judge and nothing else. Both have a
> free and a paid tier on one endpoint, so dev→final is a billing change, not a vendor change.
> ADR-006 is superseded. **The Ollama blocker is gone** — there is no Ollama.

1. **P0.3 — AGENT, in progress** — provider abstraction, `sentinel/common/llm.py`: one `structured_call(model_id, schema, system, user)` over **Gemini and Groq**; retry-once-on-parse-failure; every call ledgered with a real `node`. Proof: all four schemas round-trip through both providers in one test run. **Done so far:** result types, the live-checked Gemini adapter, the Groq client, and `_groq_complete` using JSON object mode with the unchanged schema in the system prompt. Local checks exercised the installed SDK through a simulated HTTP connection: request contents, raw text, usage counts, empty content, missing usage, and error propagation without retries. A new regression test exposes missing usage being recorded as zero; `make verify` currently stops at that failure. **Next:** get the human's response to this test unit and explicit approval for nullable ledger token fields, then explain and change one unit at a time. Shared dispatch, parse/retry/ledger logic and the provider round-trip tests remain unwritten. No live Groq request was sent. The human explicitly authorised committing and pushing the failing regression test and notes on 2026-09-01; this approval does not cover the proposed public token-field change. The slice remains unfinished.
2. **F0 (finish) — HUMAN** — **tag `v0.0-foundations`** and Phase F closes. Nothing technical is outstanding
3. **P0.4 — AGENT, after P0.3** — `spike/schema_conformance.py`, now a smoke round-trip plus ~20 calls on the weakest pair. **The keyword-portability worry is resolved and was misplaced** (see Done below): on `response_json_schema`, Gemini supports `prefixItems`, `$ref`/`$defs` and `additionalProperties` by name, so no P0.2 schema needs changing. The live issue is instead **`maxLength`**, which no Gemini schema field supports — the 400-char observation cap is enforced only by Pydantic on return, so part of P0.4's retry rate is that one field and must not be read as model quality

## Done
- **Note clarity and instructions (2026-09-01).** Named Gemini's required fields, data types and allowed values explicitly; consolidated overlapping schema explanations and removed conflicting claims. At the human's request, AGENTS.md now requires searching and merging existing notes, concrete wording, minimal corrections and an agent-owned editorial check. Commit and push are explicitly authorised for this documentation revision; runtime remains at `5ea7246`.
- **Interview-note revision (2026-08-31).** At the human's request, rewrote the cost, retry,
  and model-pinning answers and updated AGENTS.md's notes guidance: completed-project interview
  framing, clear mechanisms and trade-offs, no progress narration or unsupported claims.
  No runtime changes; the human accepted the revision and authorised its commit and push.
- **ADR-008: the Gemini model ladder is pinned (2026-08-26).** Every model id the repo contained
  was dead — all three `prices.py` rows (`gemini-2.5-*`) return **404**, retired to new accounts
  *inside this project's lifetime*, while still appearing in `models.list()`. Probing every rung
  with a real `Evidence` call settled it: **`gemini-3.5-flash-lite` → `gemini-3.6-flash` →
  `gemini-3.1-pro-preview`**, pinned ids, never the `-latest` aliases (the ledger records the
  string sent, so a moving alias makes two runs incomparable under one label). Three failure codes
  were distinguished and mean different things: **404** entitlement, **429** quota, **503** load.
  `gemini-3.7-flash` is the current latest and is **not** used — 503 on two probes 20 min apart.
  Swept through `SPEC.md` §10 and the toolchain box, `prices.py`, and ADR-007's header (amended,
  reasoning left unedited). **New standing rule: a model id enters this repo only after a
  successful call to it**, never from a listing or a docs page
- **The free tier has no Pro quota — ADR-007 qualified (2026-08-26).** `gemini-3.1-pro-preview`
  and `gemini-pro-latest` both return 429. dev→final is still a billing change rather than a
  vendor change, but the top rung is **unexercisable until billing is enabled**, so §10's all-Pro
  ablation arm cannot run before then and any frontier reported now covers the bottom two rungs
  only. Recorded in SPEC §10 and in ADR-007's amendment note
- **Reasoning tokens are billed output and reported outside `candidates_token_count` (2026-08-26).**
  Measured: one triage-sized call on Flash returned **151 candidate + 1398 thinking** tokens.
  Reading the obvious field alone would under-report that call **10.3x** — and Flash-Lite reports
  zero thinking tokens, so every cheap-path development run would have confirmed the wrong
  implementation. `_gemini_complete` sums both
- **Gemini's schema field settled (2026-08-26).** `response_json_schema`, **not** `response_schema`. The two are mutually exclusive: the latter is a restricted OpenAPI 3.0 subset, the former takes JSON Schema — which is what `model_json_schema()` emits. Both require `response_mime_type="application/json"` alongside; omitting it is a silent no-op that returns unconstrained prose with no error. **`maxLength` is unsupported on both**, making P0.2's 400-char cap a return-side Pydantic check rather than a sampling constraint
- **The seam contract amended (2026-08-26).** An adapter returns raw text plus token counts **and** raises `SchemaRejectedError` on an outright refusal — the one irreducibly vendor-specific question, since Google's and Groq's 400 shapes differ. Rule: *the adapter owns every question whose answer is vendor-specific, and nothing whose answer is not.* Swept through `llm.py`, `structured-outputs.md`, `GRANDPLAN.md` P0.3 and `interview-prep.md`
- **F0 (keys) — 2026-08-25.** Credentials in `.env`; `make check-keys` exits 0 with `Ready. run_tier=dev`. **Phase F has nothing technical outstanding — it needs only the `v0.0-foundations` tag**
- **The spec is now a living document (2026-08-25)** — `SPEC.md` is edited in place when direction changes, each edit citing the ADR that forced it. The previous policy froze the spec and logged departures in a GRANDPLAN §2 ledger; that produced a second document to read alongside the first. `git log docs/SPEC.md` is the audit trail. **§2.1–2.3 of GRANDPLAN still hold departures written under the old policy** and have not been folded into the spec — an open question below
- **ADR-007 swept through the repo (2026-08-25)** — SPEC §0.4/§2.2/§2.4/§10, GRANDPLAN P0.3–P0.8 (and §2.4 deleted), AGENTS.md's read-only rule, `config.py` (`REQUIRED_PROVIDERS`/`UNUSED_PROVIDERS` replace the dev/final sets; `can_run_final()` deleted as unknowable from a key), `check_keys.py` (no more `--final`), `prices.py` (paid Gemini rows + a `<provider>-free:*` split), `.env.example`, `llm.py`, both note files, and `what-didnt-work.md`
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
- **ADR-007 (2026-08-25)** — one API per role, superseding ADR-006: **Gemini** for the whole main path (tiered Flash-Lite/Flash/Pro), **Groq** for the judge only. Two providers because SPEC §8.4 forbids the judge sharing the ranker's family — methodology, not cost — and that is the *only* reason for the second. Both have free and paid tiers on one endpoint, so `SENTINEL_RUN_TIER=dev|final` now records billing state rather than selecting vendors. Still stamped on every ledger line. ADR-006's four-provider dev/final split is superseded, with its reasoning kept unedited
- **F7** — STATUS, learning-log, what-didnt-work, interview-defense, PROGRESS
- **F8** — pre-commit (ruff format, ruff check, detect-secrets, large-file and private-key checks). Proof passed: a commit carrying a well-known example AWS access-key id was rejected and HEAD did not move. (The literal key is deliberately not written here — the scanner blocks this file if it is, which is itself a nice confirmation)
- **Spec saved and reconciled (2026-08-25)** — `docs/SPEC.md` added as the source document; the F1 tree and F3 Makefile were built from GRANDPLAN's *references* to it and had drifted. Both now match: §3 layout exactly, and all 35 of §17's targets present
- **P0.2** — `agent/schemas.py`: `TriageResult`, `Evidence`, `Hypothesis`, `Remediation` per SPEC §6.4, all `extra="forbid"`. `tests/test_schemas.py` asserts the constraints reach the *emitted* JSON Schema (`maxLength: 400`, confidence `minimum`/`maximum`, `minItems: 1` on `supporting_evidence`), not merely that Pydantic enforces them. `uv run python -m agent.schemas` prints all four. **`TriageResult`'s field list is derived, not quoted** — the spec never defines it; see GRANDPLAN §2.3. Also established: docstrings are promoted into the emitted schema and are therefore model-facing prose, enforced by a test (see `what-didnt-work.md`)
- **P0.1** — `agent/models.py`: `RootCauseClass` (13-member closed enum) and `MECHANISM_CLASS_REGISTRY` keyed by the four families with held-out variants. `tests/test_models.py` hardcodes the SPEC §5.3 planned catalog's fault→class mapping and asserts full coverage in both directions

## Open questions
- **Groq generation errors and unknown usage.** `_groq_complete` preserves provider errors rather than calling them schema rejections or fabricating counts. The 2026-09-01 test confirms that the ledger still turns absent usage into zero. Proposed accounting: nullable token counts, no computed cost without counts, and a cost report that distinguishes incomplete totals from known spending. Proposed retry policy: provider errors propagate without automatic retries; only returned text failing JSON parsing or local validation gets one correction request. Human response and the record-field approval remain outstanding. JSON-mode schema adherence for the planned Llama judge still needs live verification through a ledgered call. See [the reproduced ledger failure](what-didnt-work.md#defaulting-missing-token-usage-to-zero--2026-09-01).
- **GRANDPLAN §2.1–2.3 predate the living-spec policy.** The eval-harness move to Phase 2.5, the taxonomy timing, and the `TriageResult` derivation are still recorded as *deviations* rather than folded into `SPEC.md`. Consistent would be to move them in and delete §2; not yet done, and deliberately not done silently
- **`prices.py` Gemini rates are placeholders.** Marked `TO BE VERIFIED at P0.5` in `price_source`. No cost figure may be published until they are quoted from the pricing page
- **`TriageResult`'s true shape.** Derived from the §6.2 topology box, not quoted from the spec (GRANDPLAN §2.3). If the spec's own field list ever surfaces, reconcile `agent/schemas.py` against it and **re-run P0.4** rather than assuming the conformance numbers carry over
- **k6 vs Locust** for load generation — decide at P1.11. k6 is installed, so it is the default unless Locust wins on a specific need
- ~~Which frontier provider is ranker vs judge~~ — **settled by ADR-007**: ranker is Gemini (Google), judge is Groq (Llama). P0.7 now writes ADR-004 to justify the *separation*, not to choose the pair
- ~~WSL2 vs Git Bash~~ — **decided in F0**, see ADR-002

## Blockers
- **P0.3 accounting correction awaits explicit approval.** Allowing `None` in the public `CallRecord` token fields and `null` in their saved JSON values changes their data contract (AGENTS.md §4). `test_failed_call_without_usage_is_unknown_not_free` is intentionally failing; the runtime fix and cost-report changes have not started. Resume the same unit sequence after the human responds; do not begin another ladder step.
- ~~Ollama not installed~~ — **dissolved 2026-08-25** by ADR-007. Ollama is no longer part of the design, so there is nothing to install
- ~~Free-tier API keys~~ — **cleared 2026-08-25.** Gemini and Groq both set. The OpenAI, Anthropic and Cerebras keys are also present but nothing reads them; `make check-keys` reports them as unused
- ~~Docker daemon~~ — **cleared 2026-08-25**
- ~~Spec §16 not in repo~~ — **cleared 2026-08-25**, `docs/SPEC.md` added and §16 copied into `interview-defense.md` verbatim

## Environment (measured 2026-08-25)
32 GB RAM / 16 CPU host — full profile viable. Windows 11, Git Bash, repo on NTFS (ADR-002).
Docker Desktop: server 29.7.2, 16 GB allocated, 16 CPUs, overlayfs, WSL2 backend.
Installed: JDK 21.0.12 (pinned per-project via `scripts/env.sh`; global `JAVA_HOME` still points at jdk-17 and is deliberately untouched), kind 0.32.0, Helm 4.2.4, uv 0.12.5, k6 2.2.0, GNU make 4.4.1, kubectl 1.28.2, Maven 3.9.6, Node 20.10.0, git 2.43.0, Python 3.12.7 via uv.
