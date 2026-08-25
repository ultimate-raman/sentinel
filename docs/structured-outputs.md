# Structured outputs — how models are actually made to emit a shape

Reference note, not a log entry. Consulted at P0.3 (the provider seam), P0.4 (the conformance
spike) and P0.6 (routing). Written 2026-08-25.

**The one-liner:** Pydantic is your *type*. Strict / schema / grammar mode is the model's
*muzzle*. Use both; do not confuse them — and remember Pydantic cannot fasten the muzzle itself,
because it never touches the network.

---

## The problem

You want data you can load in code:

```json
{"name": "Raman", "age": 29}
```

Not a paragraph, not fenced markdown, not missing fields. Asking in the prompt is only a
request — the model still samples tokens freely, so it can drift.

## Three different jobs, and conflating them is the classic error

| Job | Where it happens | What does it |
|---|---|---|
| Define the shape, and parse into it | Your Python | Pydantic (or Zod, or a plain dict) |
| **Put the schema in the request, with the vendor's flag set** | The wire | The vendor SDK, a wrapper, or your own code |
| **Force the model to emit that shape** | The provider or runtime | JSON mode, schema flags, grammars |

**Pydantic does not constrain the model.** It validates after the fact. A `ValidationError` is
the model having already failed, and you having already paid for the tokens.

**And Pydantic cannot reach the middle row at all — it has no network layer.** It never sees the
API call. Enforcement is switched on by a *flag on the request*, and the flag has a different
name and a different accepted schema dialect at every vendor. Something else always sets it.

## The enforcement spectrum, weak to strong

1. **Prompt only** — "reply in JSON". No guarantee whatsoever.
2. **JSON mode** — guarantees valid JSON *syntax*. The shape can still be wrong; `{}` is valid
   JSON and satisfies this completely.
3. **Gemini `responseSchema`** — a restricted OpenAPI/JSON-Schema dialect. Strong adherence, but
   a *smaller language* than JSON Schema, so keywords can be rejected or dropped in translation.
4. **OpenAI `strict: true`** — the schema is compiled to a grammar and applied as **constrained
   decoding**: illegal tokens are masked at sampling time.
5. **Local runtimes** (llama.cpp, Outlines, xgrammar) — schema → GBNF grammar. Malformed JSON is
   not unlikely, it is *unreachable*.

From *asks nicely* to *physically cannot emit junk*.

### The caveat that matters, and bites us specifically

**"Physically can't" applies to shape, not to every constraint.** Even at level 4 or 5, only a
*subset* of JSON Schema is compiled into the grammar. `maxLength: 400` on
`Evidence.observation` is not part of any provider's muzzle — it is advisory going in, and
**Pydantic's check on the way back is what actually guarantees it**.

So a constraint has two possible lives, and you must know which one each of yours has:

- **Enforced during decoding** — the model cannot produce a violation (types, required keys,
  enum members, object structure).
- **Advisory in the schema, enforced on parse** — the model is *told* the rule and usually
  respects it, but only your validator makes it true (`maxLength`, `minItems`, numeric ranges,
  format strings).

**This yields a triage rule worth memorising.** With the muzzle on, the only `ValidationError`s
you should *ever* see are advisory-constraint violations — an over-long string, a short list.
So a **shape** error with the flag set (missing key, wrong type, invented field) does not mean
the model is weak; it means **the flag is not reaching the request**. Wrong field name, wrong SDK
method, or a schema the vendor rejected and silently ignored. Check the wire before blaming the
model.

## Pydantic's actual role

```python
class User(BaseModel):
    name: str
    age: int
```

- `User.model_json_schema()` → the schema you *send* to the API
- `User.model_validate_json(...)` → the JSON string *coming back* → a `User`

Same class at both ends. Pydantic is **not** a vendor adapter — it has no idea whether it is
talking to OpenAI or Gemini.

**And `model_validate_json()` *is* the validation.** There is no second checker to write. You
never hand-code "is `name` a string, is `age` an int" — the class already declared that, and the
declaration is the check. One call does three things:

1. **parses** the JSON string
2. **checks** types and required fields against the class
3. **returns** a `User`, or raises `ValidationError`

This is why the class earns its keep twice over: the same twelve lines that describe the shape to
the *model* also enforce it on the way back. Duplicating those rules in an `if` block below the
call is the mistake to avoid — two statements of the same rule, free to drift apart.

**Pydantic ≠ PyTorch.** PyTorch trains neural networks. Pydantic validates data. Likewise
**Pydantic AI ≠ "PyTorch AI"** — Pydantic AI is a thin agent framework from the Pydantic authors,
unrelated to deep-learning tooling. The names invite a confusion that is worth naming once.

## What actually sets the vendor flag

There are only three options, and every project is using one of them whether or not it noticed:

1. **The vendor's own SDK** — OpenAI's `parse()`, Gemini's `response_schema=User`. Sets the flag
   correctly by construction, at the cost of one code path per vendor.
2. **A common wrapper** — Pydantic AI, or LangChain. One interface across vendors; the flag is
   set for you, and so is the retry.
3. **Your own request-building code** — full control, and full responsibility for getting each
   vendor's field name and schema dialect right.

The full path, and the thing to notice is that **one class is used twice** — once to build the
request, once to check the reply. Two schemas in these two places means someone copy-pasted, and
they will drift:

```
  class User(BaseModel)          <- written once; at this point just a Python type
        |
        +--> User.model_json_schema()  ->  {"properties": ..., "required": [...]}
        |            |
        |            v
        |      adapter: SDK call + vendor's schema flag       <- THE MUZZLE IS HERE
        |            |
        |            v
        |      provider generates (constrained, if the flag was set)
        |            |
        |            v
        |      raw text + token counts                        <- already paid for, pass or fail
        |            |
        +--> User.model_validate_json(raw_text)
                     |
                     +-- ok   -> User instance; ledger the call
                     +-- fail -> retry ONCE above the adapter; ledger both attempts
```

The adapter is postage, flags and counters — plus one judgement call: it decides whether the
envelope came back **refused unopened**, and raises `SchemaRejectedError` if so. That single
exception is vendor-specific by nature (a 400 in Google's error shape reads nothing like Groq's),
which is exactly why it belongs to the adapter and not above it. Everything else holds: it does
not parse, does not retry, and never touches the class.

### What actually goes on the request

Three vendors, three field names, three accepted dialects — which is the entire reason a middle
layer exists at all:

| Vendor | How the schema is attached |
|---|---|
| OpenAI | `response_format` → `type: json_schema`, `strict: true`, schema nested inside |
| Gemini | `response_schema` **plus** `response_mime_type: "application/json"` |
| Anthropic | forced tool use — the schema becomes a tool's `input_schema` |

**The Gemini one is a trap:** `response_schema` without the mime type is a silent no-op. Nothing
errors; you simply get unconstrained output and a `ValidationError` later.

### `model_json_schema()` output is not automatically acceptable

It produces a dict the API *may* understand, not one it definitely does. Pydantic emits JSON
Schema 2020-12 — `$defs`/`$ref`, `prefixItems`, `anyOf` for nullables — and each vendor accepts
some subset.

OpenAI's strict mode additionally *requires* `additionalProperties: false` on every object and
**every** property listed in `required`. So an optional field is not optional: it is
required-and-nullable. That shapes how the class is written, which is why
`Evidence.raw_ref` is `str | None` rather than defaulted (see P0.2's notes).

**Sentinel's known exposure:** `Evidence.timestamp_window` is a `tuple[str, str]`, which Pydantic
renders as `prefixItems` — the least portable keyword we send, and the first thing expected to
break at P0.4.

Plain `generate()` plus a Pydantic parse afterwards is **none of the three** — that is prompt and
hope, with a `ValidationError` arriving after you have already paid for the tokens. A codebase
seeing routine validation errors on model output usually does not have a bad model; it has a
muzzle nobody switched on.

## Which option Sentinel takes, and why it is option 1

**Vendor SDKs, behind a thin adapter per provider.** Not a wrapper framework, and the reason is
specific rather than ideological.

**The retry is the measurement.** SPEC §2.4's decision gate reads "below ~95% **after one
retry**", so P0.4 must report first-attempt and retry-recovered parse rates *separately*. Wrapper
frameworks typically own the retry loop — which is exactly the convenience people adopt them for.
If the retry lives inside a dependency, the number the entire routing decision turns on is
produced by code we did not write and cannot instrument.

The cost ledger makes the same argument. Every call is recorded with a real `node`, and a layer
that transparently retries emits calls the ledger never sees — silently understating spend
against a ceiling the project treats as a headline artifact.

So the adapters stay thin and *we* own parse, retry and ledger. Note this cuts the opposite way
from [ADR-007](decisions/ADR-007-one-api-per-role.md)'s refusal to own a schema *translation*
layer, and for the same underlying reason: **build what you must measure, buy nothing that hides
a number.**

### What this buys, stated precisely — it is not "more control"

**It buys no better enforcement whatsoever.** The muzzle is identical: a wrapper sets the same
flag on the same request and gets the same provider-side constrained decoding. Anyone who thinks
hand-rolling yields a stronger guarantee about model output has it wrong — the guarantee comes
from the provider, and everyone gets the same one.

What it buys is **visibility**. Three things stop being someone else's internals: the retry
count, the separation of the three failure modes, and the ledger line. That is the entire
return.

The cost is real and should be said out loud: one code path per vendor, and every vendor's field
name and schema dialect is now our bug to get wrong.

**The trade only makes sense because this project's deliverable is measurements.** Conformance
rate, cost per node, the routing ablation — those *are* the output, so a layer that hides one is
disqualifying. For an application whose deliverable is a working feature, the wrapper is the
right call and this reasoning does not transfer. Knowing where that line sits matters more than
which side of it you land on.

## Does any of this matter with frontier models?

On a single call, mostly not. At scale, yes.

- **Scratch script** — prompt + Pydantic + retry is genuinely fine.
- **Production, tool calls, database writes, many calls** — turn on strict/schema mode. One flag,
  far fewer landmines.
- **Cheap or local models** — grammars matter enormously; these drift constantly.

Failures that still occur without constraints, all of which Sentinel's schemas are exposed to:
markdown fences around the JSON, missing keys, `"age": "29"` instead of `29`, extra invented
fields, and **invented enum values** — which is why `RootCauseClass` is a closed enum, so a
hallucination becomes a parse error we can count rather than a confident wrong answer.

## Default recipe

1. Define the shape **once**, as a Pydantic class.
2. Send it through something that sets the vendor's flag — the official `parse`/schema helper,
   or a wrapper like Pydantic AI. Never raw `generate()` with a JSON request in the prompt.
3. Keep the Pydantic model as the typed result.
4. Do not adopt LangChain just for this.
5. Know which of your constraints are muzzle and which are advisory.
