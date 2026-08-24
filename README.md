# Project Sentinel

An agentic incident-response system that diagnoses root causes in a deliberately fragile
Kubernetes microservice platform, evaluated against a versioned fault catalog with a
leakage-audited harness.

**Status:** Phase F (Foundations) — step F1 complete. See [`docs/STATUS.md`](docs/STATUS.md).

---

## What this is

A four-service Kubernetes platform is instrumented with metrics, structured logs, and traces,
then broken on purpose by a catalog of parameterised faults. An LLM agent investigates through
read-only MCP tool servers and produces a root-cause hypothesis. An evaluation harness injects
each fault, waits for it to actually manifest, runs the agent, scores the answer against a closed
taxonomy, and audits every trace for ground-truth leakage.

The claim the project defends is not "the agent works" — it is **"here is the number, here is how
it was measured, and here is why the measurement is trustworthy."**

## Layout

| Path | Contents |
|---|---|
| `platform/` | kind cluster, Helm charts, the four services, observability stack, load generator |
| `faults/` | Fault manifest schema, catalog, injector, readiness gating, obfuscation registry |
| `mcp/` | Six read-only MCP servers: k8s, metrics, logs, code, knowledge, web |
| `agent/` | The LangGraph investigation graph, nodes, routing, guardrails |
| `eval/` | Harness, scorers, leakage audits, scenarios, run records |
| `knowledge/` | RAG corpus generation and ingestion |
| `memory/` | Long-term incident memory |
| `baselines/` | Versioned healthy-platform recordings and human baseline |
| `sentinel/common/` | Config, cost ledger, provider-agnostic LLM client |
| `spike/` | Phase 0 provider schema-conformance spike |
| `docs/` | Grand plan, status, ADRs, learning log, results, interview defense |

## Getting started

Not yet — the bring-up path lands in Phase 1. Until then:

```bash
make help
```

## Documents

- [`docs/GRANDPLAN.md`](docs/GRANDPLAN.md) — the authoritative step ladder
- [`docs/STATUS.md`](docs/STATUS.md) — current step, next steps, blockers
- [`docs/decisions/`](docs/decisions/) — ADRs for every irreversible choice
