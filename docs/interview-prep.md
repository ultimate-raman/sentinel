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

**Q. You're using Pydantic for structured output. What's the non-obvious part?**

> That the schema isn't validation you run afterwards — it's the grammar the model is forced to decode into. So the question for every constraint is whether it *reaches the provider*, not whether Pydantic enforces it.
>
> Our evidence objects cap `observation` at 400 characters. If that cap only fired on the response, we'd have already paid for the tokens we're rejecting — four investigators fan out in parallel into an additive reducer, so context growth is unbounded by construction and the cap is the only thing forcing summarization. So the tests assert `maxLength: 400` is present in the emitted JSON Schema, not just that a long string raises.
>
> Same reasoning made root-cause class a closed 13-member enum. As a string, a model inventing a plausible-sounding class gives you a confident, unfalsifiable wrong answer. As an enum it's a parse error you can count — the hallucination rate falls out of the conformance run for free.

**If they push on Literal vs Enum.**
They don't serialize the same. A `Literal` inlines as `enum` in the property; a Python `StrEnum` emits a `$ref` into `$defs`. `$ref` resolution is the thinner, more variable path across providers. So we used `Literal` for the small fixed sets with no behaviour attached, and kept the enum only where the vocabulary is genuinely shared with the fault catalog and the scorer — and if one schema fails conformance on a weaker provider, that's the first thing we'd look at.

**The mistake worth telling them about.**

> I put a note to the next engineer in a model's docstring — where the fields came from, which spec section. Then I actually printed the schema, and there it was as the `description`. Pydantic promotes docstrings into the emitted schema, so that note was 38% of that schema's payload, billed on every call, being read by the model as documentation. And it was the one schema our provider-routing decision was gated on, so it would have quietly skewed the number we were about to make a decision from.
>
> Rule now: docstrings are model-facing, `#` comments are agent-facing, and a test fails the build if a description exceeds 120 characters or mentions a spec section. The broader lesson is that green tests told me the schema was *correct*; only printing it told me what was *in* it.

**If they ask "does the schema actually stop the model, or just ask nicely?"**

> Neither, cleanly — and that gap is worth knowing rather than glossing over. Providers only
> hard-enforce a subset of JSON Schema keywords. `maxLength: 400` in the schema is more like a
> sign on the door than a wall: it tells the model the rule and shapes its output, but it's
> Pydantic's own check on the response that actually guarantees the cap holds. So the honest
> claim is "advisory going in, enforced coming back" — and measuring exactly where each
> provider's advisory-vs-enforced line sits is a chunk of what the Phase 0 conformance spike is
> for, instead of just assuming the schema is a contract.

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
> One exception: the adapter decides whether the API *refused the schema*, and raises a typed error if so. That's the one failure that must never retry, and recognising it means reading a 400 in that vendor's error format — Google's and Groq's look nothing alike. The rule is that the adapter owns every question whose answer is vendor-specific and nothing whose answer isn't. "Did this endpoint refuse my schema?" is one. "Should I retry?" and "what did that cost?" aren't.
>
> The reason the discipline matters isn't tidiness, it's measurement. I run a conformance spike on how well a model holds a schema. If each adapter had its own retry rule and its own parse logic, the differences in the results table would partly be *my* inconsistencies rather than the model's. Keeping the adapters dumb is what makes the number mean something.

**If they ask what's actually different between providers.**

> The honest framing is that there are two separate jobs and people conflate them constantly. Pydantic is my *type* — it defines the shape and validates what comes back. It does not constrain the model at all. Forcing the model to emit that shape is the provider's job, and that's a spectrum.
>
> Weakest is prompting — "reply in JSON", no guarantee. Then JSON mode, which guarantees valid JSON *syntax* but not your shape; an empty object satisfies it completely. Then Gemini's `responseSchema`, which is a restricted dialect — strong adherence, smaller language. Then OpenAI's strict mode, which compiles the schema to a grammar and masks illegal tokens during decoding. Then local runtimes with GBNF, where malformed JSON is unreachable rather than just unlikely.
>
> Pydantic is the type; the strict-mode grammar is the muzzle. You want both, and you should never assume one is doing the other's job.

**The part most people get wrong, including me at first.**

