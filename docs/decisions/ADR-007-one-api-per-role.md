# ADR-007: One API per role; the free-to-paid switch is billing, not code

**Status:** accepted — supersedes ADR-006; **amended by
[ADR-008](ADR-008-pinned-gemini-model-ladder.md)** (2026-08-26)

**Date:** 2026-08-25
**Step:** P0.3

> **Amendment, ADR-008.** This ADR located cost tiering inside one Gemini family —
> "Flash-Lite → Flash → Pro" — without naming model ids. The ids the repo supplied by
> implication (`gemini-2.5-*`) were retired to new accounts and return 404 on first live use, so
> ADR-008 pins the ladder to `gemini-3.5-flash-lite` → `gemini-3.6-flash` →
> `gemini-3.1-pro-preview`, verified by calling.
>
> ADR-008 also **qualifies one claim below.** The reasoning that dev→final is a billing change
> rather than a vendor change stands. But the free tier has **no Pro quota at all** (429), so the
> top rung is not merely cheaper in development — it is unexercisable until billing is enabled,
> and the all-Pro arm of §10's routing ablation cannot be run before then. That consequence is
> not stated anywhere in the text below, and it is the kind of thing better found here than
> during a scored run.
>
> Nothing below is edited. The argument for two providers, for one API per role, and for
> `run_tier` recording billing state is unaffected by a model family being retired.

## Context

ADR-006 resolved the spec's cost contradiction by splitting the project across **provider
boundaries**: develop on Gemini + Groq + Cerebras + Ollama for free, then move the ranker and
judge to OpenAI + Anthropic for the one scored run. It was a reasonable answer to the question
it asked, and the question was wrong.

Writing `sentinel/common/llm.py` is what exposed it. Four providers meant four different
schema-enforcement mechanisms — Groq JSON mode treats a schema as a hint, Gemini's
`responseSchema` is a restricted OpenAPI dialect, Cerebras is OpenAI-compatible `json_schema`,
Ollama compiles the schema to a GBNF grammar and constrains sampling. Four points on a
spectrum from "asks nicely" to "physically cannot deviate".

That spectrum is interesting to know about. Building on top of it is not. It committed the
project to:

- **Four adapters**, plus a conformance spike (P0.4, P0.5) whose entire purpose was to discover
  which of the four could be trusted with which schema.
- **A cross-tier comparability hazard.** Dev numbers and final numbers came from different
  models, so no dev measurement could be quoted as a result — mitigated by stamping `run_tier`
  on every record, but mitigated, not removed.
- **A local dependency** (Ollama) that had to be installed and kept running before a test suite
  could pass.

The forcing question, asked plainly during P0.3: *why is this project measuring which cheap
model mangles our schemas?* That is not a finding. It is a well-known property of cheap models,
and the effort spent characterising it buys nothing a reviewer would credit. ADR-006 accepted
that entire body of work in order to avoid spending roughly $15.

The second realisation is that ADR-006 conflated two things that are orthogonal. **Cost tiering
does not require multiple providers.** Cheap-vs-capable routing — a genuine headline result,
measured by the routing ablation — is fully available *within one family*: Gemini Flash-Lite →
Flash → Pro, or nano → mid → flagship on any major vendor. Multi-provider was never what made
tiering possible.

What remains, once that is stripped out, is exactly one requirement that genuinely forces a
second provider: **SPEC §8.4's family separation.** The judge must not share a model family
with the ranker, or it grades its own output — a documented self-preference bias, and the
credibility of the headline accuracy number depends on it. That is a methodology constraint,
not a cost decision, and it sets the provider count at two.

Finally, the premise that free and paid mean different *providers* is simply false for the
providers that matter here. Google AI Studio serves the Gemini API on a free tier by default
and moves to paid limits when billing is enabled on the project — **same endpoint, same key,
same SDK, same schema handling.** Groq likewise offers free and paid tiers over one API.

## Decision

**One API per role. Two providers total, chosen so that each has both a free and a paid tier
on the same endpoint.**

| Role | Provider | Family | Free → paid |
|---|---|---|---|
| Ranker, planner, triage, investigators — everything on the main path | **Gemini** (Google AI Studio) | Google | enable billing on the project; key and code unchanged |
| Judge — and only the judge | **Groq** | Meta / Llama | paid tier on the same API |

