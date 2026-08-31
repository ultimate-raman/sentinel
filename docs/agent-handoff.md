# Agent handoff — the mid-step resume log

**Append-only. Newest block at the top. Never rewrite history.**

`make status` shows which *steps* are done, derived from git. This file covers what
git cannot know: what is happening **inside** the step in progress, and what the next
session should do first. Ladder steps run 30 minutes to 3 hours, so sessions routinely
end mid-step — a resumed session reads the top block here and continues from it.

Write a block whenever you are about to stop, especially unexpectedly:

```bash
make checkpoint STEP=P1.6      # scaffold a block, then fill the TODOs
```

**Status values:** `OPEN` (in progress) · `BLOCKED` (needs a human) ·
`READY` (verify passes, needs commit/review) · `DONE` (superseded, kept for history)

---

## [2026-09-01 00:18 IST] P0.3 — Provider abstraction — BLOCKED

- **Last tool:** Codex — preparing the test and notes commit/push explicitly requested by the human. Supersedes the previous block's statement that this unit has no commit/push approval.
- **Branch:** `master`, tracking `origin/master`
- **Goal of this step:** One structured call over Gemini and Groq with shared parsing, retry and cost accounting; this slice captures the missing-usage bug without changing runtime behaviour.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make checkpoint && make verify`. The latter currently fails at `test_failed_call_without_usage_is_unknown_not_free`; 54 other tests pass. Run lint, format and drift checks separately because `make verify` stops at the test failure.
- **In scope:** `tests/test_ledger.py`, `docs/STATUS.md`, `docs/interview-prep.md`, `docs/learning-log.md`, `docs/what-didnt-work.md`, and this handoff.
- **Done so far:** The regression test demonstrates missing usage saved as `(0, 0, 0.0)` instead of unknown values. Original error propagation and one saved failure row pass. Notes reviewed; `make verify` rerun with the same sole failure. Human explicitly authorised committing and pushing this unfinished slice.
- **Not done:** Runtime accounting correction, cost-report support for unknown counts, shared caller, adapter tests and full P0.3 proof. This handoff precedes the authorised commit/push; inspect git for its outcome.
- **Last error / blocker:** Known failing test. Approval to commit/push the test does not authorise the proposed public token-field change, which still awaits an explicit response under AGENTS.md §4.
- **Next step:** Confirm approval for nullable ledger token fields before teaching and implementing the next single unit. Preserve one-unit pacing; do not begin another ladder step.
- **Dirty files at checkpoint:** The six files listed under In scope.
- **HEAD at checkpoint:** `855505a` — `docs: P0.3 clarify schema notes and strengthen editorial rules`.

## [2026-09-01 00:15 IST] P0.3 — Provider abstraction — BLOCKED

- **Last tool:** Codex — stopping after one regression-test unit for the human's response under AGENTS.md §0; the proposed public record-field change also needs explicit approval under §4.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering **Gemini** (the whole main path) and **Groq** (the judge only) per ADR-007; retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && uv run pytest -o addopts= -q tests/test_ledger.py::test_failed_call_without_usage_is_unknown_not_free`; then `make checkpoint && make verify`. The new test is expected to fail until the accounting correction is taught and applied.
- **In scope:** `tests/test_ledger.py` and the attached learning, interview, failure, status and handoff notes. Proposed next changes to `sentinel/common/ledger.py` and its consumer `sentinel/common/cost_report.py` await approval; retain one-unit pacing.
- **Done so far:**
  - Added one local test that raises before `usage()`, checks propagation of the original error and exactly one saved failure row, and expects unknown token counts and cost. It fails on actual `(0, 0, 0.0)` versus expected `(None, None, None)`. No provider request was sent and no runtime code was changed. Updated existing cost interview guidance and recorded the diagnosis.
  - `make verify` stops at the new assertion. A separate full-suite run reports 54 passed, 1 failed; lint, format, agent-doc drift and progress checks pass. Reviewed the affected prose. Restored original line endings on unchanged lines and verified that prior handoff history is byte-for-byte unchanged.
- **Not done:**
  - Nullable token fields, conditional pricing, and cost-report support for absent counts/incomplete totals. Shared dispatch, parse/retry/ledger code, durable adapter tests and the live P0.3 proof remain unwritten. No commit or push is authorised for this unit.
- **Last error / blocker:** The reproduced unknown-usage bug intentionally leaves the test failing. Await the human's response and explicit approval before changing the public record fields from integer-only values to integers or `None` (JSON `null`).
- **Next step:** After approval, explain and implement one ledger unit toward representing missing usage explicitly; do not write the complete shared caller or change multiple functions at once. Recommended retry policy, explained but not implemented: provider errors propagate; returned text failing JSON parsing or local validation gets one correction attempt.
- **Dirty files at checkpoint:**
  - `M docs/STATUS.md`
  - `M docs/interview-prep.md`
  - `M docs/learning-log.md`
  - `M docs/what-didnt-work.md`
  - `M tests/test_ledger.py`
- **HEAD at checkpoint:** `855505a` docs: P0.3 clarify schema notes and strengthen editorial rules

