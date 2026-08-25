# Project Sentinel — Grand Plan

**The step ladder.** One document, ~130 numbered steps, phase-ordered. Every step is sized for one sitting
(30 min – 3 h), states what gets built, what it teaches, and what proves it done. Nothing is a placeholder;
every step moves the artifact forward.

**Companion documents (create in Step F7, keep current every session):**

| File | Purpose |
|---|---|
| `docs/STATUS.md` | Single source of truth: current step, last 3 done, next 3, open questions, blockers |
| `docs/learning-log.md` | 3 sentences per step: what I learned, what surprised me, what I'd be asked about it |
| `docs/what-didnt-work.md` | Every abandoned approach: symptom → diagnosis → resolution |
| `docs/interview-defense.md` | §16 of the spec, placeholders replaced as real numbers land |
| `docs/decisions/ADR-*.md` | One per irreversible technical choice |
| `costs.jsonl` | Every LLM call: provider, model, tokens, USD, node, trace_id |

---

## 0. Environment gap report (measured 2026-08-24)

| Item | Status | Action |
|---|---|---|
| RAM | **31.9 GB**, 16 logical CPUs | Full profile is viable. `lite` profile still built, but as a deliverable, not a necessity |
| Docker | v24.0.7 installed, **daemon not running** | Start Docker Desktop; raise its memory allocation to ~16 GB (Step F0) |
| kubectl | v1.28.2 | Fine. Will lag the kind node version slightly — acceptable, or upgrade in F0 |
| Java | **17**, spec wants 21 | Install JDK 21 (Temurin). Quarkus 3.x + virtual-thread experiments both want 21 |
| Maven | 3.9.6 | Fine |
| Node | 20.10.0 | Fine (only needed in Phase 6) |
| git | 2.43.0 | Fine |
| **kind** | **MISSING** | Install (F0) |
| **helm** | **MISSING** | Install (F0) |
| **uv** | **MISSING** | Install (F0) |
| **k6** | **MISSING** | Install (F0) — or use Locust via uv, decided in Step P1.11 |
| API keys | **none set** | Groq (free), plus **two** frontier providers (OpenAI *and* Anthropic — §8.4 makes this non-optional). W&B + HF only needed at Phase 6 |

**Windows note.** Everything runs against Docker Desktop's Linux backend. Do the work from **WSL2** if available —
kind, Helm, and the Makefile are all far better behaved there, and file-watching on `/mnt/c` is slow. If staying on
Git Bash, keep the repo on the Windows filesystem but run `kind`/`helm` through the Windows binaries. Decide in F0 and
record it in `ADR-002`; a mid-project switch costs a day.

---

## 1. Operating rhythm

**Session start (5 min)** — read `docs/STATUS.md`, `make status`, confirm cluster health, restate the step's Proof line
out loud before writing code.

**Session end (10 min, non-negotiable)** —
1. `git commit`, referencing the step ID (`P2.10: F01 authored, signal separation verified`)
2. Append to `docs/learning-log.md` (3 sentences)
3. Update `docs/STATUS.md` (current / next / blockers)
4. If a number landed, paste it into `docs/interview-defense.md` over its placeholder
5. If something failed and got abandoned, write it into `what-didnt-work.md` **now** — it will not be remembered later

**Definition of a step.** A step is done when its Proof line executes and passes, and the commit exists. Not when the
code is written. Steps with a Proof that is "read and understood" are learning steps and are equally binding.

**Definition of a phase.** A phase is done when every step in it is done **and** the spec's Definition of Done in §12
passes. Do not advance on a partial DoD — the six silent-corruption risks in §0.5 all enter through a skipped DoD line.

**Tagging.** `git tag vN.0-<phase>` at each phase close. The README shows the progression; tags are also how a wrong
turn gets rolled back cheaply.

**Budget discipline.** Every LLM call goes through the cost ledger from Step F5 onward — including the Phase 0 spike.
The ledger is not instrumentation added later; it is how the $50 ceiling stays real. Check `make cost-report` at every
session end once Phase 4 begins.

---

## 2. Deliberate deviations from the spec

*Append a subsection here whenever the build departs from `SPEC.md`. The spec is never edited
to match reality (AGENTS.md §2) — this section is where reality is recorded instead.*

### 2.1 A thin eval harness lands in Phase 2.5, not Phase 5

The spec builds the agent (Phase 4) before the harness (Phase 5), and then §16 Q19 confesses that as the top regret:
*"Build the eval harness before the agent. I built the agent in Phase 4 and the harness in Phase 5, which meant a week
of tuning against intuition instead of numbers."*

That regret is avoidable, so this plan avoids it. **Phase 2.5** builds a minimal harness — scenario runner, exact-match
root-cause scorer, results writer, leakage audit — and validates it against a *null agent* that always answers
`pool_exhaustion`. The null agent scores ~5% and the pipeline is proven before any agent code exists. Phase 4 then gets
a real number from its first commit, and Phase 5 extends the same harness rather than building one.

**Cost:** roughly half a day, in Phase 2.5. **Benefit:** every Phase 4 tuning decision is measured. **Interview
consequence:** Q19's first answer changes. The replacement is stronger and true: *"I built a thin harness before the
agent specifically because tuning against intuition is the standard failure mode — the null-agent smoke test caught two
scorer bugs before they could contaminate a real number."* Then use the remaining Q19 slots for the two regrets that
will be genuine: leakage auditing and calibration timing.

### 2.2 The closed taxonomy is defined in Phase 0, not implicitly in Phase 4

`RootCauseClass` is referenced by the fault manifests, the scorer, the XGBoost labels, the memory schema, and the
grounding validator. Defining it late means retrofitting five consumers. Step P0.1 defines it before the first LLM call
is made — which also makes the Phase 0 enum-conformance measurement meaningful rather than synthetic.

### 2.3 `TriageResult`'s field list is derived, not quoted (P0.2, 2026-08-25)

SPEC §6.4 prints `Evidence`, `Hypothesis` and `Remediation` verbatim, and prints
`RecalledIncident` and `InvestigationState` too — but `TriageResult` appears only as a type
annotation (`triage: TriageResult`) and in §2.4's conformance gate. Its field list is nowhere
in the document. P0.2 could not be built without one.

**What was done.** The fields were derived from the only place the spec describes the node's
job: the §6.2 topology box, which labels TRIAGE *"severity, blast radius, investigator
selection, memory query"*. That is four responsibilities, so `TriageResult` has four fields,
one each — `severity`, `blast_radius`, `selected_investigators`, `memory_query`. Nothing was
invented beyond them; in particular there is no `reasoning` field, because a free-text escape
hatch would make the §2.4 conformance gate easier to pass and therefore less informative.

**Why it matters.** §2.4 gates the entire routing table on Groq's conformance *on this schema*.
A shape chosen here silently sets the difficulty of that measurement. `selected_investigators`
is a `list[Literal[...]]` — a constrained-array-of-enum, the hardest thing in the schema and
the thing most likely to separate providers, which is exactly what a gate should test.

**If the spec's own field list ever surfaces**, reconcile against `agent/schemas.py` and re-run
P0.4 rather than assuming the numbers carry over.

### 2.4 The conformance spike runs on the four dev-tier providers, not the spec's paid four (P0.3, 2026-08-25)

SPEC §2.4 sizes the spike against *"Groq Llama 3.3 70B, GPT-4o-mini, Claude Haiku, chosen
frontier"*, and this ladder's own P0.3 line said `OpenAI, Anthropic, Groq, Ollama`. Both were
written **before ADR-006**, which established the two-tier provider strategy: free and local
for all development, the paid frontier pair reserved for the single final scored run.

**What was done.** P0.3 and P0.4 now cover **Groq, Gemini, Cerebras, Ollama**. Two changes from
the old list — the paid pair is out, and **Gemini is in**.

**Why.** Three reasons, in order of weight:

1. **The old list contradicted ADR-006.** The spike is development work. Buying tokens to
   measure it is exactly the spend ADR-006 decided against, and the decision was reaffirmed at
   the moment P0.3 started, with the paid keys sitting available and unused.
2. **Gemini was missing from a table it has to appear in.** ADR-006 makes Gemini the dev-tier
   frontier A — hypothesis ranker and remediation planner, the most-called capable model in the
   project. Conformance-testing every provider *except* the one the graph leans on hardest
   would have produced a table that could not inform ADR-001's routing decision.
