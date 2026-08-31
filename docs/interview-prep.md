# Interview prep notes

Prepare for an interview about the completed project. Explain the mechanism, the design
choice, and its trade-off; leave implementation progress in STATUS and the handoff.
Keep answers short, but include enough detail to answer "how?" and "why?" without memorising
slogans. Writing rules: AGENTS.md §0, "Interview prep is for the completed project."

---

## Two agents, one out of quota

**Q. You built this across two AI coding tools. How do they not fight?**

> We don't sync the agents. We sync the repo. Chat dies; the next CLI starts cold.
>
> One rules file — `AGENTS.md`. Codex loads it at session start. Claude Code loads `CLAUDE.md`, a generated wrapper that imports `AGENTS.md`; a Git hook fails the commit if that wrapper drifts. Which step you're on comes from git, not a checklist. Where you stopped inside the step is a handoff file. `make checkpoint` fails until that file has step, files, verify command, and next action. If the session is already dead, you type those lines yourself.
>
> Limit hits: fill the handoff, commit, open the other tool on the same branch. Three Make commands — `status`, `checkpoint`, `verify`. `status` is where you are; `checkpoint` writes the cursor; `verify` runs tests and the drift checks.

**If they poke at the limits.**
Uncommitted work and `--no-verify` can still lie. `make status` warns on a dirty tree and when the handoff was written against an older commit than HEAD — it doesn't block, it tells you the cursor may be stale. That's why the last prompt before a limit is `checkpoint`, not more code.

**If they ask what these pieces are.**

- `AGENTS.md` — rules file. Codex loads it at session start.
- `CLAUDE.md` — wrapper that imports `AGENTS.md`. Claude Code loads it at session start.
- Handoff — markdown file. Mid-step cursor. Agents read it because the rules say start with `make status`, which prints the open block — or because you point them at the file.
- `make status` / `checkpoint` / `verify` — Make targets: named recipes in the repo `Makefile`. Any terminal can run them.
- `pre-commit` / `commit-msg` — Git hooks. Git runs them on commit.

**If they ask about skills or MCP.**
One implementation, two nameplates. Shared enforcement lives in Git hooks and Make.

**If they ask how Claude sees `AGENTS.md`.**
Primary docs: Claude Code loads `CLAUDE.md`. Ours imports `AGENTS.md`. Don't trust blog summaries of what each CLI loads.