## [2026-09-01 00:07 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — preparing the explicitly approved note correction, consolidation and instructions commit/push. Supersedes the 00:02 block's pending response/approval. No runtime implementation advanced.
- **Branch:** `master`, tracking `origin/master`
- **Goal of this step:** One structured call over Gemini and Groq with shared parsing, retry and cost accounting; this revision only addresses note clarity and the instructions governing it.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && uv run python scripts/sync_agent_docs.py && make checkpoint && make verify`; additionally reread the affected answers and check duplicate/contradictory explanations. Automated gates do not measure prose clarity.
- **In scope:** AGENTS.md's notes guidance and `docs/interview-prep.md`, `docs/learning-log.md`, `docs/STATUS.md`, `docs/what-didnt-work.md`, and this handoff. Regenerate the CLAUDE.md pointer through its script only if needed.
- **Done so far:** Applied the accepted Gemini sentence; merged overlapping schema/Pydantic explanations and removed conflicting claims. Strengthened the existing notes instructions to require searching before adding, concrete terms, small corrections and an editorial check. The human explicitly requested these instruction changes and authorised commit and push.
- **Not done:** Shared dispatch, parse/retry/ledger code, durable adapter tests and the live P0.3 proof. This handoff precedes the approved documentation commit; inspect git for its result and remote state.
- **Last error / blocker:** None. The earlier simplification omitted the actual rule types; the agent, not the human, owns checking that the revised notes are specific and coherent.
- **Next step:** When implementation resumes, explain the shared caller's treatment of provider generation errors and unknown usage; inspect `ledger.py` first and retain the one-unit teaching pace.
- **Dirty files at checkpoint:** The six authored files listed under In scope; no runtime changes.
- **HEAD at checkpoint:** `5ea7246` — `wip: P0.3 add Groq JSON-mode completion adapter`.

## [2026-09-01 00:02 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — simplified the schema-enforcement interview answer at the human's request. No implementation unit started; supersedes the earlier commit-preparation block.
- **Branch:** `master`, tracking `origin/master`
- **Goal of this step:** One structured call over Gemini and Groq with shared parsing, retry and cost accounting. This turn changes only the explanation and attached notes.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make checkpoint && make verify`; review the simplified answer for the distinction between provider enforcement and local validation.
- **In scope:** `docs/interview-prep.md`, `docs/learning-log.md`, `docs/STATUS.md`, and this handoff.
- **Done so far:** Defined schema in plain language, separated generation-time checks from return-time validation, retained the Groq/Gemini difference and a 400-character example, and removed API-field details from the interview answer. Checked the distinction against official provider documentation. The prior adapter unit was committed and pushed as `5ea7246`.
- **Not done:** Human response and commit approval for this documentation revision. Shared dispatch, parse/retry/ledger code, durable adapter tests and the live P0.3 proof remain unchanged.
- **Last error / blocker:** None. The earlier answer mixed implementation details into the core explanation and confused the reader; this revision addresses that presentation problem.
- **Next step:** Let the human respond to the simpler explanation; do not advance implementation as part of this documentation request.
- **Dirty files at checkpoint:** The four documentation files listed under In scope.
- **HEAD at checkpoint:** `5ea7246` — `wip: P0.3 add Groq JSON-mode completion adapter`.

## [2026-09-01 00:00 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — preparing the explicitly approved Groq adapter commit and push. Supersedes the 23:22 block's pending approval; no new implementation unit started.
- **Branch:** `master`, tracking `origin/master`
- **Goal of this step:** One structured call over Gemini and Groq with shared parsing, one retry for invalid output, and per-call cost records.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make checkpoint && make verify`; all 54 tests and other gates passed for the reviewed unit, and are rerun for this commit.
- **In scope:** The six reviewed files: `sentinel/common/llm.py`, `docs/STATUS.md`, `docs/agent-handoff.md`, `docs/interview-prep.md`, `docs/learning-log.md`, and `docs/what-didnt-work.md`.
- **Done so far:** `_groq_complete` sends the unchanged schema in the system prompt with JSON object mode, returns raw text and usage, and preserves provider errors. Local simulated-HTTP checks passed; the human said "commit and push". Use `wip: P0.3` so this partial unit does not mark the whole step complete.
- **Not done:** Shared dispatch, parse/retry/ledger code, durable adapter tests, and the live P0.3 proof. No live Groq request has been sent. This block precedes the approved commit; inspect git for its result and remote state.
- **Last error / blocker:** None for committing and pushing. Shared error accounting still needs a policy for generation failures without reported usage; keep this uncertainty distinct from zero cost.
- **Next step:** Explain the shared caller's treatment of provider generation errors and unknown usage before writing its first unit; inspect `ledger.py` first and retain the one-unit teaching pace.
- **Dirty files at checkpoint:** The six reviewed files listed under In scope, including this approval handoff and the STATUS update.
- **HEAD at checkpoint:** `190c380` — before the approved Groq completion adapter commit.

## [2026-08-31 23:22 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — stopping after the `_groq_complete` teaching unit for the human's response, per AGENTS.md §0. No commit or push authorised for this unit.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering **Gemini** (the whole main path) and **Groq** (the judge only) per ADR-007; retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make checkpoint && make verify`. Local simulated-HTTP checks and all 54 tests plus lint, format and drift gates passed. No live Groq proof yet.
- **In scope:** `_groq_complete` and its import in `sentinel/common/llm.py`; attached STATUS, learning-log, interview-prep, diagnosis and handoff notes. No schema, spec, model, auth-path or public API changes.
- **Done so far:**
  - Added one function using Groq JSON object mode and the unchanged Pydantic schema as system-message instructions, consistent with ADR-007's weaker Groq enforcement. Returns raw content and usage, fails on missing usage, preserves provider errors without misclassifying HTTP 400 as schema rejection.
  - Checked current official Groq model/output documentation and the installed SDK. Simulated HTTP checks exercised request contents, unchanged schema/user input, raw response, exact usage, empty content, missing usage, and 400/429 propagation with one request per invocation. These checks were run from stdin, not added as a second teaching unit.
- **Not done:**
  - Human review and commit approval for this unit; shared dispatch, parse/retry/ledger code; durable adapter tests and the full live P0.3 proof. No provider calls were sent in this turn.
- **Last error / blocker:** No active tooling blocker. Groq can fail generation with HTTP 400; shared error accounting must handle unknown usage without inventing zero counts. Explicit Git Bash resolved the shell-launch failure; selective line-ending restoration preserved all historical handoff blocks byte for byte.
- **Next step:** After the human responds, explain the shared caller's treatment of provider generation errors and unknown usage before writing its first unit; inspect `ledger.py` first and retain the one-unit teaching pace.
- **Dirty files at checkpoint:**
  - `M sentinel/common/llm.py`
  - `M docs/STATUS.md`
  - `M docs/learning-log.md`
  - `M docs/interview-prep.md`
  - `M docs/what-didnt-work.md`
  - `M docs/agent-handoff.md`
- **HEAD at checkpoint:** `190c380` docs: P0.3 clarify interview answers and notes guidance

