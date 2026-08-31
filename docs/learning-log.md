# Learning log

Three sentences per step: what I learned, what surprised me, what I would be
asked about it. Appended at session end, never reconstructed later.

## P0.3 — Groq client setup — 2026-08-31

### Missing usage in the ledger — 2026-09-01

**Learned.** Recording a failed attempt does not establish its cost: if the provider supplies no token counts, the usage is unknown rather than zero.
**Surprised.** A local regression test found that the ledger writes `(0, 0, 0.0)` for input tokens, output tokens and cost after an error with no usage; the earlier failure test supplied counts before raising and therefore missed this case.
**Would be asked.** How do you distinguish measured zero usage from missing information, and what can a total excluding unmeasured calls establish about the budget?

### Note clarity and consolidation — 2026-09-01

**Learned.** A clear explanation names the actual rules — required fields, data types and allowed values — and separates provider checks from local validation.
**Surprised.** Shortening the answer to "supported schema rules" removed needed information, while older overlapping answers still contradicted the correction.
**Would be asked.** Why can an answer be valid JSON and still fail our checks?

### Groq completion unit — 2026-08-31

**Learned.** Groq's Llama JSON object mode checks JSON syntax, while the unchanged Pydantic schema in the system message only instructs the model about fields; the shared caller must validate the answer ([model capabilities](https://console.groq.com/docs/model/llama-3.3-70b-versatile)).
**Surprised.** Groq can report HTTP 400 after generating invalid JSON, so copying Gemini's coarse status-based schema-rejection rule would misclassify a generation failure ([output-mode documentation](https://console.groq.com/docs/structured-outputs)).
**Would be asked.** How do you distinguish a rejected request from a failed generated answer without treating missing token usage as zero cost?

### Interview-note revision — 2026-08-31

**Learned.** Interview answers need a mechanism and a trade-off; implementation progress belongs in the status and handoff files.
**Surprised.** The alias answer treated matching server errors as proof of model identity, a conclusion the observation cannot establish.
**Would be asked.** Explain why a failed network request, an invalid model answer, and a rejected schema call for different retry decisions.

### Client-unit lesson