**If they say prove it.** (don't lead with this)
`AGENTS.md`; generator + commit-msg + progress + checkpoint scripts; drift hook validated by corrupting `CLAUDE.md`; staleness check that caught a handoff three commits behind HEAD on first run.

---

## The schema is the prompt

For provider enforcement and local validation, see
[Are your schema constraints actually enforced?](#are-your-schema-constraints-actually-enforced).
The details below concern what the schema sends to the model.

**If they push on Literal vs Enum.**
They don't serialize the same. A `Literal` inlines as `enum` in the property; a Python `StrEnum` emits a `$ref` into `$defs`. `$ref` resolution is the thinner, more variable path across providers. So we used `Literal` for the small fixed sets with no behaviour attached, and kept the enum only where the vocabulary is genuinely shared with the fault catalog and the scorer — and if one schema fails conformance on a weaker provider, that's the first thing we'd look at.

**The mistake worth telling them about.**

> I put a note to the next engineer in a model's docstring — where the fields came from, which spec section. Then I actually printed the schema, and there it was as the `description`. Pydantic promotes docstrings into the emitted schema, so that note was 38% of that schema's payload, billed on every call, being read by the model as documentation. And it was the one schema our provider-routing decision was gated on, so it would have quietly skewed the number we were about to make a decision from.
>
> Rule now: docstrings are model-facing, `#` comments are agent-facing, and a test fails the build if a description exceeds 120 characters or mentions a spec section. The broader lesson is that green tests told me the schema was *correct*; only printing it told me what was *in* it.

---

## Pydantic or dataclass — why both, one step apart

**Q. You use Pydantic everywhere for the model outputs, then plain dataclasses right next to them. Why not pick one?**

> Because they answer different questions. Pydantic is for data that came from *outside* and might be wrong — the provider's JSON blob is the obvious case. A dataclass is for data my own code just produced and I only need a clean container for.
>
> They end up one step apart in the same flow. Pydantic parses the model's response into a `TriageResult` — that's the untrusted half. Then a frozen dataclass wraps that parsed object together with things only we know: token counts, how many attempts it took, which provider served it. Running validation on the second half would be paying a cost on data that can't be invalid.

**If they ask why the dataclass is frozen.**

> Because it's evidence, not a working value. It's closer to a receipt or a log line than to a variable — it records what happened on one call. If some later code can still assign to `attempts`, the record stops being true, and every conformance number computed from it inherits the drift. Freezing makes that a `FrozenInstanceError` at the point of the bug instead of a wrong number three steps downstream.

**If they push: "how do you count retries on an immutable object?"** — this is the good follow-up

> You don't, and that confusion is worth walking through because it's where the design actually is. The instinct is to build the result and tick `attempts` from 1 to 2 as the retry happens, which frozen forbids. But retries are *process*, and the frozen object is the *snapshot taken after the process ends*. So the retry loop runs in ordinary local variables, and the object gets constructed once, at the end, with the final numbers. Mutable while working, immutable once recorded — that separation is the reason to freeze it, not an obstacle to it.

**If they ask about the small choices.**

> `attempts` is an int, not a `retried` boolean, because the decision gate I'm measuring against is a *rate* — success on first try versus success after a retry — and a boolean can't produce a rate. And `parsed_first_try` is a property computed from `attempts == 1` rather than a stored field, because a derived fact stored twice is just two things that can disagree.

---

## The seam — what a provider adapter is allowed to do

**Q. You talk to more than one LLM provider. How do you keep that from becoming two codebases?**

> By being strict about the seam. An adapter has one job: talk to its provider, return raw text and the provider's token counts. It doesn't parse, validate, retry, or write to the cost ledger — all of that is provider-independent, so it's written once, above the adapters.
>
> Provider error formats also belong in the adapter. For example, Groq can return HTTP 400
> after generating invalid JSON, so we preserve that error rather than mislabel it as a
> rejected schema. The shared caller should not need to interpret each vendor's error format.
>
> The reason the discipline matters isn't tidiness, it's measurement. I run a conformance spike on how well a model holds a schema. If each adapter had its own retry rule and its own parse logic, the differences in the results table would partly be *my* inconsistencies rather than the model's. Keeping the adapters dumb is what makes the number mean something.

The Groq/Gemini difference is covered in
[Are your schema constraints actually enforced?](#are-your-schema-constraints-actually-enforced).

---

## How does Pydantic fit into a model call?

**Q. You're using Pydantic for structured outputs. Walk me through how that actually works.**

> Pydantic is the Python library that defines our data rules and checks incoming data.
> We write those rules once as a class. `model_json_schema()` turns them into a description
> the provider can receive; `model_validate_json()` checks the returned text against the
> same class and either produces a usable object or reports a validation error.
>
> The adapter, our function for talking to one provider, sends the request and returns raw
> text and token counts. Pydantic does not send the request or select the provider's output
> mode. Keeping the same class at both ends avoids maintaining two copies of the rules.

For what each provider enforces, see
[Are your schema constraints actually enforced?](#are-your-schema-constraints-actually-enforced).

**Why use the provider libraries directly?**

> A convenience library can combine sending, validation and retries into one call. We keep
> those steps separate so our code can count each attempt and its reported token usage.
> This lets us distinguish an answer that worked first time from one corrected after feedback.
> The trade-off is maintaining the request settings and error handling for each provider.
> It does not make the provider enforce stricter rules; the same request settings give the
> same enforcement regardless of which library sends them.

**When diagnosing a rejected answer.**

> Check the actual validation error and the output mode sent in the request. A missing
> field is possible in Groq JSON mode even when configured correctly. A validation failure
> alone does not establish whether the cause is the request configuration or the model's answer.

---

## The design I reversed, and why that was the right call

**Q. Tell me about a decision you got wrong on this project.**

> I had an ADR — written, reasoned, accepted — that ran development across four free providers and moved to two paid ones for the final scored run. It was internally coherent. The whole point was to build the thing for $0.
>
> Then I started writing the provider layer and noticed what it actually committed me to: four adapters, four different schema-enforcement mechanisms, and a conformance spike whose entire output would be a table showing which cheap models mangle my schemas. And that's not a finding. That's a well-known property of cheap models. I was about to spend a meaningful chunk of the project characterising it, to avoid spending about fifteen dollars.

**The part I'd actually want them to hear.**

> Two things had gotten conflated. I'd justified multi-provider partly on cost tiering — cheap model for triage, capable one for ranking. But tiering doesn't need multiple providers at all; Flash-Lite to Flash to Pro inside one family does it, and the routing ablation works exactly the same.
>
> Once I stripped that out, exactly one requirement was left that genuinely forces a second provider: the judge can't share a model family with the ranker, or it grades its own output favourably. That's methodology, not cost. So the answer is two providers — and the number is set by the thing that makes the accuracy number credible, not by a spending preference.
>
> And the free-versus-paid thing never needed different vendors in the first place. Both APIs I use have a free and a paid tier on the same endpoint. Switching is a billing change, not a code change.

**If they ask how you handled the reversal in the repo.**

> Superseded the old ADR rather than editing it — status flipped, a note at the top explaining what replaced it, and the original reasoning left completely intact. The reasoning is the useful part: it records that I optimised for avoiding fifteen dollars and paid for it in complexity across four providers. Rewriting it to look correct would have deleted the only interesting thing in it.

**If they ask what you'd do about a schema a provider rejects.**

> Change the schema. Once. That's the thing I'd been getting wrong — I was asking "which provider handles my schemas best," which is a comparison-shopping question that only has an answer if you build an apparatus to answer it. The real question is "do my schemas work on the API I picked." If Gemini won't accept `prefixItems`, the field stops being a tuple and the matter is closed forever.
>
> The alternative — a per-provider schema translation layer — is actively worse than doing nothing, because then the conformance spike is measuring my translation layer instead of the providers, and the routing decision rests on a number about my own code.

**Three failure modes I keep separate, which is easy to get wrong.**

> The API rejecting the schema, the model returning unparseable text, and valid JSON that fails validation. Collapsing those into "failed" makes the whole measurement useless — the first is a fact about my schema, the third is a fact about the model. And only the last two are worth retrying: resending an identical schema to the same endpoint fails identically, so retrying a schema rejection burns a call and pollutes the retry-to-success rate with attempts that never had a chance.

## Are your schema constraints actually enforced?

> A schema is a set of rules for the answer: which fields it needs, their types, and limits
> such as text length. Some rules can be enforced while the model generates; others need
> checking afterward.
>
> Gemini can enforce required fields, data types, and allowed values while generating the answer.
> Groq's Llama JSON mode only checks JSON formatting: `{}` is valid JSON, but has none of
> the fields we need. Putting those rules in Groq's prompt asks the model to follow them;
> it does not guarantee compliance.
>
> In either case, Pydantic — our Python validation library — checks the returned answer
> against our rules. For example, an observation longer than 400 characters fails validation;
> it is not silently shortened. Provider checks reduce mistakes; local validation decides
> whether the answer is acceptable to our code.

[Groq JSON mode](https://console.groq.com/docs/structured-outputs) ·
[Gemini supported rules and validation](https://ai.google.dev/gemini-api/docs/generate-content/structured-output)

## How do you calculate model cost, and what can that calculation miss?

> Providers bill tokens: the units a model processes and generates. I use the usage counts
> returned by the provider and the model's separate input and output prices. With rates per
> million tokens, cost is `(input_tokens × input_rate + output_tokens × output_rate) / 1,000,000`.
>
> Counting only the visible answer misses internal reasoning. Gemini reports that separately,
> but charges for it as output, so the output count includes both the answer and the reasoning.
> Rejecting an answer during validation doesn't undo that usage; generating a replacement
> can add another charge.

[Gemini billing details](https://ai.google.dev/gemini-api/docs/thinking#pricing)

**What would establish accuracy?** Check that the counts cover the billable token categories,
the rates match the model and billing tier, and recorded totals reconcile with provider usage.
A timeout can leave usage unknown even if generation occurred; a local cost estimate alone
doesn't prove the invoice total. Missing counts are not evidence of zero usage. A total
excluding unmeasured calls is only a known subtotal, so it cannot establish that all spending
stayed within the budget.

## Why control retries instead of leaving them to the provider library?

> A retry sends another request after a failure. One call to Groq's Python library can send
> up to three requests: the original plus two automatic retries for certain network or server
> errors. Code counting library calls would see one call, not those individual attempts.
> Setting `max_retries=0` makes the first failure reach our code instead. It removes automatic
> recovery from temporary failures, but makes the retry decision explicit.

[Groq retry behaviour](https://github.com/groq/groq-python#retries)

**The failure determines whether a retry can help.** Sentinel's policy distinguishes:

| Failure | Response | Why |
|---|---|---|
| Network or service failure, such as a timeout | Propagate the error; no automatic Groq resend | This is a delivery/service problem, not evidence that the model produced an invalid answer. |
| An answer arrives but cannot be read as JSON or fails the required data rules | Send the validation error back with the request, once | The model gets specific feedback to correct its answer; both attempts matter for cost and success rate. |
| The provider refuses the schema, the description of the required data shape | Fail without retrying the same schema | Another generation attempt cannot fix a request format the provider will not accept. |

## Why pin a model ID instead of using `-latest`?

> `-latest` is an alias: the provider can redirect that name to a newer model without changing
> our code. If accuracy improves after a prompt change, but the alias also moved, we cannot
> attribute the improvement to the prompt alone.
>
> A specific model ID makes upgrades an explicit experiment change. The trade-off is that we
> must choose upgrades and handle retirements ourselves. Pinning reduces one source of change;
> it doesn't guarantee identical answers or make a preview model immutable.

[Gemini model naming](https://ai.google.dev/gemini-api/docs/models#model-version-name-patterns)