## [2026-08-31 23:18 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — preparing the explicitly approved documentation commit and push; supersedes the 23:16 block's pending approval. No new implementation unit started.
- **Branch:** `master`, tracking `origin/master`
- **Goal of this step:** One structured call over Gemini and Groq with shared parsing, one retry for invalid output, and per-call cost records; this commit contains only interview notes and guidance.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make checkpoint && make verify`; all 54 tests and other gates passed after the documentation edits, and must pass again for this commit.
- **In scope:** The six reviewed documentation files listed below. No runtime or schema changes.
- **Done so far:** The human accepted the three rewritten interview answers and the notes instructions, and said "commit and push". Use a `docs: P0.3` subject; this does not complete the implementation step.
- **Not done:** `_groq_complete`, `structured_call`, and the live P0.3 proof. This block precedes the approved documentation commit; inspect git for the resulting commit and remote state.
- **Last error / blocker:** None. Commit and push are authorised for these documentation changes.
- **Next step:** Explain and write `_groq_complete(...) -> RawCompletion` only, checking Groq's schema-mode support and error shapes first; retain the one-function teaching pace.
- **Dirty files at checkpoint:** `AGENTS.md`, `docs/interview-prep.md`, `docs/STATUS.md`, `docs/learning-log.md`, `docs/what-didnt-work.md`, `docs/agent-handoff.md`.
- **HEAD at checkpoint:** `efe986c` — before the approved documentation commit.

## [2026-08-31 23:16 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — completed the human-requested revision of three interview answers and the notes instructions. This supersedes the 23:08 block; its approved client commit was pushed as `efe986c` before this separate documentation request.
- **Branch:** `master`, tracking `origin/master`
- **Goal of this step:** One structured call over Gemini and Groq with shared parsing, one retry for invalid output, and per-call cost records. The human explicitly scoped this turn to interview notes and their writing instructions; no implementation work advanced.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make checkpoint && make verify`; also run `uv run python scripts/sync_agent_docs.py --check`. Review the three revised answers for mechanisms, trade-offs, evidence, and absence of progress narration.
- **In scope:** `docs/interview-prep.md` (intro and the three pasted sections), AGENTS.md's notes guidance, and required learning/status/handoff notes. AGENTS.md was changed only because the human explicitly requested updating the notes instructions; teaching pace and commit permissions are unchanged.
- **Done so far:** Replaced the cost anecdote with calculation and verification limits, explained the difference between transport retries and correction of invalid output, and replaced the unsupported matching-503 claim with the reason model IDs matter to experiment comparisons. Notes now use completed-project framing without inventing results. Regenerated the instruction wrapper through its script; no wrapper change was needed.
- **Not done:** No commit or push authorised for this new documentation edit. `_groq_complete`, `structured_call`, and the live P0.3 proof still remain; code is unchanged from `efe986c`.
- **Last error / blocker:** None. Keep build progress in STATUS/handoff, not in interview answers. Do not generalise one response or an ambiguous error into a universal claim.
- **Next step:** Review the documentation diff with the human and commit only on explicit approval; the next implementation unit remains `_groq_complete` under the one-function teaching pace.
- **Dirty files at checkpoint:** `AGENTS.md`, `docs/interview-prep.md`, `docs/STATUS.md`, `docs/learning-log.md`, `docs/what-didnt-work.md`, `docs/agent-handoff.md`.
- **HEAD at checkpoint:** `efe986c` — `wip: P0.3 cache Groq client and disable SDK retries` (committed and pushed before these edits).

## [2026-08-31 23:08 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — preparing the approved client-unit commit and push. The human said "good to go, commit and push"; supersedes the 23:06 block's pending-response and pending-approval state. No new implementation unit started.
- **Branch:** `master`, tracking `origin/master`
- **Goal of this step:** One structured call over Gemini and Groq with shared parsing, retry-once-on-parse-failure, and every call ledgered with a real node.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make checkpoint && make verify`. The client unit passed local no-network checks and all 54 existing tests plus lint, format and drift gates before approval; rerun before committing and pushing.
- **In scope:** The reviewed six files: `sentinel/common/llm.py`, `docs/STATUS.md`, `docs/agent-handoff.md`, `docs/learning-log.md`, `docs/interview-prep.md`, and `docs/what-didnt-work.md`.
- **Done so far:** `_groq_client` creates and caches a client using existing settings, reports a missing key, and disables SDK retries; learning and diagnosis notes are recorded. The human accepted the unit and authorised commit and push. Use `wip: P0.3` so this partial implementation does not tick the full step.
- **Not done:** `_groq_complete`, shared `structured_call`, `tests/test_llm.py`, and the live P0.3 proof. This block is written before the commit; inspect git for the resulting commit and remote state.
- **Last error / blocker:** None active. Earlier shell and line-ending failures were resolved and recorded. No further approval is needed for this unit's commit and push.
- **Next step:** Explain and write `_groq_complete(...) -> RawCompletion` only, after checking Groq's schema-mode support and error shapes. Continue the one-function teaching pace; do not start it as part of the commit-and-push request.
- **Dirty files at checkpoint:** The six reviewed files named under In scope, to be included in this approved commit.
- **HEAD at checkpoint:** `0edac23` — before the approved client-unit commit; previous implementation evidence remains in the older blocks.

## [2026-08-31 23:06 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Codex — stopping after the `_groq_client` teaching unit for the human's response, per AGENTS.md §0. No commit authorised or made. Supersedes the 22:57 block below; its earlier implementation and model evidence remains historical context.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering **Gemini** (the whole main path) and **Groq** (the judge only) per ADR-007; retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make verify`. Local no-network checks passed for lazy construction, a missing-key error, reuse of the same client object, and `max_retries == 0`. These are not the live P0.3 proof.
- **In scope:** `sentinel/common/llm.py`, later `tests/test_llm.py`, and the required learning/status/handoff notes. Reuse schemas from `agent/schemas.py`; no schema, spec, model-ladder, auth-path or public API changes in this unit.
- **Done so far:**
  - Prior committed Gemini adapter and ADR-008 work remains unchanged.
  - Added the Groq import and `_groq_client()` only: cached at first use, credential from existing settings, explicit missing-key error, SDK automatic transport retries disabled. No network request sent.
  - Explained decisions before and after writing; recorded the retry distinction in learning-log and interview-prep. Corrected STATUS's stale instruction to write the already implemented Gemini adapter.
