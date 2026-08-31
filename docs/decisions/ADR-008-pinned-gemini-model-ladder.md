# ADR-008: Pin the Gemini model ladder to explicit ids, verified by calling

**Status:** accepted — amends ADR-007
**Date:** 2026-08-26
**Step:** P0.3

## Context

ADR-007 put Sentinel's entire main path on Gemini and located cost tiering *inside* one family:
"Flash-Lite → Flash → Pro". It never named model ids. `sentinel/common/prices.py` supplied them
by implication — `gemini-2.5-pro`, `gemini-2.5-flash`, `gemini-2.5-flash-lite` — and SPEC §10's
routing table says only "Gemini Flash-Lite *(pending Phase 0)*".

The first live call of P0.3 was made against `gemini-2.5-flash-lite`. It returned **404
NOT_FOUND**: *"no longer available to new users."* Probing every candidate rung with a real
`Evidence` request rather than reading the model catalogue produced this:

| model | result |
|---|---|
| `gemini-2.5-pro`, `gemini-2.5-flash`, `gemini-2.5-flash-lite` | **404** — this account may never call them |
| `gemini-3.1-pro-preview`, `gemini-pro-latest` | **429** — model exists, free tier has no quota |
| `gemini-3.7-flash`, `gemini-flash-latest` | **503** — transient load, on two probes 20 min apart |
| `gemini-3.6-flash`, `gemini-3.5-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3-flash-preview`, `gemini-flash-lite-latest` | **OK**, schema-clean |

Four facts follow, and each one forces part of the decision.

**Every model id the repo contained was dead.** All three `prices.py` rows 404. Nothing had ever
caught this because a price table is data, and the tests exercise the code around it. A constant
that has never been executed is a guess with good formatting.

**`models.list()` is not a callability check.** `gemini-2.5-flash-lite` appears in the listing
for this key and 404s on use. Listing reports the catalogue; calling reports the account's
entitlement. Any selection made by scanning a listing selects from the wrong set.

**The three failure codes mean three different things and only one is permanent.** 404 is
entitlement, 429 is quota, 503 is load. Collapsing them into "didn't work" would have retired a
family that is merely busy and concluded Pro was unavailable when it is only unpaid.

**The free tier has no Pro quota at all.** Both Pro rungs return 429. This does not overturn
ADR-007 — the dev→final move is still a billing change rather than a vendor change — but it
qualifies it in a way ADR-007 does not say: the top rung cannot be exercised *at all* until
billing is enabled.

Deferring is not free. P0.4 fixes a schema-conformance number, and conformance is measured
per-model. Choosing rungs after P0.4 means re-running it.

## Decision

**Pin three explicit model ids, each verified by a successful schema-constrained call:**

| Rung | Model id | Status |
|---|---|---|
| Flash-Lite | `gemini-3.5-flash-lite` | verified — 220 completion tokens, no thinking, 1.4 s |
| Flash | `gemini-3.6-flash` | verified twice — ~156 candidate + ~951 thinking tokens, 6–10 s |
| Pro | `gemini-3.1-pro-preview` | **designated, unverified** — 429 on the free tier |

**Never the `-latest` aliases.** `gemini-flash-latest`, `gemini-flash-lite-latest` and
`gemini-pro-latest` are excluded even where they currently work.

**A model id enters this repo only after a successful call to it**, never on the strength of a
listing or a documentation page.

## Consequences

**What becomes easy.** P0.4 can run against ids that exist. `ledger.py` resolves a real price
row instead of writing `price_source: UNKNOWN`. Two runs months apart under the same id are
comparable, which is the property the ledger's `run_tier` stamping already exists to protect.

**The Pro rung is a projection until billing is on.** The routing ablation in SPEC §10 measures
all-Pro, all-Flash, tiered, all-Flash-Lite. Three of those four are runnable today; the all-Pro
arm is not. Any tiering result quoted before billing is enabled covers only the bottom two
rungs, and must say so rather than implying a three-rung frontier was measured.

**Sentinel is deliberately not on the newest model.** `gemini-3.7-flash` is the current latest
and is the obvious thing a reviewer will ask about. The answer is that it returned 503 on two
probes twenty minutes apart, and pinning the main path to a model under load makes the pipeline's
availability a function of someone else's capacity planning. Revisit when it serves reliably.

**`gemini-3.1-pro-preview` is a preview model, and preview models are retired faster than
general-availability ones.** The Pro rung is therefore the most likely of the three to break,
and it is also the one least likely to be noticed breaking, because nothing calls it on the free
tier. Re-probe it as the first action when billing is enabled.

**This ADR has a shelf life, and that is the real lesson.** Google retired an entire model family
*inside this project's lifetime* — 2.5 was the obvious choice when ADR-007 was written a day ago
and is uncallable now. Pinned ids are correct and will still go stale. The durable part is not
the table above but the rule beneath it: **verify by calling, on a schedule, and treat a model id
as a measurement rather than a constant.**

**Prices are still placeholders.** The rate rows carried over to the new ids are the old
unverified numbers, still flagged `TO BE VERIFIED at P0.5`. Repointing the keys fixes *which
model* is priced, not *whether the price is right*. No cost figure may be published until P0.5.

**Expensive to reverse after P0.4.** Conformance and cost numbers are per-model, so changing a
rung later invalidates them. That is the cost this ADR is buying down by being written now.

## Alternatives rejected

**The `-latest` aliases** (`gemini-flash-latest`, `gemini-pro-latest`). Genuinely attractive:
they never go stale, and they would have made the 2.5 retirement a non-event. They lose on
measurement integrity. The ledger records the string we send, not the model that served the
request, so two runs under `gemini-flash-latest` log an identical label and are silently
incomparable — exactly the failure `run_tier` stamping exists to prevent, reintroduced through a
different door. There is also direct evidence the aliases move: `gemini-flash-latest` and
`gemini-3.7-flash` returned the same 503 in the same second, which is what an alias resolving to
that model looks like from outside. An unfalsifiable dataset is worse than a stale one.

**`gemini-3.7-flash` as the Flash rung.** The newest model, and the one a reviewer would expect.
Rejected on availability, not merit: 503 on both probes. It is the first candidate for promotion
once it stabilises, and promoting it costs a P0.4 re-run.

**`gemini-3.5-flash` instead of `gemini-3.6-flash`.** Both verified and both fine. 3.6 chosen as
the newer of two equally working options; there is no measured difference between them here, and
this is not a decision worth defending harder than that.

**Dropping the Pro rung and shipping a two-rung ladder.** Honest about what the free tier can do,
and it would remove a rung that is currently untestable. Rejected because the routing ablation's
headline claim in SPEC §10 is a *cost/accuracy frontier*, and a frontier measured only across
cheap models cannot show the trade-off the section exists to demonstrate. Naming the rung and
marking it unexercised keeps the gap visible; deleting it would hide the gap by narrowing the
question.

**Moving the main path off Gemini after a family retirement.** Briefly tempting on the 404. It
would be an overreaction to a vendor-neutral fact: model families are retired everywhere, and
ADR-007's reasoning for Gemini — one API with free and paid tiers, real JSON Schema support —
is untouched by 2.5 going away. Switching would pay ADR-007's full cost again to solve a problem
that would follow us.

**Waiting for `gemini-3.7-flash` to stabilise before choosing.** This is the do-nothing option
and it is the one that fails worst: it blocks P0.4 on another company's load, with no date, while
the ladder stays pointed at ids that 404.
