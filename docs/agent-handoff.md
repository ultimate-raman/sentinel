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

## [2026-08-25 00:40 IST] P0.1 — The closed taxonomy — OPEN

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
