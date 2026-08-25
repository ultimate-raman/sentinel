# PROGRESS

> **Generated — do not hand-edit.** Regenerate with `make progress`.
>
> Steps are ticked from **git history**, not by hand: a step counts as done when a
> commit subject is prefixed with its ID, which `scripts/check_commit_msg.py`
> enforces. That is why this file does not drift from the code the way a
> hand-ticked list does.
>
> It is *derived*, not infallible. Uncommitted work is invisible, `--no-verify`
> bypasses the commit-msg hook, and rewritten history changes what is derivable.
> `make status` warns on a dirty tree for exactly this reason.
>
> A tick means the step was committed — and the project defines a step as done only
> when its Proof line has passed. It records what was claimed, with a SHA to check.


## Phase F — Foundations

- [ ] **F0** — Close the environment gaps
- [x] **F1** — Repository skeleton  `bea773d`
- [x] **F2** — Python project  `81af3bf`
- [x] **F3** — The Makefile as an interface contract  `dad6933`
- [x] **F4** — Secrets and config  `17e4787`
- [x] **F5** — Cost and call ledger — before the first LLM call  `5c857b5`
- [x] **F6** — ADR discipline  `a1bb6c0`
- [x] **F7** — Tracking documents  `b54079f`
- [x] **F8** — Guardrails on the repo itself  `20e6b63`

## Phase 0 — Provider schema spike

- [x] **P0.1** — The closed taxonomy  `0647945`
- [x] **P0.2** — The four schemas  `40735ff`
- [ ] **P0.3** — Provider abstraction
- [ ] **P0.4** — The conformance harness
- [ ] **P0.5** — Run and record
- [ ] **P0.6** — ADR-001 model routing
- [ ] **P0.7** — ADR-004 judge separation
- [ ] **P0.8** — Learning checkpoint

## Phase 1 — The platform under test

- [ ] **P1.1** — kind cluster
- [ ] **P1.2** — Namespace and chart scaffolding
- [ ] **P1.3** — order-service skeleton
- [ ] **P1.4** — Postgres and schema
- [ ] **P1.5** — order-service to Postgres
- [ ] **P1.6** — Metrics instrumentation
- [ ] **P1.7** — Prometheus
- [ ] **P1.8** — Structured logging
- [ ] **P1.9** — Loki
- [ ] **P1.10** — Grafana golden signals
- [ ] **P1.11** — Load generator
- [ ] **P1.12** — CHECKPOINT: one service end to end
- [ ] **P1.13** — pricing-service
- [ ] **P1.14** — inventory-service and Redpanda
- [ ] **P1.15** — gateway
- [ ] **P1.16** — The values tree, designed for injection
- [ ] **P1.17** — Deploy ledger
- [ ] **P1.18** — Alert definitions
- [ ] **P1.19** — `make up` under 10 minutes
- [ ] **P1.20** — Versioned baseline recorder
- [ ] **P1.21** — lite profile and Phase 1 DoD

## Phase 2 — Fault injection and the catalog

- [ ] **P2.1** — Manifest schema
- [ ] **P2.2** — Loader and catalog plumbing
- [ ] **P2.3** — Active readiness engine
- [ ] **P2.4** — Assertive teardown engine
- [ ] **P2.5** — The injector
- [ ] **P2.6** — Secondary injection mechanisms
- [ ] **P2.7** — Leak filter and chaos registry
- [ ] **P2.8** — Leakage audit
- [ ] **P2.9** — The planted-leak test
- [ ] **P2.10** — F01 authored end to end
- [ ] **P2.11** — Signal-separation tooling
- [ ] **P2.20** — Manual leakage review of the whole catalog
- [ ] **P2.21** — Timing and suite-cost model
- [ ] **P2.22** — Phase 2 close

## Phase 2.5 — The thin eval harness

- [ ] **P2.5.1** — Scenario runner skeleton
- [ ] **P2.5.2** — The null agent
- [ ] **P2.5.3** — Root-cause scorer
- [ ] **P2.5.4** — Results writer
- [ ] **P2.5.5** — Wire the audit and smoke target

## Phase 3 — MCP server layer

- [ ] **P3.1** — FastMCP hello world
- [ ] **P3.2** — k8s-mcp core tools
- [ ] **P3.3** — k8s-mcp leak filtering
- [ ] **P3.4** — metrics-mcp query layer
- [ ] **P3.5** — metrics-mcp analysis layer
- [ ] **P3.6** — logs-mcp query layer
- [ ] **P3.7** — Drain3 template mining
- [ ] **P3.8** — logs-mcp diagnostic tools
- [ ] **P3.9** — code-mcp
- [ ] **P3.10** — code-mcp gated write
- [ ] **P3.11** — knowledge-mcp skeleton
- [ ] **P3.12** — web-mcp
- [ ] **P3.13** — Per-tool cost accounting
- [ ] **P3.14** — Tool grouping and phase close

## Phase 4 — The agent graph

- [ ] **P4.1** — LangGraph fundamentals
- [ ] **P4.2** — State and Alert models
- [ ] **P4.3** — Containment and guardrails
- [ ] **P4.4** — Guardrail and triage nodes
- [ ] **P4.5** — Metrics investigator
- [ ] **P4.6** — Logs investigator
- [ ] **P4.7** — Deploy and config investigators
- [ ] **P4.8** — Parallel fan-out
- [ ] **P4.9** — Aggregator
- [ ] **P4.10** — Grounding validator
- [ ] **P4.11** — Hypothesis ranker
- [ ] **P4.12** — Bounded re-investigation loop
- [ ] **P4.13** — Remediation planner and HITL gate
- [ ] **P4.14** — Routing wired in
- [ ] **P4.15** — Replay
- [ ] **P4.16** — The before-column

## Phase 5 — RAG and the full evaluation harness

- [ ] **P5.1** — Corpus generation
- [ ] **P5.2** — Corpus leakage audit
- [ ] **P5.3** — Golden document sets
- [ ] **P5.4** — Naive RAG V1
- [ ] **P5.5** — Retrieval evaluation
- [ ] **P5.12** — Wire retrieval into the graph
- [ ] **P5.13** — The full harness
- [ ] **P5.14** — The scorer suite
- [ ] **P5.15** — Ablation runner
- [ ] **P5.16** — The full run and the report

## Phase 5.5a — Baselines

- [ ] **P5.5.1** — Feature extraction
- [ ] **P5.5.2** — Dataset assembly
- [ ] **P5.5.3** — XGBoost training
- [ ] **P5.5.4** — Three-way evaluation
- [ ] **P5.5.5** — The window-asymmetry fix
- [ ] **P5.5.6** — McNemar and the honest concession
- [ ] **P5.5.7** — Human baseline

## Phase 5.5b — Long-term memory

- [ ] **P5.5.8** — Memory schema and store
- [ ] **P5.5.9** — Gated writer
- [ ] **P5.5.10** — Recall wired into triage
- [ ] **P5.5.11** — Controlled seeding
- [ ] **P5.5.12** — The differentiation step
- [ ] **P5.5.13** — Three-condition evaluation
- [ ] **P5.5.14** — Embedding visualization

## Phase 6 — F14, polish, extensions

- [ ] **P6.1** — Freeze the agent
- [ ] **P6.2** — Author F14
- [ ] **P6.3** — Run F14 once
- [ ] **P6.4** — The README
- [ ] **P6.5** — asciinema recording
- [ ] **P6.6** — Interview defense, finalized

---

10 of 117 steps have a commit.
