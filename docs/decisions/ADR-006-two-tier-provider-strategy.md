# ADR-006: Develop on free providers, pay only for the final scored run

**Status:** superseded by [ADR-007](ADR-007-one-api-per-role.md)
**Date:** 2026-08-25 (superseded the same day, at P0.3)
**Step:** F0 / pre-P0.3

> **Superseded.** The two-tier split below is no longer how Sentinel works. It divided the
> project across *provider* boundaries -- free vendors in dev, paid vendors for the scored
> run -- which committed us to four schema-enforcement mechanisms and a conformance spike
> whose only output was a description of how cheap models fail. ADR-007 replaces it with one
> API per role, each having both a free and a paid tier, so the switch is billing rather than
> a change of vendor.
>
> **The reasoning below is kept unedited on purpose.** Two things in it survived and are worth
> finding here: the observation that free tiers are rate-limited rather than priced, and the
> argument that `run_tier` must be stamped on every record so two configurations can never be
> silently averaged. Both carry forward into ADR-007. What did not survive is the assumption
> that "free" and "paid" must mean different providers.

## Context

The spec is internally inconsistent about money. §0.4 states the project *"runs entirely
locally. No paid vendor accounts required."* §2.2 then budgets ~$20 for a frontier ranker and
~$10 for a frontier judge. Both cannot be true, and the ambiguity has to be resolved before
`sentinel/common/llm.py` is written in P0.3, because the provider abstraction and the price
table are shaped by the answer.

The forcing question was asked plainly: **paying for API keys does not make this project more
hireable than the same project built for free.** That is correct, and it is worth being
precise about why. What a reviewer can see and check is the measurement apparatus — the fault
catalog with machine-readable ground truth, the leakage audit, the versioned baselines, the
cross-family judge, the confidence intervals. None of those depend on which vendor served the
tokens. Spend is not a signal; rigour is.

Two constraints pull the other way. First, §8.4's family-separation requirement is real: the
judge must not share a model family with the ranker, or it grades its own output. Second, the
headline accuracy number is the thing most people will look at, and a materially weaker model
depresses it.

Relevant fact about the current landscape (verified 2026-08-25, and volatile): free tiers now
include frontier-class models without a credit card — Gemini via AI Studio at roughly
100 RPD on 2.5 Pro and 250–1,000 RPD on Flash, Groq at ~30 RPM on Llama 3.3 70B, Cerebras at
~1M tokens/day, Mistral at ~1B tokens/month. The binding constraint on free tiers is
**rate, not price**.

Sizing the workload against that: with the §10 tiered routing, one 216-run suite needs roughly
430 ranker/planner calls and 216 judge calls. Everything else — triage, four investigators,
aggregation, grounding — is ~4,000 calls on the cheap tier. 430 calls against a 250–1,000 RPD
free quota is one to two days of wall-clock, not a wall.

## Decision

**Two tiers, selected by one setting, not two configurations.**

`SENTINEL_RUN_TIER` is `dev` (default) or `final`.

- **`dev`** — every node on a free provider. Gemini is frontier A (hypothesis ranker,
  remediation planner); Groq and Cerebras carry the cheap tier and supply frontier B for the
  judge from a different family (Meta / open-weight); Ollama runs the guardrail and grounding
  validator locally. **Cost: $0.** All building, iteration, debugging, and ablation
  development happen here.
- **`final`** — the ranker and judge move to the paid frontier pair (OpenAI + Anthropic) for
  the one scored suite that produces the README numbers. **Cost: ~$10–15**, once.

Two supporting mechanisms, because the risks of this choice are the kind that fail silently:

1. **`run_tier` is stamped on every ledger line** (`sentinel/common/ledger.py`) and will be
   stamped on every run record. A ledger that cannot distinguish tiers would average two
   different systems into one number, and so would any accuracy figure derived from those
   runs.
2. **Free-tier models are priced at `$0.00` explicitly and by name** in
   `sentinel/common/prices.py`, never by falling through to the unknown-model path. `$0` must
   mean "verified free"; `price_source: UNKNOWN` must mean "nobody has checked". Collapsing
   those two is how a budget ceiling stops meaning anything.

`make check-keys` therefore fails only on missing *free-tier* credentials. The paid pair is
reported as informational until `make check-keys FINAL=1`.

## Consequences

**Easier.** Development is unblocked today with two no-card signups. The $50 ceiling stops
being a constraint that shapes decisions and becomes a formality. Iteration is guilt-free —
the usual failure mode of a metered project is under-experimenting to save money, and that
mode disappears. And "reproducible at $0, no vendor account required" is a claim a reviewer
can actually act on, which §0.4 wanted all along.

**Harder.** Three things, honestly:

- **Wall-clock replaces money as the scarce resource.** A dev suite spans one to two days
  against free rate limits. This is absorbed rather than solved: §8.9 already requires the
  harness to be resumable and checkpointed over completed `(scenario, phrasing, repeat)`
  triples. That requirement was written for a different reason and happens to make free tiers
  viable.
- **Dev and final numbers are not comparable.** Mitigated structurally by `run_tier` on every
  record, not by remembering. Any cross-tier comparison must split on the field.
- **Free-tier terms move.** Google cut Gemini's quotas by 50–80% in late 2025. The observed
  limits get re-measured at P0.5 and pinned, dated, in ADR-001; `price_source` carries the
  verification date into every ledger line.

**A genuine gain, not a consolation.** The Phase 0 conformance spike (§2.4) becomes a more
useful experiment. It was always going to measure structured-output conformance across
providers; running it across Gemini's `responseSchema`, Groq's JSON mode, and Ollama's local
formatting compares **three genuinely different enforcement mechanisms** instead of
confirming that OpenAI's strict `json_schema` works. That is a better table and a better
interview answer.

**On the headline number.** Absolute top-1 accuracy in the dev tier will be lower than the
final tier's. This is stated, not hidden. It also matters less than it appears: the artifacts
that make this project unusual — anchoring rate, transfer lift, the calibration curve, the
leakage audit result, every ablation delta — are *differences measured within a single
configuration*. They are model-independent findings and remain valid at any capability level.

## Alternatives rejected

**Pay for everything (the spec's §2.2 budget, ~$30).** Simplest routing, best absolute
accuracy, fastest suite. Rejected on the grounds the question raised: the spend buys nothing a
reviewer can see, and it contradicts §0.4. It also creates a subtle experimental hazard —
under a live meter there is real pressure to run fewer repeats, and cutting repeats narrows
confidence intervals dishonestly.

**All-free, including the final run.** Genuinely tempting, and $0 end-to-end. Rejected because
the final scored suite is the one artifact where the absolute number is read at face value by
people who will not read the methodology section. Roughly $10–15 to remove "your accuracy is
low because you used free models" as an objection is worth it — and it is spent *once*, on a
suite that is already frozen, rather than across weeks of iteration.

**Google Cloud's $300 free-trial credit via Vertex AI**, which serves both Gemini and Claude.
$0 out of pocket and no rate-limit pain — strictly better on paper. Rejected for two reasons:
it requires a card on file, which reintroduces exactly the barrier this decision removes; and
the credits expire on a fixed clock, which would put a deadline on a seven-weekend project
whose schedule is already the scarcest resource. Worth reconsidering at Phase 5 if the timing
happens to line up.

**One provider for both ranker and judge.** Cheapest and simplest. Rejected outright — it
breaks §8.4. Self-preference bias inflates the remediation score with no visible signal, and a
single interview question ("how do you know the judge isn't grading itself favourably?")
dismantles the result. Family separation holds in **both** tiers; it is a claim about model
families, never about price.
