"""Typed configuration for every Sentinel subsystem.

One rule shapes this file: **an API key must never reach a code path that gets
logged, traced, serialised into a run record, or handed to an LLM.** Sentinel
writes JSON traces of everything the agent does and ships them to a judge model;
a key that leaks into a trace leaks into an eval artifact, and from there into a
git commit.

So keys are `SecretStr`, never `str`. Pydantic renders `SecretStr` as
`**********` in `repr`, in `str`, and in `model_dump()`. Reading the real value
requires an explicit `.get_secret_value()` call, which is greppable -- and the
only places allowed to make that call are the provider clients in `llm.py`.
`tests/test_config.py` enforces the property.
"""

from __future__ import annotations

from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Sentinel uses exactly two providers (ADR-007), and the same two in every tier.
# Gemini serves the entire main path, tiered Flash-Lite/Flash/Pro by node; Groq
# serves the judge and nothing else.
#
# Two rather than one because of SPEC §8.4: the judge must not share a model
# family with the ranker, or it grades its own output. That is a methodology
# requirement, not a cost decision, and it is the ONLY reason there are two.
#
# Both were chosen because each offers a free and a paid tier on one endpoint,
# so moving from development to a scored run is a billing change rather than a
# change of vendor. There is therefore no separate "paid provider" set.
REQUIRED_PROVIDERS: tuple[str, ...] = ("gemini", "groq")

# Keys that may sit in `.env` from before ADR-007 but that nothing reads. Kept
# in `provider_status()` so `make check-keys` can say "present, unused" rather
# than staying silent about a credential the user thinks is doing something.
UNUSED_PROVIDERS: tuple[str, ...] = ("cerebras", "openai", "anthropic")

# Needed only at Phase 6. Absence is not an error.
OPTIONAL_PROVIDERS: tuple[str, ...] = ("wandb", "huggingface")


class Settings(BaseSettings):
    """Process-wide settings, read from the environment and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Run tier ---------------------------------------------------------
    # Since ADR-007 this no longer selects providers -- both tiers use the same
    # two APIs. It records which *billing* tier produced a record, and may
    # select a larger model within the same family for the scored run. Still
    # stamped onto every ledger line and run record, because free and paid runs
    # can differ in model size and must never be silently averaged.
    run_tier: Literal["dev", "final"] = Field(
        default="dev", validation_alias=AliasChoices("SENTINEL_RUN_TIER")
    )

    # --- Provider credentials: the two Sentinel actually uses --------------
    groq_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    )
    cerebras_api_key: SecretStr | None = None

    # --- Unused since ADR-007. Read by nothing; reported, never required ---
    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    wandb_api_key: SecretStr | None = None
    huggingface_token: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("HUGGINGFACE_TOKEN", "HF_TOKEN"),
    )

    # --- Platform under test ---------------------------------------------
    cluster_name: str = Field(
        default="sentinel", validation_alias=AliasChoices("SENTINEL_CLUSTER_NAME")
    )
    namespace: str = Field(default="sentinel", validation_alias=AliasChoices("SENTINEL_NAMESPACE"))
    profile: Literal["full", "lite"] = Field(
        default="full", validation_alias=AliasChoices("SENTINEL_PROFILE")
    )

    # --- Observability endpoints (as seen from the host, via port-forward) -
    prometheus_url: str = Field(
        default="http://localhost:9090", validation_alias=AliasChoices("SENTINEL_PROMETHEUS_URL")
    )
    loki_url: str = Field(
        default="http://localhost:3100", validation_alias=AliasChoices("SENTINEL_LOKI_URL")
    )
    grafana_url: str = Field(
        default="http://localhost:3000", validation_alias=AliasChoices("SENTINEL_GRAFANA_URL")
    )

    # --- Budget -----------------------------------------------------------
    # The ceiling is real, not aspirational: `make cost-report` is checked at
    # every session end from Phase 4 onward, and the ledger is what makes the
    # number true. See sentinel/common/ledger.py.
    budget_usd_ceiling: float = Field(
        default=50.0, validation_alias=AliasChoices("SENTINEL_BUDGET_USD_CEILING")
    )

    # --- Introspection ----------------------------------------------------
    def provider_status(self) -> dict[str, bool]:
        """Map every known provider to whether its credential is present.

        Returns booleans only. There is deliberately no method on this class
        that returns a key's value in bulk.
        """
        return {
            "groq": self.groq_api_key is not None,
            "gemini": self.google_api_key is not None,
            "cerebras": self.cerebras_api_key is not None,
            "openai": self.openai_api_key is not None,
            "anthropic": self.anthropic_api_key is not None,
            "wandb": self.wandb_api_key is not None,
            "huggingface": self.huggingface_token is not None,
        }

    def missing_required(self) -> list[str]:
        """Providers with no credential set. Any of these blocks everything.

        There is deliberately no `can_run_final()` companion. Since ADR-007 the
        scored run uses these same two APIs with billing enabled, and whether an
        account is on a paid tier is not visible from its key -- so a check for
        it could only ever return a comforting guess. An honest absence beats a
        reassuring lie about budget readiness.
        """
        status = self.provider_status()
        return [p for p in REQUIRED_PROVIDERS if not status[p]]


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the process-wide settings, constructed once."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