Cheap-vs-capable tiering happens **inside Gemini** (Flash-Lite → Flash → Pro), so the routing
ablation is unaffected by there being only one provider on the main path.

**`SENTINEL_RUN_TIER` survives, with a narrower meaning.** It no longer selects *providers*; it
records which billing tier produced a record, and may select a larger model within the same
family. It is still stamped on every ledger line, because free-tier and paid-tier runs can
still differ in model size and must never be silently averaged.

**Schemas adapt to the chosen API, once.** Where our emitted JSON Schema uses a keyword the
Gemini API does not accept — `prefixItems` from `Evidence.timestamp_window` is the known
candidate — the *schema* changes, in `agent/schemas.py`, and the matter is closed. Sentinel does
not carry a per-provider schema-translation layer. There is no provider to translate for.

**Ollama, Cerebras, OpenAI and Anthropic leave the code path.** Their keys may remain in `.env`;
nothing reads them.

## Consequences

**Easier.** Two adapters instead of four. The Ollama install requirement disappears, and with
it a local daemon that had to be running for a test suite to pass. The Phase 0 spike collapses
from a comparative measurement (20 calls × 4 schemas × 4 models, plus a results table and an
ADR to interpret it) into a smoke test: round-trip four schemas through two providers, fix
whatever the schemas need. Dev and final numbers become far more comparable than ADR-006 could
make them, because the tiers now differ by billing and possibly model size, not by vendor.

**Harder — and these are real.**

- **Development is no longer free in principle.** It is free *in practice* while inside Gemini's
  free quota, but the design now assumes a card can be attached when quota or quality demands
  it. ADR-006's "reproducible at $0, no vendor account required" claim is weakened. What
  replaces it is narrower and still true: the pipeline runs on a free tier, and the paid tier
  is the same API with higher limits.
- **The $50 ceiling stops being decorative.** Under ADR-006 it was a formality. It is now a
  number the ledger has to defend, which is arguably the correct state for a project whose
  cost ledger is a headline artifact.
- **Concentration risk.** Nearly every call now goes to one vendor. A Gemini outage or a quota
  change stops the project, where four providers degraded gracefully. Accepted deliberately:
  the cost of that resilience was the four-adapter complexity this ADR exists to remove, and
  `structured_call`'s seam means adding a provider back is one function, not a redesign.
- **`prefixItems` may force a schema change.** `Evidence.timestamp_window` is currently
  `tuple[str, str]`. If the Gemini API rejects it, the field becomes two plain string fields or
  a `list[str]`. This is a downgrade in type precision accepted in exchange for not owning a
  translation layer.

**Expensive to reverse.** Not very, and that is the point. The provider seam in
`sentinel/common/llm.py` — an adapter returns text plus token counts and does nothing else —
means restoring a dropped provider is one new function and one registry entry. What *would* be
expensive is re-running scored suites after a provider change, which is why this decision is
being made at P0.3 rather than discovered at Phase 5.

## Alternatives rejected

**Keep ADR-006 as written (four free providers, paid pair for the final run).** Plausible: it
was already decided, already documented, and genuinely costs $0 in development. It lost because
the work it implies — four adapters and a conformance spike — exists only to characterise
weaknesses in cheap models, which is not a finding worth a portfolio slot, and because the
provider-tier split made dev results unquotable.

**All-paid on OpenAI + Anthropic, no free tier at all.** Genuinely simpler, and the strongest
possible schema story: OpenAI's strict `json_schema` is constrained decoding, so conformance is
guaranteed by construction rather than measured. It lost on the specific requirement that a
free tier exist for day-to-day iteration — neither vendor offers one, so every debugging loop
would be metered from the first keystroke, which is the exact pressure ADR-006 was right to
want to avoid.

**Gemini for both ranker and judge, one provider total.** The simplest possible design, and
tempting. Rejected on SPEC §8.4: a judge from the ranker's own family grades its own output
favourably, and since the headline accuracy number rests on the judge, that bias would
contaminate the project's primary claim. One provider is not available to us; two is the floor.

**Keep Ollama as a local control.** It has a real virtue the others lack — GBNF-constrained
sampling makes malformed JSON *unreachable*, so it is the ideal control for separating "the
model is weak" from "the schema is exotic". Rejected because that control is only valuable if
we are running a comparative conformance study, and this ADR deletes the study. Worth
reconsidering only if schema failures turn out to be a live problem in Phase 4, not before.
