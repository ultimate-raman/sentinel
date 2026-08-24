# Interview defense

> **⚠ INCOMPLETE — §16 of the spec is not yet pasted in.**
>
> Step F7 calls for section 16 of the Project Sentinel spec to be copied in
> **verbatim, with its placeholders intact**, so that real numbers can be pasted
> over them as they land. The spec document is not in this repository, so that
> paste is outstanding. Everything below is the scaffold plus the answers that
> are already settled; **do not treat the question numbering as authoritative
> until §16 is pasted in and reconciled.**
>
> Action: drop the spec into the repo (or paste §16 here) and reconcile.

Every number in this file must be traceable to a committed run record. A
placeholder that survives to the end of the project is a claim that cannot be
defended — which is the point of leaving them visible.

---

## Placeholders awaiting real numbers

| Placeholder | Lands at | Source of truth |
|---|---|---|
| `<ROOT_CAUSE_ACCURACY>` | P5.11 | `eval/results/{ts}/` aggregated, with CI |
| `<TOP3_ACCURACY>` | P5.11 | same |
| `<NULL_AGENT_BASELINE>` | P2.5 | null-agent smoke run |
| `<XGBOOST_BASELINE>` | P5.5a | `make train-xgboost` |
| `<HUMAN_BASELINE>` | P5.5a | `baselines/human_baseline.md` |
| `<JUDGE_AGREEMENT>` | P5.9 | `make judge-agreement` |
| `<RETRIEVAL_PRECISION>` / `<RETRIEVAL_RECALL>` | P5.3 | `make retrieval-eval` |
| `<TOTAL_USD_SPENT>` | ongoing | `make cost-report` |
| `<COST_PER_INVESTIGATION>` | P4.10+ | ledger, per `trace_id` |
| `<MEMORY_ANCHORING_RATE>` | P5.5b | `influenced_by_memory` in run records |
| `<F14_GENERALIZATION>` | P6 | held-out fault |

---

## Q19 — What would you do differently? (**answer rewritten**)

The spec's own §16 lists harness ordering as the top regret: *"Build the eval
harness before the agent. I built the agent in Phase 4 and the harness in Phase
5, which meant a week of tuning against intuition instead of numbers."*

**That answer no longer applies and must not be given.** This build deviates from
the spec deliberately: a thin harness — scenario runner, exact-match root-cause
scorer, results writer, leakage audit — lands in **Phase 2.5**, validated against
a *null agent* that always answers `pool_exhaustion`, before any agent code
exists. See `docs/GRANDPLAN.md` §2.1.

**The replacement answer:**

> I built a thin evaluation harness before the agent, specifically because tuning
> against intuition is the standard failure mode in this kind of project. The
> null-agent smoke test — an "agent" that always answers `pool_exhaustion` —
> existed before any real agent code, and it caught two scorer bugs before they
> could contaminate a real number. Phase 4 had a measured accuracy from its first
> commit rather than a feeling.

Then use the remaining slots for the two regrets that will still be genuine:

**1. Leakage auditing arrived later than it should have.** The obfuscation
registry and leak filter are written in Phase 2, but the audit only runs across
*every* surface — tool results, reasoning traces, and the RAG corpus — from Phase
5.2 onward. The corpus is a second, independent leakage entry point, and it was
not obvious until the corpus existed. Auditing one surface early creates false
confidence about the others.

**2. Calibration instrumentation is late.** Confidence-versus-correctness only
becomes measurable at P5.12, which means every earlier tuning decision optimised
accuracy without knowing whether the agent's confidence meant anything. An agent
that is 60% accurate and knows which 60% is more useful in incident response than
one that is 70% accurate and uniformly certain.

---

## Settled answers (no numbers required)

### Why Kubernetes rather than Docker Compose?

Half the fault catalog depends on signals Compose does not produce: OOMKill with
`exitCode 137` in `lastState.terminated`, CFS quota throttling, eviction events,
rollout revision history. Those are what make the diagnosis non-trivial — without
them the agent is reading application logs and nothing else. See ADR-000.

### Why two frontier providers rather than one?

The ranker and the judge must come from different model families. A model grading
its own output is not an evaluation; the correlation between "text I would
produce" and "text I score highly" is exactly the bias the judge is supposed to
be free of. Making this non-optional costs a second billing account and removes
the most common objection to LLM-as-judge numbers. See ADR-000; the specific
assignment is decided at P0.7 from Phase 0 conformance data and recorded in
ADR-004.

### Why is remediation a non-goal?

The agent diagnoses; it does not fix. Exactly one gated write tool exists across
six MCP servers. An agent that writes to a cluster it diagnosed from evidence
that might be leaked is worse than useless, and the write surface is precisely
where that failure would land. See ADR-000.

### Why per-node cost attribution?

A per-run total cannot answer whether routing helped. Routing means sending cheap
nodes to a cheap model, and measuring that requires knowing what each node spent.
The attribution had to exist before the graph did, because retrofitting it means
re-running every experiment — so `node` is a required argument with no default in
`sentinel/common/ledger.py`. See F5.

### Why does an unpriced model record `usd: null` rather than `0`?

Because a budget ceiling enforced against a price table with a silent hole in it
is not a ceiling. `make cost-report` counts unpriced calls, prints a warning that
the real total is higher than shown, and exits non-zero. See F5.

### Why Git Bash rather than WSL2, given the target is Linux?

The cluster is genuinely Linux either way — kind runs its nodes on Docker
Desktop's Linux backend. What WSL2 would have improved is the fidelity of the
*tooling* environment, and the tooling is not what is being evaluated. Against
that, this build is agent-assisted, so the most frequent operation is a file
edit, and routing every edit across the WSL filesystem bridge costs more than the
fidelity gains. See ADR-002 for the full alternatives-rejected section.
