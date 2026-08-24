# ADR-000: Project goals, constraints, and non-goals

**Status:** accepted
**Date:** 2026-08-24
**Step:** F6

## Context

Project Sentinel is a multi-week build with two audiences: a hiring reviewer
reading the repository, and an interviewer probing the reasoning behind it. Those
audiences reward different things, and without a recorded set of goals the
project drifts toward whichever is most fun that weekend -- typically the agent,
which is exactly the wrong order.

The scope is also large enough that "what is not in scope" has to be written
down. Every phase has an adjacent, tempting extension.

## Decision

**Goals, in priority order.**

1. **A trustworthy number.** The headline claim is a measured root-cause accuracy
   against a fault catalog, with confidence intervals, produced by a harness whose
   traces have been audited for ground-truth leakage. The claim the project
   defends is not "the agent works" but "here is the number, here is how it was
   measured, and here is why the measurement is trustworthy."
2. **Learning as a deliverable.** `docs/learning-log.md` and
   `docs/interview-defense.md` are artifacts on equal footing with the code. A
   step whose Proof line is "read and understood" is as binding as one that ships
   a module.
3. **A platform that fails realistically.** Faults must arise from real mechanisms
   -- a pool held across a barrier, a cgroup CFS quota, a consumer-group rebalance
   -- not from injected `sleep()` calls or forced exceptions.

**Constraints.**

- **$50 total LLM spend.** Enforced by the ledger (F5) and checked at every
  session end from Phase 4 onward.
- **One workstation:** 32 GB RAM, 16 logical CPUs, Docker Desktop's Linux backend.
  Everything runs locally; there is no cloud budget.
- **Three providers, minimum two frontier.** The ranker and the judge must come
  from different model families. A model grading its own output is not an
  evaluation, and the cross-family requirement is what makes the judge numbers
  defensible.
- **Evenings and weekends**, ~7 weekends. The cut ladder in the grand plan decides
  in advance what gets dropped when a phase overruns.

**Non-goals.**

- **Production readiness.** No HA, no multi-tenancy, no cost-optimised inference
  serving. This is an evaluation rig, not a product.
- **Remediation.** The agent diagnoses; it does not fix. Exactly one gated write
  tool exists across six MCP servers, and it stays gated.
- **Beating a SOTA benchmark.** The contribution is the measurement apparatus --
  the fault catalog, the leakage audit, the versioned baselines -- not a
  leaderboard position.
- **A novel agent architecture.** LangGraph, standard nodes, standard RAG. The
  interesting part is deliberately the evaluation, not the graph.

## Consequences

Ordering becomes non-negotiable: platform, then faults, then harness, then agent.
Building the agent first would be more immediately satisfying and would produce a
number nobody should believe.

The $50 ceiling forces cheap models onto high-volume paths (corpus generation,
distractor drafting) and constrains the number of eval repeats. Repeats are cut
from 3 to 2 before scenarios are cut, because widening a confidence interval is
honest and visible while dropping scenarios silently narrows what the number
covers.

Declaring remediation a non-goal removes the most impressive-looking demo. That
is accepted: an agent that writes to a cluster it diagnosed from leaked evidence
is worse than useless, and the write surface is where that failure would land.

## Alternatives rejected

**Docker Compose instead of Kubernetes.** Far cheaper to run and quicker to
build. Rejected because half the fault catalog depends on mechanisms Compose does
not have: OOMKill with `exitCode 137` in `lastState.terminated`, CFS quota
throttling, eviction events, rollout revision history. Those are the signals that
make the diagnosis non-trivial.

**A single frontier provider.** Cheaper and simpler. Rejected because the judge
would then share a family with the ranker, and self-evaluation is the single
easiest way to produce a number that does not survive scrutiny.

**Skip the fault catalog; use chaos-engineering tooling off the shelf.** Faster to
a demo. Rejected because off-the-shelf chaos injects *symptoms* (kill a pod, add
latency), and a symptom has no root cause to find. The catalog exists so that
each scenario has a mechanism, a set of required evidence, and a set of
distractors.

**Build the agent first and evaluate later.** The most common way this kind of
project is built. Rejected explicitly -- see the harness deviation in the grand
plan, which moves a thin harness to Phase 2.5 precisely so that no Phase 4 tuning
decision is made against intuition.