> That "physically can't emit junk" applies to *shape*, not to every constraint. Even under constrained decoding only a subset of JSON Schema gets compiled into the grammar. My evidence objects cap `observation` at 400 characters — that cap is not in anyone's muzzle. It's advisory going in, and Pydantic's check on the way back is what actually makes it true.
>
> So for every constraint I write, I need to know which of the two it is: enforced during decoding, or advisory-then-validated. Types, required keys and enum members are the first kind. Lengths, ranges and item counts are the second.

---

## Pydantic can't do it alone — it has no way to send the flag

**Q. You're using Pydantic for structured outputs. Walk me through how that actually works.**

> The thing worth saying first is that Pydantic does two jobs and neither one is the enforcement. It generates a JSON Schema from my class, and it validates whatever comes back. That's it. **It has no network layer — it never sees the API call.**
>
> The enforcement is a flag on the request. OpenAI wants `response_format` with `strict: true`; Gemini wants `response_schema` plus a JSON mime type. Different vendors, different key names, different dialects of schema accepted. Pydantic doesn't know any of that and can't set any of it.
>
> So there's always a third thing in the middle, whether you notice it or not: the vendor's own SDK, or a common wrapper like Pydantic AI or LangChain, or code you wrote yourself. Something has to take `model_json_schema()`, put it in the right field of the right request, and turn the muzzle on.

**The failure mode this explains — worth having ready.**

> If nobody sets that flag, you're in "prompt and hope" mode. You asked for JSON in the system prompt, the model sampled freely, and Pydantic tells you *afterwards* that it failed. You've already paid for the tokens.
>
> That's actually the tell I'd look for in a codebase. Regular `ValidationError`s on model output in production usually don't mean the model is bad — they mean nobody ever turned on the constrained decoding, and Pydantic is being used as a smoke alarm instead of a fireproof door.

**If they ask which of the three you picked.**

> The vendor SDKs directly, with a thin adapter per provider. Not a wrapper framework.
>
> The reason is specific rather than ideological: my adapters have exactly one job — call the API, hand back raw text and the provider's token counts. Parse, retry and cost-ledger all sit above them, written once. Wrapper frameworks tend to own the retry loop, and the retry *is* my measurement — the decision gate I'm designing against reads "below 95% **after one retry**", so first-attempt and retry-recovered rates have to be reported separately, by code I can instrument. A framework that transparently retries also emits calls my cost ledger never sees, which silently understates spend.
>
> So the rule I landed on is: build what you must measure, buy nothing that hides a number. For anything I'm *not* measuring, I'd reach for the wrapper without hesitation.

**If they ask you to walk the whole path end to end.** — the one-class-two-uses story

> I write the shape once as a Pydantic class. That's just a Python type at that point; nothing has called a model.
>
> Then `model_json_schema()` turns it into a dict — properties, types, required fields. That dict goes out on the request, in whatever field the vendor wants, with the strict flag set. That step is the muzzle; skip it and the model samples freely.
>
> The adapter hands me back raw text and the provider's token counts. It doesn't parse and it doesn't retry — the only other thing it can do is raise, if the API refused the schema outright rather than answering.
>
> Then `model_validate_json()` on that same class checks the reply. **Same class at both ends** — one blueprint, used to build the request and again to check the answer. If I ever had two schemas there, that's a copy-paste bug waiting to drift.
>
> And retry sits above the adapter, not inside it, so "worked first try", "worked after one retry", and "what it cost" stay three separate numbers.

**If they ask where the validation code is.** — the answer is that there isn't any, and that's the point

> There's no second checker. `model_validate_json()` *is* the validation. I never write "is `name` a string, is `age` an int" — the class already declared that, and the declaration is the check.
>
> One call does three things: parses the JSON, checks types and required fields against the class, and either returns the object or raises `ValidationError`.
>
> That's why the class pays for itself twice. The same few lines that describe the shape *to the model* are what enforce it *on the way back*. If I found an `if` block below the call re-checking those same rules by hand, I'd delete it — that's the same rule stated twice, and the two copies are free to drift.

**The analogy, if they want it plainer.**

> You draw a form. The adapter mails it and says "fill in *this*, nothing else." The model writes on the form. You check the handwriting against the same form. If it's unreadable you mail it once more — and you note that you paid twice.