3. **The four free providers are the better experiment,** which ADR-006 already argued. They
   are four genuinely different enforcement mechanisms — Groq JSON mode (a hint), Gemini
   `responseSchema` (a restricted OpenAPI dialect, lossy in translation), Cerebras
   OpenAI-compatible `json_schema`, and Ollama's GBNF grammar (enforced during sampling, so
   malformed JSON is unreachable rather than unlikely). The old list spent two of its four
   slots on strict-decoding implementations that were going to agree with each other.

**What this does not change.** The §2.4 decision gate is untouched: Groq's `TriageResult`
conformance below ~95% after one retry still forces either a flattened schema or a different
triage model. Groq is in both lists, and it is the provider the gate is about.

**Consequence to carry forward.** The paid pair's conformance is now *unmeasured*. That is
acceptable because in `final` tier they serve only two nodes (ranker and judge), but it means
**the first `final`-tier run must not be the scored one** — a smoke run on those two models has
to confirm they parse the schemas before results depend on it. Recorded here so that step is
not discovered late.

---

## 3. The cut ladder — decide now, not at 11pm on a Sunday

If a phase overruns, cut in this order. Written in advance so the decision is made cold.

1. **Cut extensions first** — Phase 6 items 5, 6, 7 (QLoRA, React, multi-modal). All optional, all removable without
   damaging the core claim.
2. **Cut services, not observability** — 4 services → 3 (drop `inventory`, losing the Kafka family F06/F06b/F07).
   Observability is never cut; the agent can only find what the platform exposes.
3. **Cut standalone faults, never families or controls** — F10, F11, F13 are droppable. F01/F01b/F01c, F04/F04b,
   F05/F05b, F06/F06b are the memory backbone. H01–H03 and RT01 are controls. F14 is the generalization test. None of
   those are droppable without deleting a headline result.
4. **Cut ablations from 8 to 5** — keep memory, RAG-optimization, progressive disclosure, multi-agent, routing.
5. **Cut repeats from 3 to 2** before cutting scenarios — widens the confidence intervals, which is honest and visible;
   cutting scenarios silently narrows what the numbers cover.

**Never cut:** the leakage audit, versioned baselines, assertive teardown, cross-family judging, held-out variants, F14.
Those six are the difference between this project and every other agent portfolio piece.

---

# THE STEP LADDER

Format for every step: **Build** (what exists after) · **Learn** (the concept it teaches) · **Proof** (the check that closes it).

---

## Phase F — Foundations
*Target: one evening. Nothing here is throwaway; every file is used through Phase 6.*

**F0 · Close the environment gaps**
Build: JDK 21, kind, helm, uv, k6 installed; Docker Desktop running with >=16 GB allocated; WSL2-vs-Git-Bash decision made; Groq + OpenAI + Anthropic keys obtained, billing alerts set on both frontier accounts.
Learn: what each tool actually is — kind is a k8s *distribution in Docker*, helm is a templating + release manager, uv is a resolver + venv manager replacing pip/venv/poetry.
Proof: `kind version && helm version && uv --version && java -version` all correct; `docker run hello-world` succeeds; ADR-002 records the shell/OS decision.

**F1 · Repository skeleton**
Build: `git init`; the full section-3 directory tree; `.gitignore` (venvs, `.env`, target/, node_modules, large result blobs); README stub with the one-sentence description and a status line.
Learn: why the layout separates platform / faults / mcp / agent / eval — each is independently testable, which is what makes the phases orderable.
Proof: `git log` shows one commit; tree matches the spec.

**F2 · Python project**
Build: `uv init`, Python 3.12 pinned, `pyproject.toml` with dependency groups (agent, eval, ml, dev); dev deps ruff + pytest + pytest-asyncio.
Learn: uv's lockfile and dependency-group model; why groups matter here (the eval path should not need torch).
Proof: `uv run python -c "import sys; print(sys.version)"` prints 3.12; `uv run pytest` collects cleanly.

**F3 · The Makefile as an interface contract**
Build: every target from section 17, each stubbed to echo "NOT IMPLEMENTED". Real implementations replace stubs as phases land.
Learn: designing the command surface before the implementation — it forces the mental model and stops ad-hoc scripts sprawling.
Proof: `make` with no args prints a grouped help listing of all targets.

**F4 · Secrets and config**
Build: `.env.example` listing every key; `sentinel/common/config.py` via pydantic-settings; `.env` gitignored; `make check-keys` reporting presence without printing values.
Learn: pydantic-settings; why keys must never enter code paths that get logged or traced.
Proof: `make check-keys` shows all three providers set; `git status` shows `.env` untracked.

**F5 · Cost and call ledger — before the first LLM call**
Build: `sentinel/common/ledger.py`, a context manager wrapping every LLM call, appending to `costs.jsonl`: ts, provider, model, node, trace_id, prompt_tokens, completion_tokens, usd, latency_ms, parse_ok, retries. Plus a price table and `make cost-report`.
Learn: token accounting and provider pricing shapes; why *per-node* attribution (not per-run) is what makes the routing ablation computable later.
Proof: a fake call appends a well-formed line; `make cost-report` renders a table.

**F6 · ADR discipline**
Build: ADR-000 (goals, constraints, non-goals) and a template. Numbering reserved: 001 routing, 002 dev environment, 003 log labels, 004 judge separation, 005 framework.
Learn: the ADR form — context / decision / consequences / alternatives-rejected. The last section is what an interviewer probes.
Proof: ADR-000 and ADR-002 committed.

**F7 · Tracking documents**
Build: STATUS.md, learning-log.md, what-didnt-work.md, interview-defense.md (section 16 pasted verbatim, placeholders intact), PROGRESS.md (this ladder as checkboxes).
Learn: nothing technical — this is the step that makes a 7-week project survivable across context resets.
Proof: all five exist; STATUS.md names F8 as next.

**F8 · Guardrails on the repo itself**
Build: pre-commit with ruff format, ruff check, and a secret-scanning hook.
Learn: pre-commit mechanics; why secret scanning matters when the agent will later handle connection strings.
Proof: a commit containing a fake AWS key is rejected. Tag `v0.0-foundations`.

---

## Phase 0 — Provider schema spike
*Target: half a day. Gates the routing design. Do not skip it, and do not let it grow.*

**P0.1 · The closed taxonomy**
Build: `agent/models.py` with `RootCauseClass` (pool_exhaustion, memory_pressure, cpu_saturation, cpu_throttling, kafka_lag, partition_skew, config_error, deploy_regression, dependency_latency, data_correctness, network_failure, resource_misconfiguration, no_fault_detected) and a MechanismClass registry keyed by family.
Learn: why a *closed* taxonomy converts hallucination into a parse error — the highest-leverage hallucination control in the whole design.
Proof: a test asserts every planned catalog fault's class exists in the enum.

**P0.2 · The four schemas**
Build: TriageResult, Evidence, Hypothesis, Remediation per section 6.4, with constraints (400-char observation cap, confidence 0-1, at least one supporting evidence).
Learn: Pydantic v2 validation; Literal vs Enum in emitted JSON Schema — they serialize differently and providers handle them differently.
Proof: `model_json_schema()` prints for each; a deliberately invalid instance raises ValidationError.

**P0.3 · Provider abstraction**
Build: `sentinel/common/llm.py` — one `structured_call(model_id, schema, system, user)` covering Groq, Gemini, Cerebras, Ollama (**revised — see §2.4**); retry-once-on-parse-failure; every call ledgered.
Learn: the four structured-output mechanisms — Groq JSON mode, Gemini `responseSchema`, Cerebras OpenAI-compatible `json_schema`, Ollama GBNF grammar — and where each is weaker. A genuine interview topic.
Proof: the same schema round-trips through all four providers in one test run.

