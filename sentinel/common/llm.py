"""One structured-output call, over the two APIs Sentinel uses.

`structured_call(model_id, schema, system, user)` is the only way Sentinel talks
to a language model. Everything above it -- triage, the four investigators,
aggregation, grounding, the judge -- asks for a Pydantic schema back and does not
know or care which vendor served it.

**Two providers, and only two (ADR-007).** Gemini serves the entire main path,
tiered Flash-Lite/Flash/Pro by node. Groq serves the judge and nothing else --
present solely because SPEC §8.4 forbids the judge sharing a model family with
the ranker, since a model grading its own output rates it favourably. Both were
chosen because each has a free and a paid tier on one endpoint, so the move from
development to a scored run is a billing change, not a change of vendor.

An earlier design (ADR-006) spanned four providers with four different
enforcement mechanisms. It was dropped because the only thing that bought was a
measurement of how cheap models fail. Sentinel does **not** carry a
per-provider schema-translation layer: where our emitted JSON Schema uses a
keyword the Gemini API will not accept, the fix is to change the schema in
`agent/schemas.py`, once.

**Three failure modes, which must never be collapsed into one.** Only the last
two are worth retrying -- resending an identical schema to the same endpoint
fails identically, so retrying a schema rejection burns a call, adds latency,
and pollutes the retry-to-success rate with attempts that never had a chance:

    1. the API rejected the SCHEMA          -> a fact about us; fail fast
    2. the model returned unparseable text  -> retry, feeding the error back
    3. valid JSON that failed Pydantic      -> retry, feeding the error back

**Why the return type is a wrapper and not just the parsed model.** SPEC §2.4's
gate reads "below ~95% after one retry". That sentence is only measurable if a
first-attempt parse and a retry-recovered parse stay distinguishable all the way
out to the caller. Returning `TriageResult` directly would discard the retry
count at the exact moment it is observed, and P0.4 could not report
retry-to-success at all. So the count travels with the value.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache

from google import genai
from google.genai import errors, types
from groq import Groq
from pydantic import BaseModel

from sentinel.common.config import get_settings


class SchemaRejectedError(Exception):
    """Failure mode 1: the API refused the schema, so no model ever saw the prompt.

    This is a fact about **us**, not about the model. The request never reached
    a sampler; some keyword in our emitted JSON Schema is not in the dialect the
    endpoint accepts. An identical resend therefore fails identically, which is
    why this exception exists as a distinct type rather than a flag.

    **The no-retry rule is structural, not conditional.** `structured_call`'s
    loop catches only the two retryable failures *by name*; everything else
    propagates. So this error escapes because the loop never mentions it -- there
    is no `if` guarding it that a later edit could quietly drop. Retrying a
    schema rejection would burn a call, add latency, and add attempts that never
    had a chance to the retry-to-success rate SPEC §2.4's ~95% gate reads.

    Deliberately derives from `Exception`, not `ValueError`. Pydantic's
    `ValidationError` is a `ValueError`, and a broad `except ValueError` in some
    future caller would then swallow precisely the error that must reach a human.

    The remedy is always the same and is always ours (ADR-007): change the
    schema in `agent/schemas.py`, once. Never a per-provider translation layer --
    that would make the conformance spike measure our own translation code.
    """

    def __init__(self, *, provider: str, model: str, schema_name: str, detail: str) -> None:
        self.provider = provider
        self.model = model
        self.schema_name = schema_name
        self.detail = detail  # the provider's own message, verbatim
        super().__init__(f"{provider}:{model} rejected schema {schema_name!r}: {detail}")


@dataclass(frozen=True, slots=True)
class RawCompletion:
    """What a provider adapter returns: undecoded text, plus the provider's own token counts.

    An adapter's entire job, with exactly one addition: it must also **classify
    a schema rejection**, raising `SchemaRejectedError` when its provider refuses
    the schema outright. It does not parse, validate, retry, or ledger -- those
    are provider-independent and live in `structured_call` below, written once
    instead of once per provider.

    The classification is the adapter's job for the same reason the rest is not:
    it is the one part that is irreducibly vendor-specific. Recognising a schema
    rejection means reading a 400 response in Google's error shape or Groq's, and
    those differ. Putting that in `structured_call` would drag vendor error
    formats into the layer the seam exists to keep vendor-free. So the adapter
    answers the vendor-specific question -- "did this endpoint refuse my schema?"
    -- and the shared layer acts on the vendor-neutral answer.

    Token counts are the provider's reported numbers, never a local estimate:
    `ledger.py` prices every call from these, and a tokenizer approximation that
    drifts 10% turns a $50 ceiling into a $55 one.
    """

    text: str
    prompt_tokens: int
    completion_tokens: int


@dataclass(frozen=True, slots=True)
class StructuredResult[T: BaseModel]:
    """A validated schema instance, plus the evidence of how much work it took to get it.

    Generic over the schema, so `structured_call(..., schema=TriageResult)` is
    typed as `StructuredResult[TriageResult]` and `.value.severity` type-checks.

    `attempts` is an int rather than a `retried` bool on purpose -- a conformance
    table needs "how many", not "whether", and widening the field after P0.4 has
    written results files means re-running the spike.
    """

    value: T
    provider: str
    model: str
    attempts: int
    prompt_tokens: int
    completion_tokens: int
    raw: str  # the winning attempt's undecoded text, kept for failure forensics

    @property
    def parsed_first_try(self) -> bool:
        """True when the model got it right without being told it was wrong.

        This is the numerator of the §2.4 gate's headline conformance rate; the
        rate *after* the retry is the separate number the gate compares to ~95%.
        """
        return self.attempts == 1


@lru_cache(maxsize=1)
def _gemini_client() -> genai.Client:
    """The one Gemini client for this process.

    Cached because a `Client` owns an HTTP connection pool; building a fresh one
    per call would open a new TLS connection for every LLM request, which on a
    graph that makes six calls per incident is pure added latency.

    The cost of the cache is that the key is read once, at first call. A test
    that swaps `GOOGLE_API_KEY` after any Gemini call has happened will not see
    the change. That matches `get_settings()`, which is itself cached, so the
    behaviour is at least consistent across the process rather than surprising
    in one place only.
    """
    key = get_settings().google_api_key
    if key is None:
        raise RuntimeError(
            "GOOGLE_API_KEY (or GEMINI_API_KEY) is not set -- run `make check-keys`. "
            "Gemini serves Sentinel's entire main path (ADR-007), so this is fatal, "
            "not degradable."
        )
    return genai.Client(api_key=key.get_secret_value())


@lru_cache(maxsize=1)
def _groq_client() -> Groq:
    """Reuse one Groq client, with SDK retries disabled.

    Like the Gemini client, this keeps a connection pool and reads the key once
    at first use. Changing credentials requires clearing this cache as well as
    refreshing settings; importing this module does not construct the client.

    Groq otherwise retries some connection and HTTP failures twice internally.
    Disable those hidden attempts so the shared layer can own retry decisions
    and accounting. Its later parse retry is separate from a transport retry.
    """
    key = get_settings().groq_api_key
    if key is None:
        raise RuntimeError(
            "GROQ_API_KEY is not set -- run `make check-keys`. "
            "Groq serves Sentinel's judge (ADR-007), so this is fatal, "
            "not degradable."
        )
    return Groq(api_key=key.get_secret_value(), max_retries=0)


def _gemini_complete(
    *,
    model: str,
    schema: type[BaseModel],
    system: str,
    user: str,
) -> RawCompletion:
    """One Gemini call, schema-constrained at sampling time. No parse, no retry, no ledger.

    **`response_json_schema`, not `response_schema`.** The two fields are
    mutually exclusive and speak different dialects. `response_schema` takes a
    restricted OpenAPI 3.0 subset; `response_json_schema` takes JSON Schema,
    which is exactly what Pydantic's `model_json_schema()` emits -- including
    `$ref`/`$defs` (which `Hypothesis` needs for `RootCauseClass`), `prefixItems`
    (which `Evidence.timestamp_window` emits as a 2-tuple) and
    `additionalProperties: false` (which all four schemas carry). Choosing the
    other field is what would have forced a translation layer ADR-007 forbids.

    **`response_mime_type` is not optional decoration.** Setting a schema field
    without it is a silent no-op: the call succeeds, no error is raised, and the
    model returns unconstrained prose. That failure looks exactly like a bad
    model and would be debugged as one.

    **One keyword this does not buy: `maxLength`.** Neither Gemini schema field
    supports it, so SPEC's 400-character cap on an observation is enforced only
    by Pydantic when the text comes back -- an over-long observation is failure
    mode 3 and costs a retry. P0.4 must attribute part of its retry rate to that
    field rather than reading it as model quality.
    """
    try:
        response = _gemini_client().models.generate_content(
            model=model,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_json_schema=schema.model_json_schema(),
            ),
        )
    except errors.ClientError as exc:
        # A 400 from this endpoint means Google refused to *accept the request*,
        # so no sampler ever ran -- failure mode 1. Everything else (401 bad
        # key, 429 rate limit, 5xx) propagates untouched: those are transport
        # problems, and dressing them as schema rejections would send a reader
        # to `agent/schemas.py` to hunt a bug that is not there.
        #
        # Deliberately coarse: this does NOT string-match Google's prose to
        # confirm the schema specifically is at fault. A 400 could in principle
        # be an oversized request instead. Matching on message text would
        # silently misclassify the day Google rewords it, and a wrong "your
        # schema is fine" is far more expensive than a wrong "check your
        # schema" -- because `detail` carries Google's own message verbatim, so
        # the true cause is still in front of whoever reads the error.
        if exc.code != 400:
            raise
        raise SchemaRejectedError(
            provider="gemini",
            model=model,
            schema_name=schema.__name__,
            detail=str(exc.message),
        ) from exc

    usage = response.usage_metadata

    # `thoughts_token_count` is added to the completion side on purpose. On the
    # 2.5 thinking models Google bills reasoning tokens at the output rate but
    # reports them OUTSIDE `candidates_token_count`. Reading only that field
    # would under-report cost by the entire thinking budget -- silently, and
    # worst on exactly the hard incidents where the model thinks longest.
    completion = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)

    # `response.text` is None when a candidate came back empty -- a safety block
    # or a MAX_TOKENS stop. Coerced to "" rather than raised, so it lands as
    # failure mode 2 (unparseable) and is retried once by `structured_call`,
    # instead of inventing a fourth failure mode for what is, from the caller's
    # side, the same event: the model did not produce usable output.
    return RawCompletion(
        text=response.text or "",
        prompt_tokens=usage.prompt_token_count or 0,
        completion_tokens=completion,
    )


def _groq_complete(
    *,
    model: str,
    schema: type[BaseModel],
    system: str,
    user: str,
) -> RawCompletion:
    """One Groq JSON-mode call, with the schema supplied as prompt instructions.

    The Llama judge supports JSON object mode, not strict JSON Schema output.
    Send Pydantic's schema unchanged in the system message; it guides the model
    but does not constrain decoding. The shared caller must validate the reply.

    Groq can return a 400 after generating invalid JSON. Preserve that error:
    it is not evidence that the endpoint refused a schema, since JSON mode has
    no schema parameter. Do not turn failed_generation into a RawCompletion
    with invented usage counts; error accounting belongs to the shared caller.
    """
    response = _groq_client().chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    f"{system}\n\nReturn only a JSON object matching this JSON Schema:\n"
                    f"{json.dumps(schema.model_json_schema())}"
                ),
            },
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
    )
    usage = response.usage
    if usage is None:
        raise RuntimeError("Groq returned no usage counts; cannot account for this call.")

    return RawCompletion(
        text=response.choices[0].message.content or "",
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
    )