**Learned.** `_groq_client()` creates a client only when called and caches it for connection reuse, with the trade-off that credential changes require refreshing settings and clearing the client cache.
**Surprised.** Groq's installed SDK defaults to two retries for certain transport failures, so `max_retries=0` is necessary to prevent hidden resends beneath Sentinel's own retry and accounting layer ([SDK documentation](https://github.com/groq/groq-python#retries)).
**Would be asked.** Why distinguish a transport retry, which resends after a network or service failure, from our planned parse retry, which requests a corrected answer after returned text fails validation?

---

## F0 · Close the environment gaps — 2026-08-24

**Learned.** kind is a Kubernetes *distribution packaged as a container image* —
the control plane and kubelet run inside a Docker container, which is why it
produces genuine OOMKills and CFS throttling that Docker Compose cannot; Helm is
two things wearing one name, a templating engine and a release manager holding
versioned state in-cluster; uv is a resolver plus venv manager that collapses
pip, venv, and poetry into one binary with a real lockfile.

**Surprised.** winget reported JDK 21, kind, Helm, and uv as "already installed"
while `command -v` found none of them — winget writes into the persisted user
PATH, but a shell started before the install keeps its inherited copy. The second
surprise was subtler: putting those directories on a POSIX `PATH` verbatim did
nothing, because a raw Windows path entry splits on its own drive-letter colon.
`cygpath -u` is not optional on this platform.

**Would be asked.** "Why not WSL2?" — and the honest answer is not that WSL2 is
worse. It is that this build is agent-assisted, so the operation performed most
often is a file edit, and routing every one of those through the WSL network
bridge costs more than the tooling fidelity gains. ADR-002 records it.

---

## F1 · Repository skeleton — 2026-08-24

**Learned.** The layout separates platform / faults / mcp / agent / eval because
each has to be testable without the others existing — which is precisely what
makes the phases orderable. If the eval harness could not run against a null
agent, Phase 2.5 would be impossible and the harness would slide back to Phase 5.

**Surprised.** A top-level `platform/` directory shadows a stdlib module name.
It turns out to be safe: `platform/` has no `__init__.py`, so it is only a
namespace-package portion, and regular modules always beat namespace portions in
the import system's resolution order.

**Would be asked.** "Why is `eval/results/` gitignored?" — because run records
are reproducible output, not source. Summaries get promoted into `docs/results/`
by hand; committing the raw trees would put megabytes of JSON in every clone and
tempt someone to edit a result after the fact.

---

## F2 · Python project — 2026-08-24

**Learned.** PEP 735 dependency groups are not extras: extras are published
metadata for consumers of a distribution, groups are development-time sets that
never ship. That matters here because Sentinel is not a distribution at all —
`package = false` — so extras would have been the wrong tool outright.

**Surprised.** How fast the resolve is, and that uv will fetch and manage the
3.12 interpreter itself rather than requiring a pre-existing one.

**Would be asked.** "Why does the split matter?" — the eval path must never need
torch. A harness run should not drag a CUDA wheel behind it, and the ML group is
Phase 5.5a and 6 only. The group boundary is the mechanism that keeps that true
instead of merely intended.

---

## F3 · The Makefile as an interface contract — 2026-08-24

**Learned.** Declaring the whole command surface before implementing any of it
forces the mental model into the open: writing `make baseline-verify` as a stub
in week one means the versioned-baseline design question gets asked in week one,
not in week four when a z-score silently lies.

**Surprised.** ezwinports `make` on Windows resolves `/usr/bin/sh` correctly when
invoked from Git Bash — I expected to have to fight it into using bash, and
tested for that before writing forty targets. It was a two-minute probe that
saved rewriting them.

**Would be asked.** "Isn't a Makefile full of NOT IMPLEMENTED just noise?" — no,
it is a contract and a to-do list that cannot drift, because each stub names the
step that fills it in. Adding targets ad hoc as phases land is how projects end
up with three overlapping scripts that do almost the same thing.

---

## F4 · Secrets and config — 2026-08-24

**Learned.** pydantic-settings resolves from init kwargs, then environment, then
`.env`, then defaults; `SecretStr` renders as `**********` in `repr`, `str`, and
`model_dump`, and reading the real value requires an explicit
`.get_secret_value()` — which makes every legitimate read greppable.

**Surprised.** How many distinct escape routes a key has. The test file ended up
covering four — f-string, `model_dump`, `model_dump_json`, `json.dumps` — and
each one is a real line somebody writes without thinking.

**Would be asked.** "Why does this matter more here than in a normal service?"
— because Sentinel writes JSON traces of everything the agent does and ships
them to a *judge model*. A key that leaks into a trace leaks into an eval
artifact, and from there into a commit. The blast radius is larger than a log
file.

---

## F5 · Cost and call ledger — 2026-08-24

**Learned.** Provider pricing is quoted per million tokens and split
input/output, with output typically 4–6× input — which means a verbose agent is
punished far harder than a well-fed one, and that shapes prompt design more than
context size does.

**Surprised.** The routing signal showed up immediately in a set of *fake* calls:
the log-investigation node on `gpt-5-mini` was 1.1% of total spend while three
Opus nodes were 67%. That is the entire routing ablation visible before a single
real call, which is the argument for building the ledger first.

**Would be asked.** "Why per-node rather than per-run?" — because a per-run total
cannot answer whether routing helped. Retrofitting node attribution after the
graph exists means re-running every experiment, so `node` has no default value in
the API. The related question is the unknown-model path: an unpriced call records
`usd: null`, never `0`, because a ceiling enforced against a table with a silent
hole is not a ceiling.

---

## F6 · ADR discipline — 2026-08-24

**Learned.** The load-bearing section of an ADR is "alternatives rejected", and it
is load-bearing precisely because it is the one an interviewer probes: "we did
not consider it" is a worse answer than "we considered it and it lost for this
reason."

**Surprised.** Writing ADR-000's non-goals was harder than its goals, and more
useful. Declaring remediation out of scope removes the most impressive-looking
demo, and having to justify that in writing is what makes the decision hold when
Phase 3 gets tempting.

**Would be asked.** "Why is Kubernetes worth the cost over Compose?" — because
half the fault catalog depends on signals Compose does not have: `exitCode 137`
in `lastState.terminated`, CFS quota throttling, eviction events, rollout
revision history. Those are what make the diagnosis non-trivial.

---

## F7 · Tracking documents — 2026-08-24

**Learned.** The tracking documents are a context-reset survival mechanism, and
the one that does the most work is `what-didnt-work.md` — abandoned approaches
are the highest-value, fastest-evaporating information in a long build, and
nobody reconstructs them accurately a week later.

**Surprised.** Generating `PROGRESS.md` from `GRANDPLAN.md` rather than
transcribing it turned a chore into a guarantee: the checkbox list cannot drift
from the ladder, and it produced the real step count (117, not the "~130" the
plan estimated).

**Would be asked.** "How do you keep a seven-week solo project coherent?" — a
STATUS file read at every session start that names the current step, the next
three, and every blocker, plus a rule that a step is done only when its Proof
line has actually executed and the commit exists. Not when the code is written.

---

## F8 · Guardrails on the repo itself — 2026-08-24

**Learned.** pre-commit builds an isolated environment per hook repo, pinned by
`rev`, so hook versions are reproducible independently of the project's own
dependencies. detect-secrets works against a committed baseline, which is what
lets a repo adopt scanning without first cleaning up historical noise.

**Surprised.** Not the hooks — my own test of them. The first version of the
proof piped `git commit` into `tail`, so the `if` read `tail`'s exit status and
cheerfully reported "the commit was ACCEPTED" while the scanner had in fact
blocked it and HEAD had not moved. A test that checks the wrong process's exit
code is worse than no test, and this one would have lied in *both* directions.

**Would be asked.** "Why secret-scan a local project with no public remote?" —
because the agent will later read connection strings and kubeconfigs out of
Kubernetes and write them into evidence traces. `SecretStr` covers the config
path; the scan covers the paths nobody designed, which is where this class of
leak actually happens.

---

## Out of band · Saving the source spec — 2026-08-25

**Learned.** A derived document is lossy in a way that is invisible from inside it. The
grand plan cites `faults/schema.py` because a step builds it, and never cites `app/web/`
because no step touches it until Phase 6 — so a tree reconstructed from those citations
looks complete and silently omits whatever the deriving author had no reason to mention.
Six directories and seven `make` targets were missing, and nothing errored.

**Surprised.** How much better the reconciliation went once it was mechanical. Parsing
§17 out of the spec and diffing the target set against the Makefile took two minutes and
was exact; reading two lists side by side would have been slow and would have missed
something. The same trick now generates `PROGRESS.md` from the ladder and extracts §16
into `interview-defense.md`.

**Would be asked.** "How do you keep derived documents honest?" — generate them, don't
transcribe them, and make the generator the thing under review. Every hand-copied list in
a project is a future divergence with no error message attached.

---

## Out of band · ADR-006, the two-tier provider decision — 2026-08-25

**Learned.** Free LLM tiers are now rate-limited rather than metered, and that changes
which resource a project has to design around. Sizing the suite showed ~430 ranker and
~216 judge calls against a 250–1,000 RPD quota — one to two days of wall-clock, not a
wall. The constraint moved from money to time, and §8.9's resumability requirement,
written for an entirely different reason, already absorbs it.

**Surprised.** The question "will paying for API keys get me hired over someone who
didn't?" was a better engineering question than a budget one. Working through it exposed
a real contradiction in the spec — §0.4 says no paid accounts are required, §2.2 budgets
$30 — that had gone unnoticed while both statements sat two pages apart.

**Would be asked.** "Your numbers are on free models — doesn't that weaken them?" The
absolute top-1 does drop, and that is stated rather than hidden. But the artifacts that
make this project unusual are *differences measured within one configuration* — anchoring
rate, transfer lift, calibration curve, every ablation delta — and those are
model-independent. The paid pair is spent once, on the frozen final suite, purely to
remove the objection from the headline figure.

---

## Out of band · One source of truth for agent instructions — 2026-08-25

**Learned.** `AGENTS.md` is a Linux Foundation-stewarded standard now, read natively by
most agents; Claude Code prefers `CLAUDE.md` and Gemini CLI reads only `GEMINI.md`. The
naive fix — copy the guidance into each — fails in a specific way: whichever file the
*current* tool does not read is the one that goes stale, so the damage is invisible until
a different agent picks the project up.

**Surprised.** The drift being worried about had already happened, in this repo, within a
single session and with a single agent: `AGENTS.md` mandates a learning-log entry per
session, and two sessions had gone by without one. Discipline degraded faster than the
document describing the discipline could notice.

**Would be asked.** "How do you stop documentation drifting?" — remove the opportunity.
Per-tool files are generated pointers with no content, a pre-commit hook fails if one
drifts, and the check was verified by deliberately corrupting `CLAUDE.md` and watching it
fire. That is the third time in this project that the answer to "remember to X" has been
to make X mechanical, after the price-table `UNKNOWN` path and the `run_tier` stamp.

---

## P0.1 · The closed taxonomy — 2026-08-25

**Learned.** SPEC §5.3 gives `root_cause_class` explicitly only for the four families with
held-out variants; the standalone faults (F02, F03, F07–F13) had to be mapped by reading
each fault's one-line description against the 13-member enum. Doing that mapping turned up
a clean result: all 13 classes are earned by exactly one planned fault or family, with
nothing left over — which is itself a check that the taxonomy was sized correctly, encoded
as `test_every_class_is_earned_by_at_least_one_planned_fault`.

**Surprised.** F03 ("OOMKill from unbounded result set") and F04 ("GC death spiral") both
sound like "memory," but only F04 is `memory_pressure` — F03 is `resource_misconfiguration`
because the failure is a limit that never accounted for the legitimate query shape, not
allocation churn from a leak. The enum forces that distinction to be made explicit instead
of left as two faults quietly sharing a class.

**Would be asked.** "How do you know the enum is complete before the fault catalog (Phase
2) exists?" — it isn't provably complete, but P0.1's test hardcodes the *planned* mapping
from SPEC §5.3 and fails if a class goes unused or a fault can't be classified, so the gap
between plan and enum is a red test, not a silent mismatch discovered three phases later.
F14 is deliberately left out of that mapping — forcing its class now would defeat the point
of a generalization test authored after the agent is frozen (§5.7).

---

## P0.2 · The four schemas — 2026-08-25

**Learned.** A Pydantic model at an LLM boundary is not a data-transfer object, it is the
grammar the provider is forced to decode into — so every constraint has to be checked for
whether it *reaches* the emitted JSON Schema, not just whether Pydantic enforces it locally.
`tests/test_schemas.py` asserts `maxLength: 400`, `minimum/maximum` on confidence and
`minItems: 1` on `supporting_evidence` are present in `model_json_schema()` output, because a
cap that only fires after the response arrives has already been paid for in tokens. The P0.2
ladder line about Literal vs Enum is real and now asserted: `Literal` inlines as `enum`,
while a `StrEnum` emits a `$ref` into `$defs` — and `$ref` resolution is the thinner path
across providers, so if only `Hypothesis` fails at P0.4, that is the first thing to suspect.

**Surprised.** Pydantic promotes a class docstring into the schema's `description` field,
which means it is shipped to the provider on every call. The internal derivation note first
written into `TriageResult`'s docstring was **38% of that schema's payload** — paid tokens,
and instructions the model was never meant to read, inside the exact schema §2.4's routing
gate is measured on. Moving agent-facing prose into `#` comments cut that schema from 1036 to
678 bytes. The rule adopted and now test-enforced: **a docstring is model-facing, a `#`
comment is agent-facing.** Also worth knowing: Pydantic v2 dropped v1's "Optional implies a
default", so `raw_ref: str | None` is required-but-nullable — which is the behaviour we want
here anyway, since OpenAI strict mode requires every property to appear in `required`.

**Would be asked.** "Where did `TriageResult`'s fields come from — the spec doesn't define
it?" Answer: the §6.2 topology box is the only place the spec states the node's job, so the
four responsibilities it names became four fields, recorded as a derivation in GRANDPLAN §2.3
rather than quietly invented. The follow-up worth having ready is why there is no `reasoning`
field: a free-text escape hatch would make the §2.4 conformance gate easier to pass and
therefore less informative about the thing it exists to measure.

**One more thing worth being honest about.** Earlier in the P0.2 conversation I said the
`max_length=400` cap "constrains decoding" — making it sound like the provider physically
can't return a longer string. That's an overclaim. Providers only hard-enforce a *subset* of
JSON Schema keywords (OpenAI's strict mode, for instance, doesn't treat `maxLength` as a wall).
So `maxLength: 400` in the emitted schema is really more like a sign on the door: it tells the
model the rule, and strongly nudges it, but **Pydantic's own check on the returned string is
the thing that actually guarantees the cap.** The honest description is "advisory at the
provider, enforced on the way back in" — and that gap between what a schema *asks for* and
what it *guarantees* is exactly the kind of per-provider quirk P0.4 exists to go measure
instead of assume.

**A testing habit worth naming, because we'll reach for constantly from here on:** when your
code's real output is a generated artifact that gets sent somewhere else — a JSON Schema to a
provider, a prompt to a model, a report to a file — **test the artifact, not just the code
that made it.** `test_the_400_char_cap_reaches_the_provider` doesn't check "does a long string
raise" (that's testing Pydantic, which is already tested upstream). It checks that `400`
actually shows up in the dict you're about to ship. A refactor could keep the raise working
and silently stop emitting the number — ordinary tests would stay green while the model quietly
stopped being told the rule.

## P0.3 (in progress) · The provider seam — 2026-08-25

**Learned.** Two ways to model data, and they are not competitors — they answer different
questions. **Pydantic validates untrusted input**: use it when the values came from outside
the process (a model's JSON blob, an API payload, a form) and might be wrong. **A dataclass
packs trusted data**: use it when your own code produced the values and you just want a clean
container. Both appear in the same flow here, one step apart — Pydantic parses the provider's
JSON into a `TriageResult`, then a dataclass holds *that parsed object* alongside facts only
we know: token counts, attempt count, which provider served it. Reaching for Pydantic on the
second half would be paying validation cost on data that cannot be invalid.

`frozen=True` means **write once**, and it is the right default when the object is *evidence*
rather than a working value — a receipt, a log line, a measurement, "what happened on this
call". If later code can still assign to `attempts` or `prompt_tokens`, the record stops being
true, and a conformance table built from records that drifted is worse than no table.

**Surprised.** Frozen and retrying look incompatible until you see where the boundary goes.
The instinct is to construct the result and increment `attempts` 1 → 2 as the retry happens —
which `frozen=True` forbids. The resolution is that **retries are process and the frozen
dataclass is the snapshot taken after the process ends**: do the work in ordinary local
variables, and construct the object *once*, with the final numbers. That distinction —
mutable while working, immutable once recorded — is the whole reason to freeze it, not an
obstacle to it. Two smaller pieces fell out of the same design: `attempts: int` rather than
`retried: bool`, because SPEC §2.4's gate is about *rates* ("success first try" vs "success
after retry") and a boolean cannot produce a rate; and `parsed_first_try` as a `@property`
computed from `attempts == 1` rather than a stored second field, because a derived fact stored
twice is a chance for the two copies to disagree. `slots=True` is the third: it drops the
per-instance `__dict__`, so the objects are smaller *and* a typo'd attribute raises instead of
silently attaching.

**Would be asked.** "Why does `structured_call` return a wrapper instead of the schema you
asked for?" Because the answer alone throws away the measurement at the exact moment it is
observed. §2.4's gate reads "below ~95% **after one retry**", which is only meaningful if
first-attempt and retry-recovered parses stay distinguishable all the way out to the caller.
The related design question is the seam: each layer does one job — the **adapter** talks to
one provider and returns raw text plus token counts, the **shared function** parses, retries
and ledgers, and the **Pydantic model** defines the shape of the answer. If every adapter also
parsed and retried, four adapters would invent four subtly different sets of rules, and any
cross-provider comparison would be measuring our own inconsistency rather than theirs.

**Also settled this session, and then re-settled.** The step opened by fixing the spike's
provider list to the four *free* ones (ADR-006's dev tier) instead of the spec's paid four. An
hour later that was thrown out too, and ADR-007 replaced the whole scheme. The question that
did it was blunt: **why is this project measuring which cheap model mangles our schemas?** That
is not a finding — it is a known property of cheap models — and characterising it was going to
cost four adapters plus a conformance study, all to avoid spending about $15.

Two things had been conflated. **Cost tiering does not require multiple providers**: Flash-Lite
→ Flash → Pro inside one family gives the routing ablation everything it needs. Strip that out
and exactly one requirement survives that genuinely forces a second provider — SPEC §8.4, the
judge must not share a model family with the ranker. So the count is two, set by methodology
rather than by cost. And the free-vs-paid split never needed different *vendors*: Gemini and
Groq each have both tiers on one endpoint, so the switch is billing, not code.

**The lesson worth keeping** is about where the question was aimed. Every earlier iteration
asked "which provider handles our schemas best?" — a comparison-shopping question that only has
an answer if you build the apparatus to answer it. The right question was "**do our schemas work
on the API we chose?**" — and its answer is a ten-minute schema edit, once. If Gemini's
`responseSchema` rejects `prefixItems` (which `Evidence.timestamp_window`'s `tuple[str, str]`
emits), the field changes shape and the matter is closed forever. Building a per-provider
translation layer would have been worse than useless: P0.4 would then have been measuring my
translation layer rather than the providers, and ADR-001's routing decision would have rested
on a number about my own code.

**The concept I had actually been fuzzy on, and went and read up properly.** Two jobs, routinely
conflated: *defining and parsing* a shape is Pydantic's job, in our process; *forcing the model
to emit* that shape is the provider's, at sampling time. **Pydantic does not constrain the
model.** It validates after the fact — a `ValidationError` is the model having already failed
and us having already paid for the tokens. Enforcement is a spectrum: prompt-only (no
guarantee) → JSON mode (valid *syntax*; `{}` passes) → Gemini `responseSchema` (restricted
dialect, strong adherence, smaller language) → OpenAI `strict` (schema compiled to a grammar,
illegal tokens masked during decoding) → local GBNF runtimes (malformed JSON unreachable).
Written up properly in [`structured-outputs.md`](structured-outputs.md).

**The catch that connects it back to P0.2.** "Physically cannot emit junk" is true of *shape*,
not of every constraint — only a subset of JSON Schema gets compiled into any provider's
grammar. So `maxLength: 400` on `Evidence.observation` is advisory going in and enforced by
Pydantic coming back, which is the same fact the P0.2 entry reached from the other direction.
Every constraint we write is one of two kinds, and knowing which is not optional: **enforced
during decoding** (types, required keys, enum members, object structure) or **advisory then
validated** (lengths, ranges, item counts).

**The bit that actually reframed things: Pydantic cannot fasten the muzzle itself.** It has no
network layer — it never sees the API call. Enforcement is switched on by a *flag on the
request*, and that flag has a different name and a different accepted schema dialect at every
vendor. So there is always a third component between the class and the model: the vendor's SDK,
a common wrapper like Pydantic AI or LangChain, or request-building code you wrote. Plain
`generate()` plus a Pydantic parse afterwards is none of those — it is prompt-and-hope with a
`ValidationError` arriving after the tokens are paid for. Good diagnostic to carry: **routine
validation errors on model output usually mean nobody switched the muzzle on, not that the model
is bad.**

**And a decision this forced us to justify rather than assume.** Of the three, we take the
vendor SDKs behind thin adapters, not a wrapper. The reason is specific: wrapper frameworks
typically own the retry loop — the very convenience people adopt them for — and *the retry is
our measurement*. §2.4's gate reads "after one retry", so first-attempt and retry-recovered rates
have to be reported separately; a retry loop inside a dependency puts the number the routing
decision turns on inside code we cannot instrument. The ledger argument has the same shape: a
layer that transparently retries emits calls the ledger never sees, understating spend. The rule
worth keeping: **build what you must measure, buy nothing that hides a number** — and for
anything we are *not* measuring, reach for the wrapper without hesitation.

**One more thing the reversal taught, which is really about tests.** Changing the price table
broke `test_free_tier_is_priced_zero_explicitly_not_by_omission` — it asserted
`gemini-2.5-flash` costs $0, true when Gemini was free-only. The test's *intent* ("$0 must mean
verified free, never nobody-checked") was still exactly right; only the identifier carrying that
meaning had moved to `gemini-free:*`. A test that fails for the right reason during a design
change is doing its job — it marked the precise spot where an assumption had been buried. And
it exposed a new hazard worth its own tripwire: the same model id now has two prices depending
on billing state, which no key can reveal, so mislabelling a paid call as free would silently
report a real bill as $0.

## P0.3 (cont.) · Gemini's two schema fields — 2026-08-26

**The Gemini API takes an output schema in one of two mutually exclusive fields, and they
accept different dialects.**

| | `response_schema` | `response_json_schema` |
|---|---|---|
| Dialect | restricted OpenAPI 3.0 subset | JSON Schema |
| Accepts `model_json_schema()` output | not reliably | yes |
| `prefixItems`, `$ref`, `$defs`, `additionalProperties` | no | yes |

Both require `response_mime_type="application/json"` set alongside. Setting a schema field
without the mime type is a **silent no-op** — the call succeeds and returns unconstrained prose.

Sentinel uses `response_json_schema`. Pydantic emits JSON Schema, so this is the field that
takes it unmodified: `Evidence.timestamp_window` (`prefixItems`), `Hypothesis` (`$ref`/`$defs`
from `RootCauseClass`) and all four schemas' `additionalProperties: false` are supported by
name. **None of P0.2's schemas need changing for Gemini.**

**`maxLength` is not supported on either field.** P0.2's 400-character observation cap is
therefore not enforced at sampling time — it is real only because Pydantic re-checks it on
return, so an over-long observation arrives as **failure mode 3** (valid JSON, failed
validation) and costs a retry. P0.4 should attribute part of its retry rate to that one field
rather than to model quality. This is the general case, not a Gemini defect: constrained
decoding governs shape, not every constraint attached to a field.

**A schema rejection means a schema and an endpoint disagree; it does not say which is wrong.**
Check the field and dialect before concluding the schema needs flattening.

**Amendment to the seam rule stated earlier in this step.** An adapter returns raw text plus
token counts *and* raises `SchemaRejectedError` on an outright refusal. Detecting a refusal
means reading a 400 in that vendor's error format, which differs per vendor. The rule this
gives: **the adapter owns every question whose answer is vendor-specific, and nothing whose
answer is not.** "Did this endpoint refuse my schema?" qualifies; "should I retry?" and "what
did that cost?" do not.

---

## P0.3 — the Gemini adapter, live

**Verified, not assumed.** The first live call round-tripped `Evidence` on
`response_json_schema`, and `timestamp_window` came back as a genuine two-element array —
`prefixItems`, `$ref`/`$defs` and `additionalProperties: false` all accepted by the endpoint.
The previous entry claimed this from documentation. It is now claimed from a response.

**`models.list()` is not a callability check.** `gemini-2.5-flash-lite` appears in the listing
for this key and returns `404 NOT_FOUND` from `generate_content`: *"no longer available to new
users"*. Listing reflects the model catalogue; callability reflects the account's entitlement,
and the two are different questions. Anything that picks a model from a listing is picking from
the wrong set.

**A 404 proved the error classification before any 400 did.** The adapter re-raises every
non-400 `ClientError` untouched, so the unavailable-model error surfaced as itself rather than
as `SchemaRejectedError`. That is the more valuable half of the classification to get right: a
wrong "your schema is fine" sends nobody anywhere, but a wrong "your schema was rejected" sends
a reader into `agent/schemas.py` to hunt a bug that is not there.

**Reasoning tokens are billed as output and reported outside `candidates_token_count`.** On the
thinking models Google returns them in `thoughts_token_count` instead. Summing only the
candidates field under-reports cost by the whole thinking budget — silently, and by the largest
margin on exactly the hard incidents where the model thinks longest. The adapter adds the two.

**The thinking-token split, measured (2026-08-26).** One identical `Evidence` call, same prompt:

| model | prompt | candidates | thoughts | total | latency |
|---|---|---|---|---|---|
| `gemini-3.5-flash` | 44 | 151 | **1398** | 1593 | 6.5 s |
| `gemini-3.5-flash-lite` | 44 | 220 | 0 | 264 | 1.4 s |

Reasoning is **90% of Flash's billed output**, and Flash-Lite does not think at all. Reading
`candidates_token_count` alone would have logged 151 tokens for a call that cost 1549 — and
because the cheap model reports zero thoughts, every development run would have confirmed the
wrong implementation. **A metric that is right on the cheap path and wrong on the expensive path
is worse than one that is wrong everywhere**, because nothing ever contradicts it.

The same table is also the routing argument Phase 4 is built on, arriving earlier than expected:
between two rungs of one family, a trivial call differs 6x in billed output and 4.6x in latency.

**Free-tier entitlement is per-model, and three different failures say three different things.**
Probing every candidate rung: `404` = the account may never call this model (all of
`gemini-2.5-*`, despite appearing in `models.list()`); `429` = the model exists but this tier has
no quota (both Pro rungs); `503` = transient load (`gemini-3.7-flash`). Only the first is
permanent, and only the second is about billing. Collapsing them into "model didn't work" would
have retired a family that is merely busy.

**`gemini-flash-latest` and `gemini-3.7-flash` returned the same 503 in the same second** — what
an alias resolving to that model looks like from outside. An alias is a moving target the ledger
cannot see: it records the string sent, so two runs months apart both read `gemini-flash-latest`
and are silently incomparable. Same discipline as stamping `run_tier` on every line.

**The test suite caught the model-id change, but could not have caught the model-id *rot*.**
Repointing `prices.py` broke `tests/test_ledger.py`, which hardcoded `gemini-2.5-flash` as a
known-priced model — a good failure, caught in seconds. But that test had been passing happily
for days *while the id was already dead*, because it only ever asserts that a price row resolves,
and a row resolves whether or not the model behind it can be called. The suite verifies internal
consistency between two files that agree with each other and are both wrong.

Nothing in `make verify` can close that gap, because the missing assertion needs the network: the
only way to know an id is live is to call it. Worth adding at P0.4/P0.5 — a check that every id
named in SPEC §10's routing table exists as a `prices.py` key (offline, free) and a periodic live
probe of the three rungs (online, ~3 calls). **The offline half is the cheaper 80%:** it catches
the routing table and the price table drifting apart, which is how two of the three dead ids would
have been noticed without spending anything.
