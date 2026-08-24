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

# Sentinel runs in two tiers (ADR-006). Development, iteration and debugging all
# happen on free tiers; paid frontier models are used only for the final scored
# suite that produces the README numbers.
#
# The ranker/judge family separation (SPEC §8.4) holds in BOTH tiers -- it is a
# requirement about model *families*, not about price. In dev, Gemini ranks and
# a Meta/open model judges; in final, the two paid frontier families do.

# Free, no card required. Needed from Phase 0 onward -- these gate development.
DEV_PROVIDERS: tuple[str, ...] = ("groq", "gemini")

# Paid. Needed ONLY for the final scored run. Their absence is not an error
# during development and `make check-keys` does not fail on it.
FINAL_PROVIDERS: tuple[str, ...] = ("openai", "anthropic")

# Free extras: more headroom on the cheap tier, and a local escape hatch.
# Absence is never an error.
EXTRA_PROVIDERS: tuple[str, ...] = ("cerebras",)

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
    # "dev" (default) routes every node to a free provider. "final" routes the
    # ranker and judge to the paid frontier pair. Stamped onto every ledger line
    # and every run record, so a dev number can never be quietly compared
    # against a final one.
    run_tier: Literal["dev", "final"] = Field(
        default="dev", validation_alias=AliasChoices("SENTINEL_RUN_TIER")
    )

    # --- Provider credentials: free tier (development) --------------------
    groq_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    )
    cerebras_api_key: SecretStr | None = None

    # --- Provider credentials: paid frontier (final scored run only) ------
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

    def missing_dev(self) -> list[str]:
        """Free-tier providers with no credential set. These gate development."""
        status = self.provider_status()
        return [p for p in DEV_PROVIDERS if not status[p]]

    def missing_final(self) -> list[str]:
        """Paid providers with no credential set. Only blocks the final run."""
        status = self.provider_status()
        return [p for p in FINAL_PROVIDERS if not status[p]]

    def can_run_final(self) -> bool:
        """True when the paid frontier pair is available for a scored run."""
        return not self.missing_final()


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the process-wide settings, constructed once."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
