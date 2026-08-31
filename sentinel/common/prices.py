"""Provider price table.

Prices are USD per **million** tokens, quoted from each provider's public
pricing page on the date in `SOURCE`. They are recorded here rather than
fetched at runtime for one reason: a run record must stay reproducible. A cost
figure computed from a price that has since changed is not a cost figure, it is
a guess -- so the price table is versioned with the code, and `Price.source`
travels into every ledger line.

An unknown model is NEVER silently priced at zero. `lookup()` returns None and
the ledger writes `usd: null, price_source: "UNKNOWN"`, which `make cost-report`
counts and prints loudly. A $50 ceiling enforced against a table with a silent
hole in it is not a ceiling.
"""

from __future__ import annotations

from dataclasses import dataclass

SOURCE_DATE = "2026-08-24"


@dataclass(frozen=True, slots=True)
class Price:
    """USD per million tokens."""

    input_per_mtok: float
    output_per_mtok: float
    source: str

    def usd_for(self, prompt_tokens: int, completion_tokens: int) -> float:
        return (
            prompt_tokens * self.input_per_mtok + completion_tokens * self.output_per_mtok
        ) / 1_000_000


_ANTHROPIC = f"anthropic pricing, cached {SOURCE_DATE}"
_OPENAI = f"developers.openai.com/api/docs/pricing, fetched {SOURCE_DATE}"
_GROQ = f"groq.com published rates, fetched {SOURCE_DATE}"
_GEMINI = f"ai.google.dev/pricing, TO BE VERIFIED at P0.5 -- placeholder {SOURCE_DATE}"
# Free tiers are rate-limited, not metered. They are $0 *while within quota* --
# re-verify at P0.5 and on every ADR-001 revision; these terms change monthly.
_FREE_TIER = f"free tier, within quota, verified {SOURCE_DATE}"

# ADR-007: Sentinel uses two APIs, each with a free and a paid tier on the same
# endpoint. That makes the price of a call depend on the *account's* billing
# state, which no code here can observe -- so a model appears twice, once under
# `<provider>:<model>` at paid rates and once under `<provider>-free:<model>` at
# $0. `SENTINEL_RUN_TIER` on every ledger line is what says which was in force.
# Pricing the free tier as $0 is honest ONLY while inside quota; outside it the
# same call bills at the paid rate, which is why P0.5 re-verifies both columns.

# Keyed "provider:model". Only models Sentinel might actually call are listed;
# add a row before using a model, not after.
PRICES: dict[str, Price] = {
    # --- Anthropic --------------------------------------------------------
    "anthropic:claude-opus-5": Price(5.00, 25.00, _ANTHROPIC),
    "anthropic:claude-sonnet-5": Price(3.00, 15.00, _ANTHROPIC),
    "anthropic:claude-haiku-4-5": Price(1.00, 5.00, _ANTHROPIC),
    # --- OpenAI -----------------------------------------------------------
    "openai:gpt-5.6-sol": Price(4.00, 20.00, _OPENAI),
    "openai:gpt-5.6-terra": Price(2.00, 12.00, _OPENAI),
    "openai:gpt-5.6-luna": Price(0.20, 1.20, _OPENAI),
    "openai:gpt-5.4": Price(2.50, 15.00, _OPENAI),
    "openai:gpt-5.4-mini": Price(0.75, 4.50, _OPENAI),
    "openai:gpt-5.4-nano": Price(0.20, 1.25, _OPENAI),
    "openai:gpt-5": Price(1.25, 10.00, _OPENAI),
    "openai:gpt-5-mini": Price(0.25, 2.00, _OPENAI),
    "openai:gpt-5-nano": Price(0.05, 0.40, _OPENAI),
    # --- Groq. NOTE: these are the paid-account rates. Sentinel runs Groq on
    # the free tier in dev, so real spend is $0 while within quota -- but the
    # rates are kept accurate so a cost-report models what this WOULD cost at
    # scale, which is the honest number for the SPEC Q14 answer.
    "groq:llama-3.1-8b-instant": Price(0.05, 0.08, _GROQ),
    "groq:llama-3.3-70b-versatile": Price(0.59, 0.79, _GROQ),
    "groq:llama-4-scout": Price(0.11, 0.34, _GROQ),
    "groq:llama-4-maverick": Price(0.50, 0.77, _GROQ),
    # --- Gemini: the whole main path (ADR-007), pinned by ADR-008 ---------
    # PLACEHOLDER RATES. These are not quoted from the pricing page yet and must
    # be replaced at P0.5 before any cost figure is published. They are present
    # rather than absent so the ceiling has something to enforce against; a
    # wrong-but-flagged number is recoverable, a silent hole is not.
    #
    # The ids are pinned, never the `-latest` aliases (ADR-008). This table
    # records what a call COST, and an alias that silently retargets makes two
    # runs under one label incomparable -- the same failure `run_tier` stamping
    # exists to prevent, entering through a different door.
    #
    # The previous rows named the `gemini-2.5-*` family. Every one of them
    # returned 404 NOT_FOUND on first live use -- retired to new accounts inside
    # this project's lifetime. They are deleted rather than kept as legacy rows
    # because no ledger line ever referenced them: nothing had called a Gemini
    # model until P0.3, which is exactly why three dead ids survived a repo-wide
    # ADR-007 sweep and a green `make verify`.
    "gemini:gemini-3.1-pro-preview": Price(1.25, 10.00, _GEMINI),
    "gemini:gemini-3.6-flash": Price(0.30, 2.50, _GEMINI),
    "gemini:gemini-3.5-flash-lite": Price(0.10, 0.40, _GEMINI),
    # --- Free tiers ---------------------------------------------------------
    # Priced at zero DELIBERATELY and by name, never by falling through to the
    # unknown-model path. A $0 entry here means "this call really is free";
    # price_source UNKNOWN means "nobody has checked". Those must stay
    # distinguishable, or the ceiling stops meaning anything.
    "gemini-free:*": Price(0.0, 0.0, _FREE_TIER),
    "groq-free:*": Price(0.0, 0.0, _FREE_TIER),
    # --- Not used since ADR-007. Kept so an old ledger line still prices ----
    "cerebras:*": Price(0.0, 0.0, _FREE_TIER),
    "ollama:*": Price(0.0, 0.0, "local inference, no marginal cost"),
}


def lookup(provider: str, model: str) -> Price | None:
    """Price for a provider/model, or None if the table does not cover it."""
    exact = PRICES.get(f"{provider}:{model}")
    if exact is not None:
        return exact
    return PRICES.get(f"{provider}:*")
