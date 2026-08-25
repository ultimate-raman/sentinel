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

from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True, slots=True)
class RawCompletion:
    """What a provider adapter returns: undecoded text, plus the provider's own token counts.

    An adapter's entire job. It does not parse, validate, retry, or ledger --
    those are provider-independent and live in `structured_call` below, written
    once instead of four times.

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