- **Not done:**
  - `_groq_complete`, `structured_call` (dispatch/parse/retry/ledger), and `tests/test_llm.py` remain unwritten. No live Groq round-trip or full P0.3 proof. Client unit remains uncommitted.
- **Last error / blocker:** No active technical blocker. A shell override tried WSL and failed before execution; explicit Git Bash from PowerShell resolved it, recorded in what-didnt-work. Human response is required before the next function, and explicit approval before any commit.
- **Next step:** After the human responds to the client unit, explain and write `_groq_complete(...) -> RawCompletion` only. Verify Groq's current schema-mode support and error shapes before choosing request fields; do not assume the Gemini schema contract or all Groq 400 responses behave identically.
- **Dirty files at checkpoint:**
  - `M docs/STATUS.md`
  - `M docs/interview-prep.md`
  - `M docs/learning-log.md`
  - `M sentinel/common/llm.py`
  - `M docs/agent-handoff.md` (this new block)
  - `M docs/what-didnt-work.md`
- **HEAD at checkpoint:** `0edac23` wip: P0.3 ADR-008 -- pin the Gemini model ladder, the 2.5 family having been retired

## [2026-08-31 22:57 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Claude Code — stopped at a unit boundary, awaiting a commit go-ahead. **Supersedes the 00:52 block below**, whose "Next step" (write the Gemini adapter) is now done and whose model assumptions are superseded by ADR-008.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering **Gemini** (the whole main path) and **Groq** (the judge only) per ADR-007; retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && make verify` (green as of this block: 54 tests, lint, format, drift). `tests/test_llm.py` does not exist yet — creating it is part of what remains.
- **In scope:** `sentinel/common/llm.py` and `tests/test_llm.py`. Import the schemas from `agent/schemas.py` — do **not** redefine them; P0.3 is the transport, not the contract. Every call goes through `sentinel/common/ledger.py` with a real `node` (no default, on purpose). **Widened once, with explicit human authorisation** ("select whatever works and change specifications/docs accordingly") to settle the model ladder in ADR-008 and sweep it through `SPEC.md`, `prices.py`, ADR-007 and `tests/test_ledger.py`. That widening is closed — do not treat it as standing permission.
- **Done so far:**
  - **`_gemini_complete` written and verified against a live endpoint.** `Evidence` round-trips on
    `response_json_schema` — confirming from a real response, not from docs, that `prefixItems`
    (the `timestamp_window` 2-tuple), `$ref`/`$defs` and `additionalProperties: false` are all
    accepted. **No P0.2 schema needs changing for Gemini.**
  - **Error classification is 400-only and deliberately coarse.** Every non-400 `ClientError`
    re-raises untouched; any 400 becomes `SchemaRejectedError` carrying Google's message verbatim.
    Proven in practice on the first call: a 404 for an unavailable model propagated as itself
    rather than being mislabelled a schema rejection. Rejected the alternative — string-matching
    Google's error prose — as more precise but silently wrong the day Google rewords a message.
  - **Token accounting sums `candidates_token_count` + `thoughts_token_count`.** Measured: a
    triage-sized Flash call returned **151 candidate + 1398 thinking** tokens. Reading only the
    obvious field under-reports **10.3x**, and Flash-Lite reports zero thoughts — so cheap-path
    testing would have agreed with the wrong implementation indefinitely.
  - `_gemini_client()` is `lru_cache`d for connection reuse; documented trade-off is that the key
    is read once per process.
  - **ADR-008 written and swept** — model ladder pinned to `gemini-3.5-flash-lite` →
    `gemini-3.6-flash` → `gemini-3.1-pro-preview`, verified by calling. Every id the repo
    previously held (`gemini-2.5-*`) returns 404. Touched `SPEC.md` §10 + toolchain box,
    `prices.py`, ADR-007's header (amended, reasoning unedited), `tests/test_ledger.py`,
    `STATUS.md`. Notes written to `learning-log.md`, `what-didnt-work.md`, `interview-prep.md`.
- **Not done:**
  - **`_groq_complete`.** Nothing about Groq has been written or tested yet.
  - **`structured_call` itself** — dispatch on a `"provider:model"` id, parse, **retry exactly
    once** feeding the error back, then ledger. The retry count must stay separable from the first
    attempt or P0.4 cannot report retry-to-success. The loop must catch the two retryable failures
    **by name** so `SchemaRejectedError` propagates structurally rather than via an `if`.
  - `tests/test_llm.py`. **Decided: live calls against the free tier, skipped when a credential is
    absent** — a mocked round-trip proves only that our parser works, and the proof line says
    "round-trip through both providers". Note the Pro rung cannot be part of that test (429).
  - **Nothing is committed.** All of the above is in the working tree only.
- **Last error / blocker:** none. Two non-blocking facts: `gemini-3.7-flash` (current latest) returns **503** on every probe so far and is deliberately unused; the **Pro rung has no free-tier quota** (429), so it cannot be exercised until billing is enabled.
- **Next step:** write `_groq_complete(...) -> RawCompletion` in `llm.py`, mirroring `_gemini_complete` — `groq` SDK (already installed), schema passed via `response_format={"type": "json_schema", ...}`, token counts off `usage`, and a `SchemaRejectedError` raised from **Groq's own 400 shape**, which differs from Google's. Read `_gemini_complete`'s error-classification comment first: the 400-only rule and the deliberate choice not to string-match vendor prose should carry over, but the exception class Groq raises does not.
- **Dirty files at checkpoint:**
  - `M PROGRESS.md`
  - `M docs/SPEC.md`
  - `M docs/STATUS.md`
  - `M docs/decisions/ADR-007-one-api-per-role.md`
  - `M docs/interview-prep.md`
  - `M docs/learning-log.md`
  - `M docs/what-didnt-work.md`
  - `M sentinel/common/llm.py`
  - `M sentinel/common/prices.py`
  - `M tests/test_ledger.py`
  - `?? docs/decisions/ADR-008-pinned-gemini-model-ladder.md`