**If they ask what actually goes on the request.** — knowing the field names is the tell that you've done it

> OpenAI takes `response_format` with `type: json_schema` and `strict: true`, schema nested inside. Gemini takes `response_schema` — **plus** `response_mime_type` set to `application/json`, and that second field is the one people miss; schema alone is a silent no-op. Anthropic does it through forced tool use — your schema becomes a tool's `input_schema` and you force that tool.
>
> Three vendors, three field names, three accepted dialects. That's the whole reason the middle layer exists.

**The trap in that step, and it's the one I'm about to hit.**

> `model_json_schema()` gives you a dict the API *may* understand, not one it definitely does. Pydantic emits JSON Schema 2020-12 — `$defs` and `$ref`, `prefixItems`, `anyOf` for nullables — and every vendor accepts some subset of that.
>
> OpenAI's strict mode has hard entry requirements too: every object needs `additionalProperties: false`, and every property has to be listed in `required`. So an optional field isn't optional — it's required-and-nullable. That's a real constraint on how you write the class, not a detail.
>
> My evidence schema has a `tuple[str, str]` field, which Pydantic renders as `prefixItems`. That's the least portable keyword I send, and I expect it to be the thing that breaks first.

**A triage rule I'd actually use on a real bug.**

> If you get a `ValidationError` on model output, ask which kind. With the muzzle on, the only errors you should *ever* see are advisory-constraint violations — a string longer than `maxLength`, a list shorter than `minItems` — because those aren't compiled into the grammar.
>
> So a **shape** error with the flag set — missing key, wrong type, invented field — doesn't mean the model is bad. It means the flag isn't reaching the request. Wrong field name, wrong SDK method, schema rejected and silently ignored. Check the wire before you blame the model.

**If they ask what writing your own adapter actually gains you.** — the trap in this one is answering "more control"

> Not enforcement, which is the thing people assume. The muzzle is identical either way — a wrapper sets the same flag on the same request and gets the same constrained decoding from the provider. Nobody gets a better guarantee by hand-rolling.
>
> What it gains is visibility. Three things stop being someone else's internals: the retry count, the separation between "the API rejected my schema" and "the model returned garbage", and whether every call reaches my cost ledger. And it costs me a code path per vendor, where their field names and schema dialects are now my bug to get wrong.
>
> It's only worth that because this project's deliverable *is* the measurements. If I were shipping a feature, I'd use the wrapper and not think about it twice. Knowing where that line sits is the part I'd want to be judged on — not which side I landed on.

**If they push on LangChain specifically.**

> It can do this, but adopting LangChain to set one request flag is a lot of dependency for a small job — and this project already uses LangGraph for orchestration, so I'd be pulling it in for the wrong reason. Different tool, different problem. The orchestration case earns its keep; the structured-output case doesn't.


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

> It depends on the provider and output mode. Groq's Llama JSON mode checks JSON syntax,
> not required fields or allowed values: `{}` is valid JSON but lacks the fields of an
> evidence record. Sending the schema in the prompt gives instructions; Pydantic, the
> Python validation library, checks whether the returned data actually satisfies them.

[Groq Llama capabilities](https://console.groq.com/docs/model/llama-3.3-70b-versatile)

**Gemini uses a different request mechanism.**
>
> Gemini takes the schema in one of two fields. `response_schema` is a restricted OpenAPI
> subset; `response_json_schema` takes real JSON Schema, which is what Pydantic emits — so
> tuples, `$ref`, `$defs` and `additionalProperties: false` all go over the wire unmodified.
> Either one needs the JSON mime type set alongside it, or the schema is silently ignored and
> you get prose back with no error.
>
> `maxLength` isn't supported on either. My 400-character cap on observation text isn't
> enforced at sampling time at all — Pydantic re-checks it on the way back, so an over-long
> observation surfaces as a validation failure and a retry, not a truncated string.

**Why that matters for reading the numbers.**

> A validation failure must be interpreted against the output mode. On Groq JSON mode,
> a missing field can occur even when the request flag is correct. On Gemini, an over-long
> observation can expose an unenforced constraint. A parse-success rate alone cannot tell
> which mechanism caused the failure.

[Groq output-mode guarantees and errors](https://console.groq.com/docs/structured-outputs)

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
doesn't prove the invoice total.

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
