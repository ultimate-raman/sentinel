"""One structured-output call, over four providers that enforce schemas differently.

`structured_call(model_id, schema, system, user)` is the only way Sentinel talks
to a language model. Everything above it -- triage, the four investigators,
aggregation, grounding, the judge -- asks for a Pydantic schema back and does not
know or care which vendor served it.

**The four mechanisms, which are genuinely different (SPEC.md §2.4).** This is
the reason Phase 0 exists as a measured spike rather than an assumption:

    groq      JSON mode -- "respond in JSON", schema passed as a *hint*.
              Enforcement is weakest here, and it is the provider the §2.4
              decision gate is actually about.
    gemini    `responseSchema` -- a restricted OpenAPI 3.0 dialect, not JSON
              Schema. Several keywords are silently dropped in translation.
    cerebras  OpenAI-compatible `json_schema` over an OpenAI-shaped endpoint.
    ollama    `format` -- the schema is compiled to a GBNF grammar and enforced
              during token sampling, so malformed JSON is not merely unlikely,
              it is unreachable.

Sentinel develops entirely on these four (ADR-006): three free tiers and one
local model. The paid frontier pair is reserved for the final scored run and is
deliberately absent here.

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