- **HEAD at checkpoint:** `5ce20a8` docs: add visual companion with flowcharts

## [2026-08-26 00:52 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Claude Code — stopped at a unit boundary. **Supersedes the 23:20 block below, whose "Next step" names the wrong Gemini SDK field.** Read this one.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering **Gemini** (the whole main path) and **Groq** (the judge only) per ADR-007; retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && uv run pytest tests/test_llm.py` (file does not exist yet — create it). `make check-keys` exits 0; do not re-block on credentials.
- **In scope:** `sentinel/common/llm.py` and `tests/test_llm.py`. `google-genai` is now in `pyproject.toml`'s `agent` group; nothing else in that file is in scope. Import the schemas from `agent/schemas.py` — do **not** redefine them; P0.3 is the transport, not the contract. Every call goes through `sentinel/common/ledger.py` with a real `node` (no default, on purpose).
- **Done so far:**
  - **`google-genai 2.19.0` installed** (`agent` group). Note the `>=1.0` floor resolves to a 2.x major.
  - **Gemini's schema field settled: `response_json_schema`, not `response_schema`.** The two are mutually exclusive and take different dialects — `response_schema` is a restricted OpenAPI 3.0 subset, `response_json_schema` takes JSON Schema, which is what `model_json_schema()` emits. `prefixItems`, `$ref`, `$defs` and `additionalProperties` are supported by name on the latter. **Consequence: no P0.2 schema needs changing for Gemini**, and the three keywords the 23:20 block flagged as rejection suspects are not suspects. Both fields still require `response_mime_type="application/json"` alongside; omitting it is a silent no-op.
  - **`maxLength` is unsupported on either field.** The 400-char observation cap is Pydantic-side only, so an over-long observation is **failure mode 3** and costs a retry. P0.4 must attribute part of its retry rate to that field rather than to model quality.
  - **`SchemaRejectedError`** written — failure mode 1 as a type, not a flag. Derives from `Exception`, not `ValueError` (Pydantic's `ValidationError` is a `ValueError`; a broad `except ValueError` upstream would otherwise swallow it). Carries `provider`, `model`, `schema_name`, `detail`.
  - **The seam contract amended and swept.** An adapter returns raw text plus token counts **and** classifies a schema rejection — the one irreducibly vendor-specific question, since a 400 from Google and one from Groq differ in shape. Rule: *the adapter owns every question whose answer is vendor-specific, and nothing whose answer is not.* Updated in `llm.py`, `structured-outputs.md`, `GRANDPLAN.md` P0.3, and `interview-prep.md`.
  - `make verify` green: 54 tests, lint, format, drift checks.
- **Not done:**
  - **Both adapters.** Gemini first — it carries the main path.
  - `structured_call` itself: dispatch on a `"provider:model"` id, parse, **retry exactly once** feeding the error back, then ledger. The retry count must stay separable from the first attempt or P0.4 cannot report retry-to-success. The loop must catch the two retryable failures **by name** so `SchemaRejectedError` propagates structurally rather than via an `if`.
  - `tests/test_llm.py`. **Decided: live calls against the free tier, skipped when a credential is absent** — a mocked round-trip proves only that our parser works, and the proof line says "round-trip through both providers".
- **Last error / blocker:** none.
- **Next step:** write `_gemini_complete(...) -> RawCompletion` in `llm.py` — build `types.GenerateContentConfig` with `response_json_schema=Model.model_json_schema()`, `response_mime_type="application/json"` and `system_instruction`; call `client.models.generate_content`; read token counts off `usage_metadata`; catch the SDK's `ClientError` and raise `SchemaRejectedError` on a schema refusal, re-raising anything else.
- **Dirty files at checkpoint:**
  - `M docs/GRANDPLAN.md`
  - `M docs/interview-prep.md`
  - `M docs/learning-log.md`
  - `M docs/structured-outputs.md`
  - `M pyproject.toml`
  - `M sentinel/common/llm.py`
  - `M uv.lock`
- **HEAD at checkpoint:** `2e0a37c` docs: structured outputs -- how a model is actually forced to emit a shape

## [2026-08-25 23:20 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Claude Code — stopped at a clean boundary after a repo-wide sweep. **This block supersedes the 22:53 one directly below it, which describes a four-provider design that no longer exists.** Read this one; the older one is history.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering **Gemini** (the whole main path) and **Groq** (the judge only) per ADR-007; retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** all four schemas round-trip through both providers in one test run.
- **Verify command:** `source scripts/env.sh && uv run pytest tests/test_llm.py` (file does not exist yet — create it). `make check-keys` exits 0; do not re-block on credentials.
- **In scope:** `sentinel/common/llm.py` and `tests/test_llm.py`. Adding `google-genai` to the `agent` dependency group in `pyproject.toml` is in scope; nothing else in that file is. Import the schemas from `agent/schemas.py` — do **not** redefine them; P0.3 is the transport, not the contract. **One exception:** if the Gemini API rejects a schema *keyword*, changing `agent/schemas.py` to drop it is explicitly the right fix (ADR-007) — a per-provider translation layer is explicitly the wrong one. Every call goes through `sentinel/common/ledger.py` with a real `node` (no default, on purpose).
- **Done so far:**
  - **ADR-007 written and swept through the entire repo.** Two providers, not four; Gemini for the main path, Groq for the judge only because SPEC §8.4 forbids the judge sharing the ranker's family. ADR-006 marked superseded with its reasoning left unedited. Touched: `SPEC.md` (§0.4, §2.2, §2.4, §10 — the spec is now a **living document**, edited in place, see AGENTS.md), `GRANDPLAN.md` (P0.3–P0.8 rewritten, §2.4 deleted), `AGENTS.md`, `config.py`, `check_keys.py`, `prices.py`, `ledger.py`, `.env.example`, `Makefile`, both test files, both note files, `what-didnt-work.md`, `environment.md`.
  - **The seam** — `RawCompletion` (what an adapter returns: text + the provider's own token counts) and `StructuredResult[T]` (what the caller gets: parsed value + `attempts` + tokens + raw). Both frozen, slotted dataclasses. `parsed_first_try` is a property off `attempts == 1`.
  - `uv sync --group agent` run — `openai 3.3.1`, `anthropic 1.0.0`, `groq 1.6.0`, `httpx 0.28.1`, `tenacity 9.1.4`. Note `openai`/`anthropic` are installed but ADR-007 means nothing imports them.
  - **[`docs/structured-outputs.md`](structured-outputs.md) written — read it before writing either adapter.** It is the mechanism reference: the three jobs people conflate (Pydantic defines and validates; *something* must set the vendor flag; the *provider* constrains at sampling time), the weak→strong enforcement spectrum, and the caveat that "physically cannot emit junk" covers shape but not every keyword — `maxLength` is advisory at every provider and only real because Pydantic checks it on return. Crucially it also records that **Pydantic cannot switch enforcement on by itself** — it has no network layer, so the vendor's flag must be set by the SDK, a wrapper, or our own request code. Sentinel takes the SDK route behind thin adapters because a wrapper's automatic retry would put the §2.4 gate's number inside a dependency, and its transparent retries would emit calls the ledger never sees.
  - `make verify` green: 54 tests, lint, format, drift checks.
- **Not done:**
  - **Both adapters.** Start with **Gemini** — it carries the whole main path, and its `responseSchema` is a restricted OpenAPI dialect, so it is the one likely to reject a keyword we send.
  - `structured_call` itself: dispatch on a `"provider:model"` id, parse, **retry exactly once** feeding the error back, then ledger. The retry count must stay separable from the first attempt or P0.4 cannot report retry-to-success.
  - **The three failure modes must not be collapsed** (documented in `llm.py`'s docstring): the API rejected the *schema* → fail fast, no retry, since an identical resend fails identically; unparseable text → retry; valid JSON that failed Pydantic → retry. An exception type for the first is the next design decision.
  - `google-genai` is **not** in `pyproject.toml` and not installed. Gemini's adapter needs it. Groq's needs nothing new.
  - `tests/test_llm.py`.
- **Last error / blocker:** none. The Ollama blocker from the previous block **no longer exists** — ADR-007 removed Ollama from the design entirely.
- **Watch for:** `Evidence.timestamp_window` is a `tuple[str, str]`, which Pydantic emits as **`prefixItems`** — JSON Schema 2020-12, and the least portable keyword we send. `Hypothesis` is the only schema emitting `$ref`/`$defs` (from `RootCauseClass`). All four emit `additionalProperties: false`. If Gemini rejects a schema outright rather than failing a completion, those three are the suspects, in that order.
- **Next step:** Add `google-genai` to `pyproject.toml`'s `agent` group, `uv sync --group agent`, then write the Gemini adapter — one function returning `RawCompletion`, passing `Model.model_json_schema()` as `responseSchema` with `responseMimeType="application/json"`.
- **Dirty files at checkpoint:**
  - `M .env.example`
  - `M AGENTS.md`
  - `M Makefile`
  - `M docs/GRANDPLAN.md`
  - `M docs/SPEC.md`
  - `M docs/STATUS.md`
  - `M docs/decisions/ADR-006-two-tier-provider-strategy.md`
  - `M docs/environment.md`
  - `M docs/interview-prep.md`
  - `M docs/learning-log.md`
  - `M docs/what-didnt-work.md`
  - `M sentinel/common/check_keys.py`
  - `M sentinel/common/config.py`
  - `M sentinel/common/ledger.py`
  - `M sentinel/common/llm.py`
  - `M sentinel/common/prices.py`
  - `M tests/test_config.py`
  - `M tests/test_ledger.py`
  - `?? docs/decisions/ADR-007-one-api-per-role.md`
- **HEAD at checkpoint:** `c334eb8` wip: P0.3 provider seam, and the dev-tier provider list it is built for

## [2026-08-25 22:53 IST] P0.3 — Provider abstraction — OPEN

- **Last tool:** Claude Code — stopped deliberately at a unit boundary so the human can clear context. The step is genuinely mid-flight, not abandoned.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering Groq, Gemini, Cerebras, Ollama (**revised — see §2.4**); retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** the same schema round-trips through all four providers in one test run.
- **Verify command:** `source scripts/env.sh && uv run pytest tests/test_llm.py` (file does not exist yet — create it). `make check-keys` already exits 0; do not re-block on it.
- **In scope:** `sentinel/common/llm.py` and `tests/test_llm.py`. Import the schemas from `agent/schemas.py` (P0.2, committed) — do **not** redefine or modify them; P0.3 is the transport, not the contract. Every call goes through `sentinel/common/ledger.py` with a real `node` (no default, on purpose). Adding `google-genai` to the `agent` dependency group in `pyproject.toml` is in scope; nothing else in that file is. Building the conformance harness itself is P0.4, a separate step and commit.
- **Done so far:**
  - **Provider list settled and recorded.** Groq, Gemini, Cerebras, Ollama — free and local per ADR-006, replacing the paid list SPEC §2.4 and the old P0.3 ladder line both named. Written up as a deviation in `GRANDPLAN.md` §2.4, which also carries the forward obligation it creates.
  - **The seam** — `RawCompletion` (what an adapter returns: text + the provider's own token counts) and `StructuredResult[T]` (what the caller gets: parsed value + `attempts` + tokens + raw). Both frozen, slotted dataclasses. `parsed_first_try` is a property off `attempts == 1`. Lint clean; behaviour smoke-checked by hand (generic carries through, `FrozenInstanceError` on assignment).
  - `uv sync --group agent` run — `openai 3.3.1`, `anthropic 1.0.0`, `groq 1.6.0`, `httpx 0.28.1`, `tenacity 9.1.4` installed.
  - Notes written: `learning-log.md` and `interview-prep.md` both have P0.3 entries covering the Pydantic-vs-dataclass split, why the record is frozen, and where the retry counter lives instead.
- **Not done:**
  - **All four adapters.** Start with **Groq** — its JSON mode is the weakest enforcement of the four and it is the provider §2.4's decision gate is actually about, so a failure there should surface in the first ten minutes, not the last.
  - `structured_call` itself: dispatch on a `"provider:model"` id, parse, **retry exactly once** feeding the validation error back, then ledger. The retry count must stay separable from the first attempt or P0.4 cannot report retry-to-success — this is the §2.4 gate's wording ("below ~95% **after one retry**"), not an implementation detail.
  - `google-genai` is **not** in `pyproject.toml`'s `agent` group and is not installed. Gemini's adapter needs it. Cerebras needs no new dependency — its endpoint is OpenAI-compatible, so the installed `openai` client with a `base_url` override is the intended route. Ollama needs no SDK either: a plain `httpx` POST to `http://localhost:11434/api/chat` with `format` set to the JSON Schema.
  - `tests/test_llm.py` round-tripping one schema through all four providers.
- **Last error / blocker:** **Ollama is not installed** — no binary in `Program Files` or `LocalAppData`, nothing answering on `localhost:11434`. This blocks the *proof line* only, not the code: the other three providers are reachable now, and the Ollama adapter can be written against its documented API. A human needs to run `winget install Ollama.Ollama` and `ollama pull llama3.2:3b`. Until then, the four-provider test should **skip** Ollama with a loud reason and the step must **not** be called done. API keys are no longer a blocker — all seven are set.
- **Next step:** Write the Groq adapter — one function returning `RawCompletion`, using the installed `groq` SDK, passing the emitted JSON Schema via `response_format`. Read `agent/schemas.py`'s module docstring first: it explains why `Hypothesis` is the only one of the four that emits a `$ref`/`$defs`, and why `additionalProperties: false` is present on all four. Those two facts are the likeliest causes of a provider rejecting the *schema* rather than failing the *completion*, and knowing them saves an hour of blaming the model.
- **Working-pace note for whoever picks this up:** per `AGENTS.md` §0 this is being built **one unit at a time, explanation before code**, with the human responding between units. Unit 1 (the seam) is done and was explained before it was written. Do not batch the remaining four adapters into one delivery.
- **Dirty files at checkpoint:**
  - `M docs/GRANDPLAN.md`
  - `M docs/STATUS.md`
  - `M docs/interview-prep.md`
  - `M docs/learning-log.md`
  - `?? sentinel/common/llm.py`
- **HEAD at checkpoint:** `082fca5` meta: add AGENTS.md Â§0 (working pace) and enrich P0.2's notes

## [2026-08-25 21:14 IST] P0.3 — Provider abstraction — BLOCKED

- **Last tool:** Claude Code — stopped at a clean boundary after committing P0.2. P0.3 is **not started** and cannot start: it is the first step in the project that makes a real LLM call.
- **Branch:** `master`
- **Goal of this step:** `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering OpenAI, Anthropic, Groq, Ollama; retry-once-on-parse-failure; every call ledgered.
- **Proof line (how this step closes):** the same schema round-trips through all four providers in one test run.
- **Verify command:** `source scripts/env.sh && make check-keys` **first** — it must exit 0 before P0.3 is workable. Then `uv run pytest tests/test_llm.py` (file does not exist yet — create it).
- **In scope:** `sentinel/common/llm.py` and `tests/test_llm.py`. Import the schemas from `agent/schemas.py` (P0.2, committed) — do **not** redefine or modify them; P0.3 is the transport, not the contract. Every call must go through `sentinel/common/ledger.py` with a real `node` value (there is no default, on purpose) and the `SENTINEL_RUN_TIER` stamp from ADR-006. Building the conformance harness itself is P0.4, a separate step and commit.
- **Done so far:**
  - Nothing. Step not started — blocked before the first line.
- **Not done:**
  - `structured_call(model_id, schema, system, user)` over OpenAI, Anthropic, Groq, Ollama
  - The retry-once-on-parse-failure path. Note this is the same retry the §2.4 decision gate measures ("below ~95% **after one retry**"), so its semantics are not an implementation detail — one retry, and the retry must be counted separately from the first attempt or P0.4 cannot report retry-to-success
  - Ledger integration on every call
  - `tests/test_llm.py` round-tripping one schema through all four providers
- **Blocker:** `GROQ_API_KEY` and `GOOGLE_API_KEY` are unset. Both are free, no-card signups (console.groq.com, aistudio.google.com). **A human must do this** — see STATUS.md's Blockers section. The paid pair (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) is *not* required here per ADR-006; `make check-keys` does not fail on it.
- **Next step:** Run `make check-keys`. If it exits non-zero, **stop and tell the human** — do not scaffold P0.3 against mock providers to look productive, because the entire point of Phase 0 is measuring real provider behaviour and a mocked round-trip proves nothing the §2.4 gate needs.
  If it exits 0: read SPEC §2.4 and GRANDPLAN P0.3, then write `structured_call` starting with Groq, since Groq is the provider the gate is actually about.
- **Useful context from P0.2 (read before writing the provider adapters):** the three providers implement structured output by *different mechanisms* — OpenAI strict `json_schema`, Anthropic forced tool-use, Groq JSON mode — and they do not accept the same schema features. Specifically: `Hypothesis` is the only one of the four schemas whose emitted JSON Schema contains a `$ref`/`$defs` (from the `RootCauseClass` enum); the other three inline their enums because they use `Literal`. `$ref` resolution is the thinner path across providers. If one schema fails on one provider, check that before blaming the model. All four schemas emit `additionalProperties: false`, which OpenAI strict mode requires and some providers reject — if a provider errors on the schema itself rather than the completion, that key is the first suspect.
- **Dirty files at checkpoint:**
  - (clean — work is committed)
- **HEAD at checkpoint:** `40735ff` P0.2: the four schemas, with constraints proven to reach the emitted JSON Schema

## [2026-08-25 04:10 IST] P0.2 — The four schemas — OPEN

- **Last tool:** Claude Code — stopped at a clean boundary after committing P0.1. P0.2 is **not started**.
- **Branch:** `master`
- **Goal of this step:** `TriageResult`, `Evidence`, `Hypothesis`, `Remediation` per SPEC §6.4, with constraints (400-char observation cap on `Evidence.observation`, confidence 0-1 on `Hypothesis.confidence`, ≥1 `supporting_evidence` on `Hypothesis`). `Hypothesis.root_cause_class` uses the `RootCauseClass` enum from `agent/models.py` (P0.1, committed at `0647945`).
- **Proof line (how this step closes):** `model_json_schema()` prints for each; a deliberately invalid instance raises `ValidationError`.
- **Verify command:** `source scripts/env.sh && uv run pytest tests/test_schemas.py` (file does not exist yet — create it)
- **In scope:** a new module for the four schemas (SPEC §6.4 defines them alongside `InvestigationState`, but that TypedDict and `RecalledIncident`/`GroundingReport`/`ModelCall` are later steps — build only `TriageResult`, `Evidence`, `Hypothesis`, `Remediation` now), plus `tests/test_schemas.py`. Do not touch `agent/models.py` except to import `RootCauseClass` from it.
- **Done so far:**
  - Nothing. Step not started.
- **Not done:**
  - `Evidence`, `Hypothesis`, `Remediation` per SPEC §6.4 lines 741-776 (read that block directly — the field lists and constraints are there verbatim)
  - `TriageResult` — SPEC §6.4 shows it referenced (`triage: TriageResult` in `InvestigationState`) but does not print its field list in the excerpt read so far; search SPEC.md for its definition before assuming a shape
  - The `model_json_schema()` smoke test and the invalid-instance `ValidationError` test
- **Last error / blocker:** none. P0.2 makes no LLM call — no keys needed.
- **Next step:** Grep SPEC.md for `class TriageResult` to find its field definition (not yet located in this session), then write the four schemas per §6.4's constraints.
- **Dirty files at checkpoint:**
  - (clean — work is committed)
- **HEAD at checkpoint:** `0647945` P0.1: closed RootCauseClass taxonomy and mechanism registry

## [2026-08-25 01:02 IST] P0.1 — The closed taxonomy — OPEN

- **Last tool:** Claude Code — stopped at a clean boundary. P0.1 is **not started**; this block exists so the next session (either harness) can begin without re-deriving context.
- **Branch:** `master`
- **Goal of this step:** `agent/models.py` with `RootCauseClass` (pool_exhaustion, memory_pressure, cpu_saturation, cpu_throttling, kafka_lag, partition_skew, config_error, deploy_regression, dependency_latency, data_correctness, network_failure, resource_misconfiguration, no_fault_detected) and a MechanismClass registry keyed by family.
- **Proof line (how this step closes):** a test asserts every planned catalog fault's class exists in the enum.
- **Verify command:** `source scripts/env.sh && uv run pytest tests/test_models.py`
- **In scope:** `agent/models.py`, `tests/test_models.py`. Nothing else — P0.2's four schemas are a *separate* step and a separate commit.
- **Done so far:**
  - Nothing. Step not started.
- **Not done:**
  - The `RootCauseClass` enum
  - The `MechanismClass` registry keyed by family (`pool_exhaustion`, `memory_pressure`, `cpu_saturation`, `kafka_lag` — SPEC §5.3)
  - The test asserting every planned catalog fault's class exists in the enum (catalog is SPEC §5.3)
- **Last error / blocker:** none. **P0.1 makes no LLM call**, so it needs no API keys. The free-tier keys (Groq + Gemini) are first needed at P0.3.
- **Next step:** Write `agent/models.py` with the `RootCauseClass` enum (13 members, listed in the Goal line above). Read GRANDPLAN P0.1 and SPEC §6.4/§6.6 first — the enum is closed on purpose, so an invented class becomes a parse error rather than a silent wrong answer.
- **Dirty files at checkpoint:**
  - `M .gitignore`
  - `M .pre-commit-config.yaml`
  - `M AGENTS.md`
  - `D GEMINI.md`
  - `M PROGRESS.md`
  - `M docs/agent-handoff.md`
  - `M docs/environment.md`
  - `M scripts/checkpoint.py`
  - `M scripts/progress.py`
  - `M scripts/sync_agent_docs.py`
- **HEAD at checkpoint:** `90057ff` docs: trim the generated wrapper -- imports do not reduce context

## [2026-08-25 00:40 IST] P0.1 — The closed taxonomy — DONE (superseded, kept for history)

- **Last tool:** Claude Code — stopped at a natural boundary, not cut off. P0.1 is scaffolded here but **not started**; this block exists so the next session can begin without re-deriving context.
- **Branch:** `master`
- **Goal of this step:** `agent/models.py` with `RootCauseClass` (pool_exhaustion, memory_pressure, cpu_saturation, cpu_throttling, kafka_lag, partition_skew, config_error, deploy_regression, dependency_latency, data_correctness, network_failure, resource_misconfiguration, no_fault_detected) and a MechanismClass registry keyed by family.
- **Proof line (how this step closes):** a test asserts every planned catalog fault's class exists in the enum.
- **Verify command:** `source scripts/env.sh && uv run pytest tests/test_models.py`
- **In scope:** `agent/models.py`, `tests/test_models.py`. Nothing else — P0.2's four schemas are a *separate* step and go in a separate commit.
- **Done so far:**
  - Nothing. Step not started.
- **Not done:**
  - `RootCauseClass` enum, all 13 members (list is in the Goal line above, and in SPEC §6.4 / GRANDPLAN P0.1)
  - `MechanismClass` registry keyed by family — families are `pool_exhaustion`, `memory_pressure`, `cpu_saturation`, `kafka_lag` (SPEC §5.3)
  - The test asserting every planned catalog fault's class exists in the enum. Catalog is SPEC §5.3: F01–F14, F01b/F01c/F04b/F05b/F06b, RT01, H01–H03
- **Last error / blocker:** none. **P0.1 needs no API keys** — it makes no LLM call. The free-tier keys (Groq + Gemini) are only needed from P0.3.
- **Next step:** Write `agent/models.py` with the `RootCauseClass` enum. Read GRANDPLAN P0.1 and SPEC §6.4 first — the enum is closed on purpose, because an invented class must become a parse error rather than a silent wrong answer (SPEC §6.6, mechanism 1).
- **Dirty files at checkpoint:**
  - `?? scripts/checkpoint.py`
- **HEAD at checkpoint:** `f43321b` meta: derive progress from git so it cannot fall behind the code