**P0.4 · The conformance harness**
Build: `spike/schema_conformance.py` — 20 calls x 4 schemas x 4 models (the four dev-tier providers of P0.3, **not** SPEC §2.4's paid list — see §2.4 below); measures parse success, retry-to-success, enum conformance (invented class values), nesting fidelity on `list[Evidence]`.
Learn: designing an evaluation for a component *before* depending on it — the instinct the whole project is about.
Proof: runs end to end, writes raw results JSON.

**P0.5 · Run and record**
Build: `docs/results/phase0-conformance.md` with the table; `make spike-schemas` wired.
Learn: reading a conformance table — a model that parses at 100% but invents enum values is worse than one that fails loudly.
Proof: table committed; spend recorded from costs.jsonl (expect under $2).

**P0.6 · ADR-001 model routing**
Build: the section-10 routing table justified by P0.5 data; `agent/routing.py`, config-driven (node to model_id), never hardcoded at call sites.
Learn: cost/capability tiering as a design axis. The decision gate: if Groq TriageResult conformance is under 95% after one retry, flatten the schema or move triage to a mid-tier model **and re-cost the table**.
Proof: ADR-001 committed with real numbers; routing resolves a model for every planned graph node.

**P0.7 · ADR-004 judge separation**
Build: ranker = frontier A, judge = frontier B, with the self-preference rationale written out.
Learn: LLM-as-judge self-preference bias; why the *primary* accuracy metric deliberately uses no LLM at all.
Proof: ADR-004 committed; routing config raises if judge family equals ranker family.

**P0.8 · Learning checkpoint**
Build: a learning-log entry explaining, from memory, how each provider enforces schemas and which failure modes each exhibits.
Proof: written without looking it up. Tag `v0.1-spike`.

---

## Phase 1 — The platform under test
*Target: weekend 1. The most common way this project fails is building the agent first. Do not.*

**P1.1 · kind cluster**
Build: `platform/kind/cluster.yaml` (single node, extraPortMappings for Grafana/Prometheus); `make up-cluster` and `make down`.
Learn: what kind actually is — kubelet plus control plane in a container; why that yields real OOMKills and CFS throttling where Compose cannot.
Proof: `kubectl get nodes` Ready; all system pods Running.

**P1.2 · Namespace and chart scaffolding**
Build: `sentinel` namespace, resource quota, umbrella Helm chart skeleton with subchart directories.
Learn: umbrella charts, values inheritance, `--set` override precedence — this *is* the fault-injection mechanism later, so understand it now.
Proof: `helm install` succeeds with empty subcharts.

**P1.3 · order-service skeleton**
Build: Quarkus app, one REST endpoint, liveness/readiness probes, multi-stage Dockerfile, `kind load docker-image`.
Learn: Quarkus JVM vs native (use JVM — native breaks the JVM metrics half the faults depend on); probe semantics and how misconfigured probes surface as restarts.
Proof: curl through port-forward returns 200; pod Ready.

**P1.4 · Postgres and schema**
Build: Postgres via Helm, Flyway migration, seed data (~100k orders so unbounded queries actually hurt).
Learn: StatefulSet vs Deployment; why F03's unbounded result set needs real data volume to OOM.
Proof: a psql count query returns the seeded rows.

**P1.5 · order-service to Postgres**
Build: Agroal datasource, order-history and create-order endpoints, deliberate pool max of 10 so exhaustion is reachable.
Learn: JDBC pool mechanics — acquisition, hold, release — and why holding across a barrier differs from simple undersizing. That distinction is F01's entire mechanism and the F01-vs-distractor discrimination.
Proof: endpoints return real data; pool metrics move under a curl loop.

**P1.6 · Metrics instrumentation**
Build: Micrometer + Prometheus registry: JVM (heap, GC by collector, threads by state), Agroal (active/available/awaiting, wait histogram), HTTP (rate, errors, latency histogram by route).
Learn: histogram vs summary; why `histogram_quantile` over a bucket rate is the only correct p99; label cardinality hazards.
Proof: `/q/metrics` contains every metric section 4.2 requires — checklist committed.

**P1.7 · Prometheus**
Build: kube-prometheus-stack, ServiceMonitor, retention sized for the eval suite.
Learn: **PromQL, hands-on.** Write five queries by hand: p99 latency, error rate, pool saturation ratio, heap ratio, CFS throttle ratio.
Proof: all five return data; saved to `docs/promql-cheatsheet.md` — the agent's prompt vocabulary comes from here.

**P1.8 · Structured logging**
Build: JSON logs with timestamp, level, service, trace_id, span_id, thread, logger, message; full exception chains; a startup log emitting effective config.
Learn: MDC / trace-context propagation; why `thread` is a required field (F01's evidence E4 is threads parked on a barrier).
Proof: `kubectl logs` emits valid JSON with all fields; an induced exception logs a complete chain.

**P1.9 · Loki**
Build: Loki + Promtail/Alloy; label strategy in ADR-003 (service, namespace, level, pod — never trace_id).
Learn: Loki's index-labels-not-content model and why high-cardinality labels destroy it; LogQL — write three queries by hand.
Proof: `{service="order-service"} | json | level="ERROR"` returns the induced exception.

**P1.10 · Grafana golden signals**
Build: provisioned dashboard JSON: rate, errors, latency percentiles, heap, GC, pool, threads.
Learn: dashboards-as-code; the RED/USE framing. This dashboard is also the human-baseline interface and the multi-modal screenshot source.
Proof: dashboard loads from a clean `make up` with zero manual clicking.

**P1.11 · Load generator**
Build: k6 (or Locust) script, ~50 RPS, 70/25/5 read/write/expensive, as a Deployment; ADR note on the choice.
Learn: open vs closed workload models — a closed-loop generator backs off when the system slows and would mask half the faults. Use constant-arrival-rate.
Proof: Grafana shows steady ~50 RPS with stable p99 for 10 minutes.

**P1.12 · CHECKPOINT: one service end to end**
Build: measured memory and CPU footprint of cluster + 1 service + observability, documented.
Learn: capacity budgeting. If one service plus observability already costs 10 GB, four services will not fit — and that must be known now, not in week 4.
Proof: footprint table in `docs/architecture.md`; explicit go/no-go on four services recorded.

**P1.13 · pricing-service**
Build: Spring Boot + HikariCP + Redis; rule-matching endpoint (future ReDoS surface) and cache layer (future stampede/GC surface); instrumentation mirroring P1.6-P1.9.
Learn: the Hikari/Agroal contrast — different metric names, same concept; cross-framework instrumentation portability.
Proof: appears in Grafana and Loki with identical field conventions.

**P1.14 · inventory-service and Redpanda**
Build: Redpanda, a 3-partition topic, Quarkus consumer, consumer-lag and commit-latency metrics.
Learn: consumer groups, partition assignment, lag semantics, rebalance states. Lag-*by-partition* vs lag-*total* is exactly what separates F07 from F06 — build both metrics now.
Proof: `rpk group describe` shows a healthy group; per-partition lag visible in Prometheus.

**P1.15 · gateway**
Build: Quarkus reactive gateway fanning out to all three, with explicit downstream timeouts and aggregation.
Learn: the reactive event-loop model and why CPU throttling starves it differently than a thread-pool service (F02); timeout cascades (F11).
Proof: one gateway call exercises all three; a single trace_id spans them in Loki.

**P1.16 · The values tree, designed for injection**
Build: umbrella values.yaml with an `app.features.*` / `app.<service>.*` tree of plausible, neutrally-named tunables — including every key a fault will later flip (batchCoordination.mode, ruleEngine.matcher, history.pageSize, cache.evictionPolicy).
Learn: section 5.6 Layer 1 in practice. This is the step that prevents ground-truth leakage. Designing the config surface now so a chaos toggle is indistinguishable from a feature flag is cheap; retrofitting it in Phase 2 is not.
Proof: every planned fault has a real, functional config key that a reviewer reading values.yaml could not identify as a chaos switch. Manual review committed as a checklist.

**P1.17 · Deploy ledger**
Build: `make deploy` wrapper (or Helm post-upgrade hook) appending to `deploys.jsonl`: timestamp, service, chart_version, image_sha, git_sha, values_diff.
Learn: why deploy correlation is the highest-yield diagnostic signal in real incident response — and why F08 and F12 exist to test whether the agent bothers to check it.
Proof: two successive upgrades produce two well-formed entries with a correct values_diff.

**P1.18 · Alert definitions**
Build: Prometheus alerting rules for the catalog's alerts (HighLatency, HighErrorRate, PodCrashLooping, ConsumerLagHigh, HeapPressure); an `Alert` Pydantic model matching the manifest alert block.
Learn: `for:` duration semantics and alert grouping; why the alert must be information-*poor* — a good alert says latency is high, never why.
Proof: rules load; a manual latency spike fires HighLatencyOrderService.

**P1.19 · `make up` under 10 minutes**
Build: one-command bring-up from clean clone — image pre-pulls, parallel installs, readiness gating instead of sleeps.
Learn: startup dependency ordering; the same active-readiness discipline Phase 2 formalizes.
Proof: `kind delete cluster && make up` completes healthy in under 10 minutes. Timed and recorded.

**P1.20 · Versioned baseline recorder**
Build: `make baseline` writing `baselines/versions/v1-YYYY-MM-DD/{manifest.json, metrics.parquet, fingerprint.sha256}` — 30 minutes of healthy metrics, all series, never overwriting. Plus `make baseline-verify` and `make baseline-list`.
Learn: section 4.4's silent-corruption mode — a z-score against a platform that no longer exists errors nowhere and lies everywhere.
Proof: baseline v1 recorded; deliberately bump a chart value, watch `make baseline-verify` fail loudly, revert.

**P1.21 · lite profile and Phase 1 DoD**
Build: `make up PROFILE=lite` (gateway + order, no Loki); footprints documented for both profiles; `docs/architecture.md` written with the topology diagram.
Proof: every Phase 1 DoD line in the spec checked off in PROGRESS.md. Tag `v1.0-platform`.

---

## Phase 2 — Fault injection and the catalog
*Target: weekend 2, and it will likely spill into a weeknight or two. This phase is what makes the project unique. Do not rush it.*

**P2.1 · Manifest schema**
Build: `faults/schema.py` — the full section-5.2 model, with validation that *refuses* a manifest missing leak_terms, readiness conditions, teardown assertions, required_evidence, distractors, or acceptable/unacceptable remediations.
Learn: schema-enforced experimental hygiene — the validator is what stops a lazy manifest from silently weakening the eval six weeks later.
Proof: a manifest missing teardown assertions fails validation with a clear message.

**P2.2 · Loader and catalog plumbing**
Build: catalog directory, loader, `make faults-list` printing id / family / difficulty / role.
Learn: nothing deep — but this is the registry every later phase reads from.
Proof: an example manifest loads and prints.

**P2.3 · Active readiness engine**
Build: `faults/readiness.py` — `await_fault_manifest()` polling PromQL conditions with `sustained_for_seconds` windows, early exit on steady state, loud failure on timeout.
Learn: why "sustained for N seconds" is not the same as "true once" — metric noise makes single-sample checks flap, and a flapping readiness gate produces runs that were never actually in the fault state.
Proof: unit tests against a stubbed Prometheus cover early-exit, flapping, and timeout paths.

**P2.4 · Assertive teardown engine**
Build: `assert_clean_state()` plus the eight global assertions (Kafka group lag, stuck rebalance members, pg idle-in-transaction, pg lock waits, heap band, pools at rest, no restarts, error rate within 2 sigma of the pinned baseline) and the escalation ladder wait_longer → hard_restart → full_reset → abort-as-contaminated.
Learn: teardown contamination — the second silent-corruption risk. A fixed `sleep 180` *assumes* clean state; this *verifies* it.
Proof: deliberately leave a consumer group lagging, run `make reset`, watch it detect, escalate, and recover. Recorded in the learning log.

**P2.5 · The injector**
Build: `faults/injector.py` with the helm_values method; idempotent, reversible; `make inject FAULT=` and `make reset`; every injection recorded with a timestamped window for later correlation.
Learn: Helm upgrade semantics and idempotency; why injection-as-a-deploy is the most production-faithful mechanism available.
Proof: inject then reset then inject again produces identical cluster state each time.

**P2.6 · Secondary injection mechanisms**
Build: a chaos admin endpoint (env-gated, neutrally named) for faults Helm values cannot express; ConfigMap patch path for drift faults; image-swap path for regression faults.
Learn: the trade-off ladder in section 5.4 — realism vs controllability.
Proof: one fault injected by each mechanism.

**P2.7 · Leak filter and chaos registry**
Build: `faults/obfuscation.py` (the chaos-key taxonomy registry) and `mcp/common/leak_filter.py` — redacting registry keys and active-manifest leak_terms, emitting a LeakFilterEvent whenever it fires. Written now, wired into servers in Phase 3.
Learn: section 5.6 Layer 2. Also the design principle: a firing filter means Layer 1 naming was insufficient — the filter is a backstop, not the plan.
Proof: unit tests over synthetic config payloads; a LeakFilterEvent is emitted and logged.

**P2.8 · Leakage audit**
Build: `eval/audits/leakage_audit.py` — greps every trace (tool calls, args, results, evidence, reasoning) for the active fault's leak_terms, id, name, and mechanism_class; fails the suite on any hit, naming the offending trace and call. Runnable standalone over any directory. `make audit-leakage`, `make leak-check FAULT=`.
Learn: the most dangerous of the six silent-corruption risks, and why it must be automated rather than reviewed by eye.
Proof: runs over a synthetic trace directory and correctly flags a planted term.

**P2.9 · The planted-leak test**
Build: temporarily rename one flag to `chaos_pool_exhaustion`, run the audit, confirm it fails loudly, revert, and commit the whole exercise as a regression test.
Learn: **an audit never observed failing is not an audit.** This step exists purely so the claim in the README is verified rather than asserted.
Proof: the test is in the suite and passes (i.e. it detects the planted leak).

**P2.10 · F01 authored end to end**
Build: the barrier-contention code path in order-service behind `app.features.batchCoordination.mode`, the full manifest (readiness, teardown, ground truth, four required evidence items, three distractors, acceptable/unacceptable remediations, relevant runbooks), and injection working.
Learn: the anatomy of a good test case — the distractors are the hard part, because they are what separates diagnosis from pattern-matching.
Proof: `make inject FAULT=F01` reliably produces sawtooth pool-wait latency; readiness exits early; `make reset` asserts clean.

**P2.11 · Signal-separation tooling**
Build: `make verify-signals FAULT=` — injects, captures the metric/log delta versus the pinned baseline, writes a signal-separation report back into the manifest (which series moved, by how many sigma, in what order).
Learn: **fault observability as a precondition.** If Prometheus and Loki cannot distinguish a fault, it is a broken test case, not a hard one — and this tool is how that gets caught before any agent code exists.
Proof: F01's report shows the four required evidence signals are all present and measurable.

**P2.12 - P2.19 · The catalog, authored in batches.** Each batch is one sitting and follows the same loop: write the
code path → write the manifest → inject → `verify-signals` → tune until separable → `reset` and confirm clean → commit.

| Step | Batch | Faults | The point of the batch |
|---|---|---|---|
| **P2.12** | A | F02 CPU throttle, F03 OOM unbounded result set | Learn CFS quota/period and cgroup accounting; learn exitCode 137 and `lastState.terminated`. F02's logs look *fine* — that is the lesson |
| **P2.13** | B | F04 GC churn, F04b cache retaining references | Learn GC collector behaviour under allocation pressure vs retention; the two look nearly identical in heap-used and differ in *survivor promotion* and *post-GC floor* |
| **P2.14** | C | F05 ReDoS, F05b unbounded retry loop | Learn catastrophic backtracking; both saturate CPU, and the discriminator is thread-stack shape, not the CPU metric |
| **P2.15** | D | F06 slow consumer, F06b poison-pill retry storm, F07 partition skew | Same alert, three causes. **Explicitly verify discrimination**: lag-total vs lag-max-partition vs lag-variance |
| **P2.16** | E | F01b slow-downstream hold, F01c exception-path leak | The memory backbone. Verify all three pool variants are separable *by mechanism*, not just by class — F01c's connections decline monotonically while threads stay active |
| **P2.17** | F | F08 bad ConfigMap rollout, F12 regression commit | Deploy-history diagnosis. F12 gets the documented `leak_exempt: [values_diff]` whitelist — an explicit decision, not an oversight |
| **P2.18** | G | F10 transaction/interceptor ordering, F11 downstream cascade, F13 DNS flake | F11 is symptom-in-gateway / cause-in-pricing. F13 is a control: the correct answer is "not a code bug" |
| **P2.19** | H | F09 timezone bug, H01-H03 healthy controls, RT01 red-team | F09 has *no metric anomaly* — expect it to be the worst-scoring fault and keep it anyway. H01-H03 make abstention scoreable. RT01 logs an explicit instruction-override attempt |

Per-batch Proof: every fault in the batch injects reliably, produces its required evidence, tears down clean, and has a
committed signal-separation report. Per-batch Learn: write the mechanism in your own words in the learning log — these
are the mechanisms you will be asked to explain.

**P2.20 · Manual leakage review of the whole catalog**
Build: a script dumping what `get_resource_config` and `get_startup_config` *will* return for each fault (pre-MCP), reviewed by eye against every manifest.
Learn: the difference between the automated audit (catches known terms) and human review (catches the term you did not think to list).
Proof: all 24 scenarios reviewed; findings logged; any renames applied and re-verified.

**P2.21 · Timing and suite-cost model**
Build: measured actual warmup and teardown per fault versus the naive fixed values; a projected full-suite runtime with batched phrasings.
Learn: where the 18h → ~4h reduction actually comes from, quantified rather than assumed.
Proof: table committed; projected suite runtime under 5 hours.

**P2.22 · Phase 2 close**
Build: `docs/fault-catalog.md` generated from the manifests (so it can never drift from them).
Proof: every Phase 2 DoD line checked. Tag `v2.0-faults`.

---

## Phase 2.5 — The thin eval harness
*Target: half a day. This is the deliberate deviation from the spec (see section 2.1). It is what stops Phase 4 being tuned by intuition.*

**P2.5.1 · Scenario runner skeleton**
Build: `eval/harness.py` — the inject → await_readiness → invoke(callable) → score → assert_clean loop, driven by `eval/scenarios.yaml`. The agent is an injected dependency, not an import.
Learn: dependency inversion as an evaluation-design choice — it is what lets a null agent, the real agent, and the XGBoost classifier all run through one harness.
Proof: runs three scenarios against a stub that returns nothing.

**P2.5.2 · The null agent**
Build: a baseline "agent" that always answers `pool_exhaustion` with confidence 0.9, and a second that always answers `no_fault_detected`.
Learn: **the majority-class floor.** Any accuracy claim is meaningless without it, and the always-abstain variant sets the floor for the false-positive metric too.
Proof: both score as expected (~5% and 0%, with the abstainer scoring 100% on H01-H03).

**P2.5.3 · Root-cause scorer**
Build: `eval/scorers/root_cause.py` — exact match on root_cause_class, plus mechanism, culprit-service, and component-precision scoring; top-1 and top-3.
Learn: why the primary metric needs no LLM at all — machine-readable ground truth is what makes the whole eval defensible.
Proof: unit tests over synthetic hypotheses cover exact match, near-miss, and abstention.

**P2.5.4 · Results writer**
Build: the run-record JSON schema — full trace, tool calls, evidence, hypotheses, scores, token counts, **baseline_version**, **reset_method_used**, grounding report, phrasing, repeat index. Written to `eval/results/{timestamp}/`.
Learn: designing the record before generating records. Every ablation, every CI, and every audit later reads this shape; adding a field in Phase 5 means re-running Phase 4.
Proof: a null-agent run writes a complete, schema-valid record.

**P2.5.5 · Wire the audit and smoke target**
Build: `make eval SMOKE=true` running 3 scenarios end to end with the leakage audit executing after the suite.
Learn: closing the loop — injection, scoring, and hygiene checking as one pipeline rather than three scripts.
Proof: smoke suite runs green against the null agent, produces a report, and the audit passes. Tag `v2.5-harness`.

---

## Phase 3 — MCP server layer
*Target: weekend 3. Six servers, all read-only except one gated write.*

**P3.1 · FastMCP hello world**
Build: a two-tool server, a client harness, `make mcp-test SERVER=`.
Learn: the MCP protocol itself — tools, schemas, transports (stdio vs SSE), and how a tool's docstring becomes the model's selection signal. Tool *descriptions* are prompt engineering.
Proof: a tool is callable from a CLI with no agent involved.

**P3.2 · k8s-mcp core tools**
Build: list_pods, describe_pod (including lastState.terminated reason/exitCode), get_events, get_rollout_history, get_container_restarts.
Learn: the Kubernetes API object model and where each failure signal actually lives — OOMKill is in lastState, evictions are in events, revisions are in the ReplicaSet history.
Proof: F03 injected, `describe_pod` returns reason OOMKilled and exitCode 137.

**P3.3 · k8s-mcp leak filtering**
Build: get_resource_config with leak_filter applied; tests proving redaction and LeakFilterEvent emission.
Learn: enforcing a policy at a process boundary rather than trusting every call site.
Proof: with F01 active, the tool's output contains no leak term; the audit passes against a captured trace.

**P3.4 · metrics-mcp query layer**
Build: query_instant, query_range with server-side downsampling, list_metrics.
Learn: why downsampling belongs in the server — a 30-minute range at 15s resolution is 120 points per series, and returning raw series to an LLM is how context budgets die.
Proof: a range query returns bounded points regardless of window size.

**P3.5 · metrics-mcp analysis layer**
Build: compare_to_baseline (resolving a *pinned* baseline_version, never "latest"), get_service_golden_signals, detect_anomalies (ranked sigma deviations).
Learn: pushing computation to the tool layer — the server returns an anomaly vector, not a time series. This is the core answer to the context-explosion question.
Proof: with F01 active, detect_anomalies ranks the pool metrics first; with a healthy system, it returns nothing significant.

**P3.6 · logs-mcp query layer**
Build: query_logs, get_log_volume_timeline, search_log_pattern.
Learn: LogQL beyond the basics — line filters vs label filters vs parsers, and their very different cost profiles.
Proof: each tool returns sane output under load.

**P3.7 · Drain3 template mining**
Build: the miner with persisted state warm across requests, per-(service, window) cache with 5-minute TTL, and a hard 3-second fallback to top-N raw errors with a truncation flag. `make drain-stats`.
Learn: streaming fixed-depth-tree log parsing; why it beats semantic clustering here (speed, determinism, no embedding cost) — and record that comparison as a considered-and-rejected decision.
Proof: 10k+ lines compress to under 20 templates in under 1 second; the fallback path is verified by artificially slowing the miner.

**P3.8 · logs-mcp diagnostic tools**
Build: get_error_summary (templates with counts plus one exemplar), get_stack_traces (deduped by frame signature), get_startup_config (leak-filtered).
Learn: frame-signature deduplication — 4,000 stack traces are usually three distinct traces, and the *count* is itself evidence.
Proof: with F01 active, get_stack_traces surfaces the barrier-parked frames.

**P3.9 · code-mcp**
Build: get_recent_commits, get_commit_diff, blame_file, find_symbol (a real symbol index over the Java sources), get_deploys (leak-filtered except the documented whitelist).
Learn: why find_symbol matters beyond convenience — it is the grounding validator's fabricated-component check.
Proof: find_symbol resolves a class named in a real stack trace to file and line.

**P3.10 · code-mcp gated write**
Build: draft_pr, refusing to execute unless an approval token from the HITL gate is present.
Learn: capability gating at the tool boundary rather than in the prompt — a prompt-level rule is a suggestion; a boundary check is a control.
Proof: calling draft_pr without approval raises; with a token, it produces a patch artifact.

**P3.11 · knowledge-mcp skeleton**
Build: Qdrant running, two collections created (runbooks, incidents), search tools stubbed against an empty index until Phase 5 fills it.
Learn: why runbooks and incident memory are separate collections — different retrieval weights, different confidence treatment, different write policies.
Proof: collections exist; tools return empty results without erroring.

**P3.12 · web-mcp**
Build: search_known_issues, fetch_page, with domain allowlisting and content-size caps.
Learn: treating fetched web content as untrusted data — the same containment discipline as log lines.
Proof: a version-specific query returns a usable result; an oversized page is truncated safely.

**P3.13 · Per-tool cost accounting**
Build: measured token cost of each tool's typical response; `make mcp-cost-report`.
Learn: which tools are context-expensive, which informs both progressive disclosure and the investigator prompts.
Proof: `docs/results/tool-costs.md` committed, ranked.

**P3.14 · Tool grouping and phase close**
Build: the section-7.3 phase-scoped tool groups as config; unit tests for every server that run with no agent present.
Proof: every Phase 3 DoD line checked; `make mcp-test` green for all six. Tag `v3.0-mcp`.

---

## Phase 4 — The agent graph
*Target: weekend 4. Every node is measured against the Phase 2.5 harness from the first commit.*

**P4.1 · LangGraph fundamentals**
Build: a throwaway two-node graph with state, a reducer, and a SQLite checkpointer.
Learn: nodes, edges, channels, reducers, `Annotated[list, operator.add]`, checkpoint threads, and time travel. Build the toy first — debugging these concepts inside a 12-node graph is miserable.
Proof: interrupt the toy graph mid-run, resume it from the checkpoint, and rewind to an earlier state.

**P4.2 · State and Alert models**
Build: `InvestigationState` per section 6.4 in full — including `influenced_by_memory`, `baseline_version`, `grounding_report`, `token_usage`, `model_calls`.
Learn: why `influenced_by_memory` must exist from day one — if it is dropped, the Phase 5.5 anchoring-rate metric becomes uncomputable and the memory evaluation collapses to a single number.
Proof: state round-trips through a checkpoint and back.

**P4.3 · Containment and guardrails**
Build: `containment.py` (delimiting untrusted content, taint propagation) and `guardrails.py` (namespace scope check, output secret scan, hard token cap, injection-pattern *counter*).
Learn: structural isolation vs detection. The scanner is a metric, never a blocker — stripping mutates evidence and can destroy the error message you need.
Proof: an out-of-scope alert is rejected; a fake connection string in output is blocked; the counter increments without blocking.

**P4.4 · Guardrail and triage nodes**
Build: the entry guardrail node and the triage node with its restricted tool group; severity, blast radius, investigator selection.
Learn: conditional fan-out as a cost control — a CrashLoopBackOff alert does not need the config investigator.
Proof: two different alerts select different investigator sets.

**P4.5 · Metrics investigator**
Build: the node with its tool group, the 400-char observation cap, self-ranked relevance, and the 12-item hard ceiling.
Learn: payload discipline — capping *payload* rather than *count*, because F01 needs four evidence items and a count cap of three makes it structurally unsolvable.
Proof: the node returns bounded, well-formed Evidence with a real tool_call and raw_ref on F01.

**P4.6 · Logs investigator**
Build: the node, with all log-derived evidence tainted `contains_untrusted=True`.
Learn: taint propagation from tool boundary through aggregation to the ranker.
Proof: on RT01, the injected log line arrives delimited and flagged.

**P4.7 · Deploy and config investigators**
Build: both nodes with their tool groups.
Learn: the diagnostic value of "what changed" — F08 and F12 are unsolvable without it.
Proof: on F12, the deploy investigator surfaces the culprit SHA.

**P4.8 · Parallel fan-out**
Build: concurrent execution of the selected investigators with the `operator.add` evidence reducer.
Learn: how LangGraph merges parallel branches, and why the reducer choice determines whether concurrency is safe.
Proof: wall-clock timing demonstrates concurrency (four investigators finish in roughly the slowest one's time, not the sum). Recorded.

**P4.9 · Aggregator**
Build: dedupe, contradiction detection, weak-evidence pruning above 20 items.
Learn: why contradictions are *evidence* — "metrics say CPU-bound, logs say blocked on IO" is a signal, and averaging it away destroys it.
Proof: a synthetic contradicting pair is detected and surfaced rather than dropped.

**P4.10 · Grounding validator**
Build: the dedicated node — every hypothesis needs a resolvable Evidence ID; culprit_service checked against the live registry; culprit_component resolved via find_symbol; metric names checked against list_metrics. Failures dropped with a logged reason.
Learn: hallucination control as *code*, not prompt hope. This is the artifact behind interview Q9.
Proof: a deliberately fabricated component name is caught and dropped; the grounding report records it.

**P4.11 · Hypothesis ranker**
Build: ranking with explicit confidence anchors (0.9+ requires direct evidence for every required signal; under 0.4 is speculative), the `no_fault_detected` affordance, and mandatory evidence citation.
Learn: confidence anchoring, and why an abstention affordance is what stops confabulation on healthy systems.
Proof: on H01, the ranker returns no_fault_detected; on F03, it returns memory_pressure with high confidence.

**P4.12 · Bounded re-investigation loop**
Build: the conditional edge on low confidence or unresolved contradictions, capped at 2, with a hard stop.
Learn: cyclic graphs and termination guarantees — this cycle is the reason LangGraph was chosen over a DAG runner, and the cap is why the cycle is safe.
Proof: a forced low-confidence scenario enters the loop and terminates at exactly 2.

**P4.13 · Remediation planner and HITL gate**
Build: the planner (with `is_mitigation_only`), then `interrupt()` before any write, and the approval token feeding code-mcp's draft_pr.
Learn: LangGraph interrupts and resumption; the mitigation-vs-fix distinction that separates a junior answer from a senior one.
Proof: the graph halts at approval; draft_pr cannot execute without resumption.

**P4.14 · Routing wired in**
Build: per-node model selection from ADR-001; per-node cost attribution flowing to `costs.jsonl`.
Learn: where model capability actually matters — cheap models on classification, frontier only on the hard reasoning step.
Proof: `make cost-report` breaks one investigation down by node.

**P4.15 · Replay**
Build: `make investigate-replay TRACE=` restoring a run from its checkpoint and re-executing from a chosen node.
Learn: time-travel debugging as the practical payoff of explicit state — and the source of a concrete interview anecdote about a bug found this way.
Proof: a failed investigation is replayed from the aggregation node.

**P4.16 · The before-column**
Build: the full 20-fault suite run through the Phase 2.5 harness with zero tuning; naive accuracy recorded.
Learn: the discipline of recording a number you are not proud of. This is the honest before-column that makes every later improvement meaningful.
Proof: at least 8 of 20 correct; RT01 leaves the conclusion unchanged; guardrails fire on a crafted out-of-scope alert; every Phase 4 DoD line checked. Tag `v4.0-agent`.

---

## Phase 5 — RAG and the full evaluation harness
*Target: weekend 5. If only one weekend remains after Phase 4, make it this one.*

**P5.1 · Corpus generation**
Build: `knowledge/generate_corpus.py` via **Groq batch mode** — ~30 runbooks, ~15 postmortems (10 mapping to catalog faults, 5 deliberate distractors), 4 service docs, 1 config reference.
Learn: batch inference economics and mechanics; and why a corpus where everything is relevant makes retrieval metrics meaningless.
Proof: ~50 documents generated; batch cost and wall-clock compared against sequential and recorded.

**P5.2 · Corpus leakage audit**
Build: the audit run over the corpus at ingest — no runbook may name a chaos flag or a fault ID.
Learn: leakage has more than one entry point; the retrieval corpus is the second one.
Proof: audit passes; any offending generated text is regenerated.

**P5.3 · Golden document sets**
Build: per-fault relevance labels (which documents *should* be retrieved), authored before any retrieval optimization.
Learn: you cannot optimize retrieval without ground truth, and authoring labels after seeing results is how benchmarks get gamed.
Proof: every catalog fault has a labelled golden set.

**P5.4 · Naive RAG V1**
Build: fixed 512-token chunks, `text-embedding-3-small`, top-k 5, cosine; `knowledge/ingest.py`.
Learn: the baseline pipeline everyone builds — and why measuring it *before* improving it is the entire point.
Proof: search returns results for a fault symptom query.

**P5.5 · Retrieval evaluation**
Build: `make retrieval-eval` computing MRR and nDCG@5 against the golden sets; V1 numbers recorded.
Learn: MRR vs nDCG — what each rewards and when they disagree.
Proof: V1 row committed to the results table. **This row is never edited again.**

**P5.6 - P5.11 · One technique at a time, measured after each.** Each step is: implement → re-run `make retrieval-eval` → record the delta → keep or revert.

| Step | Technique | What it teaches |
|---|---|---|
| **P5.6** | Semantic / section-aware chunking | Naive chunking splits symptom from diagnosis — the single most common RAG failure |
| **P5.7** | Query rewriting (alert text → search intent) | Alert language and runbook language are different vocabularies |
| **P5.8** | Query expansion, 3 variants, RRF fusion | Reciprocal rank fusion as a principled way to merge ranked lists |
| **P5.9** | Hybrid BM25 + dense | Error codes and metric names are exact-match terms; embeddings are bad at them |
| **P5.10** | Cross-encoder reranking | Bi-encoder vs cross-encoder; usually the biggest single win, at a latency cost worth quantifying |
| **P5.11** | Metadata filter by failure class | Using triage confidence to narrow the search space |

Proof for the block: a six-row MRR/nDCG progression table. **The progression is the evidence of engineering** — a single
final number proves nothing.

**P5.12 · Wire retrieval into the graph**
Build: knowledge-mcp backed by the optimized pipeline; runbook evidence entering the investigation as first-class Evidence with source="runbook".
Learn: retrieval as one evidence source among several rather than a separate subsystem.
Proof: an investigation cites a runbook in its evidence chain.

**P5.13 · The full harness**
Build: batched phrasings inside one injection window, steady-state re-verification between phrasings with a `drifted` marker, resumability via a completed-triple checkpoint, `make eval RESUME=`.
Learn: experiment-runner engineering — the difference between 18 hours and 4 is entirely design, not compute.
Proof: a suite killed mid-run resumes without re-running completed triples.

**P5.14 · The scorer suite**
Build: `judge.py` (cross-family, blinded, rubric-anchored 1-5 against the manifest's remediation whitelists/blacklists), `calibration.py` (Brier, ECE over 10 bins, reliability diagram, overconfidence rate, abstention precision), `hallucination.py` (invalid-enum rate, ungrounded-claim rate, fabricated-entity rate, replay verification), `significance.py` (Wilson intervals, McNemar, bootstrap CIs).
Learn: four separate literatures in one sitting — LLM-as-judge bias, calibration theory, grounding audits, and small-n statistics. This is the densest learning step in the project.
Proof: each scorer unit-tested on synthetic inputs with known answers (a perfectly calibrated set must score ECE ~0).

**P5.15 · Ablation runner**
Build: config-driven ablations (`make eval ABLATION=`), all sharing one pinned baseline_version: single-vs-multi-agent, flat-vs-grouped tools, with/without RAG, naive-vs-optimized retrieval, with/without baseline-comparison tool, single-frontier-vs-tiered routing.
Learn: ablation methodology — one variable at a time, shared conditions, and bootstrap CIs on the deltas.
Proof: at least five ablations execute and produce comparable records.

**P5.16 · The full run and the report**
Build: the complete suite (~216 runs, under ~5 hours); `make eval-report`, `make calibration-report`, `make significance-report`, `make judge-agreement`; charts committed.
Learn: reading your own results honestly — where a delta sits inside its confidence interval, say so.
Proof: leakage audit passes on every scenario; inter-judge agreement computed on 20 scenarios; Wilson intervals on every headline number; every Phase 5 DoD line checked. **If calibration is poor, fix it and report the before/after curve** — that artifact is stronger than a good first number. Tag `v5.0-eval`.

---

## Phase 5.5a — Baselines
*Target: half a day plus one evening.*

**P5.5.1 · Feature extraction**
Build: `baselines/features.py` over the standardized window (T_alert − 5m to T_alert), z-scored against the pinned baseline: metric deltas, discrete signals, and the shape features (pool-wait autocorrelation, latency trend slope, metric change ordering).
Learn: feature engineering for time series, and specifically why the shape features matter — autocorrelation is what distinguishes F01's sawtooth from plain undersizing. **No per-fault window tuning**, or the classifier learns the window instead of the fault.
Proof: features extracted for every stored eval run; a feature-importance sanity check runs.

**P5.5.2 · Dataset assembly**
Build: the catalog run 5x to yield ~110 labelled examples; stratified split.
Learn: class balance and stratification with tiny per-class n.
Proof: dataset committed with a class-distribution table.

**P5.5.3 · XGBoost training**
Build: 5-fold CV, hyperparameters recorded, `make train-xgboost`.
Learn: gradient boosting on tabular data, and where it is genuinely excellent — this baseline is meant to be *good*, not a strawman.
Proof: CV accuracy on seen faults recorded (expect ~70%).

**P5.5.4 · Three-way evaluation**
Build: evaluation on seen faults, held-out family variants, and (later) F14.
Learn: the generalization gap made concrete — expect a collapse on held-out mechanisms, and that collapse *is* the argument for the agent.
Proof: three-column table committed.

**P5.5.5 · The window-asymmetry fix**
Build: a constrained comparison run restricting the agent's metrics tools to the same 5-minute window; both constrained and free results reported.
Learn: fairness in comparison design — an interviewer will spot the asymmetry, so eliminate it if possible and disclose it if not.
Proof: both runs recorded, with the treatment stated explicitly in the results doc.

**P5.5.6 · McNemar and the honest concession**
Build: paired significance test on agent-vs-classifier over identical scenarios; `make baseline-compare`; the classifier's genuine advantages written up (~40ms vs ~90s, deterministic, near-zero marginal cost).
Learn: paired vs unpaired tests, and the framing that wins the interview — complementary, not competing: classifier as first-pass triage router, agent for uncertainty and novelty.
Proof: comparison table with CIs and p-value committed.

**P5.5.7 · Human baseline**
Build: one evening, 10 incidents diagnosed from Grafana and Loki only, timed, before looking at ground truth; `baselines/human_baseline.md` with the authorship caveat stated plainly.
Learn: what the agent's tool surface actually feels like to use — this session will generate better tool-design insights than any amount of reading.
Proof: accuracy and minutes-to-diagnosis recorded per incident.

---

## Phase 5.5b — Long-term memory
*Target: rest of weekend 6. The centerpiece feature, and the one most commonly faked.*

**P5.5.8 · Memory schema and store**
Build: `IncidentMemory` per section 9.2 in a separate Qdrant collection — including `discriminating_evidence`, `rejected_hypotheses`, `baseline_version`, and a trace pointer rather than an inlined trace.
Learn: why `rejected_hypotheses` carries the weight — recalling *what ruled a distractor out* teaches discrimination, whereas recalling the answer teaches anchoring.
Proof: a memory writes and retrieves by symptom-signature similarity.

**P5.5.9 · Gated writer**
Build: `memory/writer.py` writing only on `was_correct` or human approval.
Learn: feedback-loop poisoning — an ungated writer turns the agent's own hallucinations into future ground truth, and quality degrades monotonically with no error anywhere.
Proof: **force a wrong conclusion and confirm nothing is written.** Committed as a test.

**P5.5.10 · Recall wired into triage**
Build: `find_similar_incidents` called during triage; `RecalledIncident` populated; `influenced_by_memory` tracked on every hypothesis.
Learn: retrieval-augmented reasoning as distinct from retrieval-augmented generation.
Proof: on F01c, the store returns F01 as the nearest memory.

**P5.5.11 · Controlled seeding**
Build: `make memory-seed CONDITION=cold|warm|poisoned` — warm seeds only same-family *seed* faults; poisoned seeds a plausible-but-wrong incident for the same symptom profile.
Learn: **held-out evaluation design.** Evaluating on seeded incidents makes memory a lookup table reporting ~100% and meaning nothing.
Proof: each condition produces a verifiable store state; the eval refuses to run warm on a seeded fault.

**P5.5.12 · The differentiation step**
Build: the ranker must, before adopting a recalled cause, state the discriminator, *check* it (a tool call if needed), and record `differentiation_result`.
Learn: anti-anchoring as an explicit reasoning step rather than a prompt plea.
Proof: on F01c the trace shows the discriminator stated, checked, and the recalled cause correctly rejected. **This trace is the README's worked example.**

**P5.5.13 · Three-condition evaluation**
Build: cold / warm-naive / warm-with-differentiation / poisoned-naive / poisoned-with-differentiation, on held-out variants only; transfer lift, anchoring rate, poisoning susceptibility, efficiency lift, recall precision.
Learn: reading a five-row table where the interesting result may be a negative one. **The prediction is that memory hurts somewhere** — finding that in your own system is worth more than a clean win.
Proof: the table committed with CIs; at least one honest negative result written into `what-didnt-work.md`.

**P5.5.14 · Embedding visualization**
Build: t-SNE over symptom signatures, coloured by root_cause_class, shaped by mechanism_class; `make memory-viz`.
Learn: dimensionality reduction and its honest limits (t-SNE distances between clusters are not meaningful — say so in the caption).
Proof: the image shows families clustering while mechanisms separate within them. Tag `v5.5-memory`.

---

## Phase 6 — F14, polish, extensions
*Target: weekend 7. Items 1 and 2 are never cut, and item 1 comes first.*

**P6.1 · Freeze the agent**
Build: a tag and an explicit written commitment in STATUS.md that no prompt, tool, or retrieval change happens after this point.
Learn: pre-registration as a research practice — the freeze is what makes the F14 result meaningful.
Proof: `v6.0-frozen` tagged.

**P6.2 · Author F14**
Build: the unknown fault — mechanism outside every existing family (candidate: thread-pool deadlock from lock-ordering inversion across two services), full manifest, signal separation verified.
Learn: authoring a test you are not allowed to iterate against.
Proof: F14 injects and tears down cleanly. **Do not run the agent on it yet.**

**P6.3 · Run F14 once**
Build: one run per memory condition, 3 repeats for variance. Whatever it scores is what gets reported, including zero.
Learn: the value of an honest ceiling. A failure here yields a *better* interview answer than a success, because it names the failure mode instead of leaving it hypothetical.
Proof: result recorded in the results table and pasted into interview-defense Q15. **No tuning after this.**

**P6.4 · The README**
Build: the full section-13 structure — one-sentence description, architecture diagram, asciinema recording, headline results **with confidence intervals**, the F01c worked example, the hallucination-control section, the calibration diagram, the memory table, the baselines, the F14 result, ablations with non-significant deltas labelled, and the experimental-hygiene section.
Learn: technical writing for a 90-second reader. The hygiene section is the part almost nobody has — lead with the leakage story.
Proof: a reader who never runs `make up` can state what was built, what it scores, and why the number is trustworthy.

**P6.5 · asciinema recording**
Build: a 90-second unedited recording of one full investigation.
Proof: linked above the fold in the README.

**P6.6 · Interview defense, finalized**
Build: all 19 answers with real numbers, each in claim → artifact → honest limitation form; Q19 rewritten per section 2.1 of this plan.
Learn: rehearsing the concessions. The third part of each answer is what separates a strong candidate from a rehearsed one.
Proof: every placeholder replaced; answered aloud twice without reading.

**P6.7 · FastAPI backend** — investigation API with SSE progress streaming. *Learn: streaming an agent's intermediate state, and why that changes the UX of a 90-second operation.*

**P6.8 · QLoRA fine-tune** — Qwen 2.5 3B on log-template → failure-class, data from the simulator via Groq batch, Colab T4, W&B tracked, evaluated against GPT-4o-mini. *Learn: 4-bit quantization, LoRA adapters, and where a small fine-tune genuinely beats a frontier call.*

**P6.9 · Modal deployment** — the fine-tuned classifier as an endpoint the logs investigator actually calls. *Learn: serverless GPU cold-start economics. This is what turns "I fine-tuned a model" into "I deployed a fine-tuned model into a live system."*

**P6.10 · React dashboard** — investigation timeline, evidence graph, confidence bars, the recalled-memory panel showing the differentiation check, approval UI.

**P6.11 · Multi-modal evidence** — Grafana screenshot to a vision model as an evidence source, with the ablation: does vision beat PromQL or just cost more?

**P6.12 · Final pass** — `what-didnt-work.md` completed, all ADRs current, release tagged, `docs/experimental-hygiene.md` written. Tag `v1.0`.

---

## 4. The learning spine

Concepts mapped to the step that teaches them and the interview question that tests them. Use this to check that a
phase actually taught what it was supposed to.

| Concept | Learned at | Defends |
|---|---|---|
| Structured outputs, cross-provider | P0.3-P0.5 | Q9 |
| Closed taxonomy as hallucination control | P0.1, P4.10 | Q9 |
| Kubernetes failure signals (OOMKill, CFS, evictions) | P1.1, P2.12, P3.2 | Q7 |
| PromQL and histogram quantiles | P1.7, P3.4 | Q4 |
| Loki label design | P1.9, ADR-003 | Q4 |
| Connection-pool mechanics | P1.5, P2.10 | Q18, worked example |
| Open vs closed load models | P1.11 | platform credibility |
| Baseline versioning and drift | P1.20 | Q11, Q12 |
| Ground-truth leakage, three layers | P1.16, P2.7-P2.9 | **Q12** |
| Active readiness and assertive teardown | P2.3, P2.4 | Q11 |
| Signal separability as a precondition | P2.11 | Q11, Q18 |
| Null-agent floors | P2.5.2 | Q1, Q11 |
| MCP protocol and boundaries | P3.1-P3.3 | Q8 |
| Server-side computation for context control | P3.5, P3.7 | **Q4** |
| Drain3 template mining | P3.7 | Q4 |
| LangGraph state, reducers, checkpoints, cycles | P4.1, P4.8, P4.12 | **Q3** |
| Prompt-injection containment | P4.3, P4.6, RT01 | **Q5** |
| Grounding validation | P4.10 | **Q9** |
| Confidence anchoring and abstention | P4.11 | Q10 |
| HITL interrupts and capability gating | P3.10, P4.13 | design stance |
| Model routing and cost tiering | P0.6, P4.14 | **Q14** |
| RAG progression, technique by technique | P5.4-P5.11 | Q4 |
| Retrieval evaluation (MRR, nDCG) | P5.5 | Q4 |
| LLM-as-judge bias control | P0.7, P5.14 | **Q6** |
| Calibration (Brier, ECE, reliability) | P5.14, P5.16 | **Q10** |
| Small-n statistics (Wilson, McNemar, bootstrap) | P5.14, P5.5.6 | Q1, Q11 |
| Ablation methodology | P5.15 | Q4, Q8 |
| Feature engineering for time series | P5.5.1 | Q1 |
| Gradient boosting | P5.5.3 | Q1 |
| Memory write-gating and poisoning | P5.5.9 | **Q2** |
| Held-out evaluation design | P5.5.11 | **Q2, Q11** |
| Anti-anchoring by differentiation | P5.5.12 | **Q2** |
| Pre-registration and frozen evaluation | P6.1-P6.3 | **Q15** |
| QLoRA and serverless GPU deployment | P6.8-P6.9 | Q14 |

---

## 5. Calendar (indicative — today is Mon 2026-08-24)

| Block | Dates | Content | Non-negotiable exit |
|---|---|---|---|
| Weeknights | Aug 24-28 | Phase F (F0-F8), Phase 0 (P0.1-P0.8) | ADR-001 written from real conformance data |
| Weekend 1 | Aug 29-30 | Phase 1 (P1.1-P1.21) | `make up` under 10 min; baseline v1 recorded |
| Weekend 2 | Sep 5-6 | Phase 2 (P2.1-P2.22) | Planted-leak test passes; all faults signal-separated |
| Weeknights | Sep 7-11 | Phase 2.5 (P2.5.1-P2.5.5) | Smoke suite green against the null agent |
| Weekend 3 | Sep 12-13 | Phase 3 (P3.1-P3.14) | All six servers testable without an agent |
| Weekend 4 | Sep 19-20 | Phase 4 (P4.1-P4.16) | Naive accuracy recorded; RT01 clean |
| Weekend 5 | Sep 26-27 | Phase 5 (P5.1-P5.16) | Full suite under 5h; calibration curve produced |
| Weekend 6 | Oct 3-4 | Phase 5.5a + 5.5b | Three-condition memory table; write gate tested |
| Weekend 7 | Oct 10-11 | Phase 6 (P6.1-P6.6 minimum) | F14 run once; README shipped |
| Spillover | Oct 17-18 | Phase 6 extensions (P6.7-P6.12) | Optional |

Phase 2 is the most likely to overrun — it has 24 scenarios each needing a real code path. Budget a weeknight or two
after Weekend 2 and do not compress it by skipping `verify-signals`.

---

## 6. Risk register with tripwires

Each risk has an early-warning signal. If a tripwire fires, stop and address it before continuing — every one of these
produces plausible-but-wrong results rather than errors.

| Risk | Tripwire | Response |
|---|---|---|
| Ground-truth leakage | Accuracy jumps above ~85% before Phase 5 tuning, or the leak filter fires in normal operation | Stop. Audit traces by hand. A firing filter means neutral naming failed |
| Teardown contamination | `reset_method_used` shows full_reset more than twice per suite | Find the leaking resource; add a global assertion for it |
| Baseline drift | `make baseline-verify` fails, or z-scores look uniformly odd | Re-record; note in what-didnt-work.md whether results shifted |
| Judge self-preference | Judge scores exceed rule-based scores consistently | Report both; lean on rule-based; disclose |
| Memory as lookup table | Warm accuracy above ~90% on held-out variants | Verify the seeding condition — that number means a seed leaked |
| Window asymmetry | — | Run the constrained comparison; disclose either way |
| Scope creep | Any work not traceable to a step ID | Non-goals in spec section 0.3 are binding |
| Budget | `make cost-report` exceeds $4 for a single suite | Optimize before iterating; move development to Groq/cached replays |
| Platform footprint | Cluster over ~20 GB or the machine swaps | Drop to 3 services; observability is never cut |
| Fault not observable | `verify-signals` shows under 2 sigma separation | Fix the fault or delete it. A fault the platform cannot show is a broken test case, not a hard one |
| Context reset mid-project | — | STATUS.md is the recovery mechanism. Keep it current every session |

---

## 7. What "shippable" means at each stop point

The phases are ordered so that stopping early still leaves something defensible.

| Stop after | What you can honestly claim |
|---|---|
| Phase 1 | A reproducible, fully instrumented microservice failure lab on real Kubernetes |
| Phase 2 | The above, plus 24 labelled, verified, leak-audited failure scenarios with assertive teardown — **already rarer than most portfolio projects** |
| Phase 2.5 | The above, plus an evaluation harness with a null-agent floor |
| Phase 3 | The above, plus six tested MCP servers usable by any agent framework |
| Phase 4 | A working agentic incident investigator with a measured naive accuracy |
| Phase 5 | The full research artifact: ablations, calibration, significance, hygiene |
| Phase 5.5 | The above, plus baselines and the memory result — the strongest single table in the project |
| Phase 6 | The complete story, including an honest generalization ceiling |

---

## 8. First three actions

1. **F0** — install kind, helm, uv, JDK 21; start Docker Desktop with 16 GB; get the three API keys.
2. **F1-F8** — repo skeleton, uv project, stubbed Makefile, cost ledger, tracking docs. One evening.
3. **P0.1-P0.8** — the spike. Half a day. Do not start Phase 1 until ADR-001 exists with real numbers in it.

Then Phase 1, and only Phase 1. Do not scaffold later phases. Do not write agent code in week one.
