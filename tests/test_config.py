"""Credentials must not be renderable by accident.

Every one of these assertions corresponds to a real way a key escapes: an
f-string in a log line, a `model_dump()` into a run record, a `model_dump_json()`
into a trace shipped to a judge model.
"""

from __future__ import annotations

import json

from sentinel.common.config import Settings

_FAKE = "sk-test-DO-NOT-LOG-4d1f9c"


def _settings() -> Settings:
    return Settings(
        groq_api_key=_FAKE,
        google_api_key=_FAKE,
        openai_api_key=_FAKE,
        anthropic_api_key=_FAKE,
        _env_file=None,
    )


def test_secret_absent_from_repr_and_str() -> None:
    s = _settings()
    assert _FAKE not in repr(s)
    assert _FAKE not in str(s)


def test_secret_absent_from_model_dump() -> None:
    s = _settings()
    assert _FAKE not in str(s.model_dump())


def test_secret_absent_from_json_serialisation() -> None:
    s = _settings()
    assert _FAKE not in s.model_dump_json()
    assert _FAKE not in json.dumps(s.model_dump(mode="json"))


def test_value_is_reachable_only_explicitly() -> None:
    s = _settings()
    assert s.openai_api_key is not None
    assert s.openai_api_key.get_secret_value() == _FAKE


def test_provider_status_reports_presence_not_values() -> None:
    s = _settings()
    status = s.provider_status()
    assert status == {
        "groq": True,
        "gemini": True,
        "cerebras": False,
        "openai": True,
        "anthropic": True,
        "wandb": False,
        "huggingface": False,
    }


def test_the_two_required_providers_are_enough() -> None:
    """Gemini and Groq alone unblock everything, in both tiers (ADR-007).

    The paid keys are deliberately absent here: since ADR-007 the scored run is
    these same two APIs with billing enabled, so a missing OpenAI key must not
    block anything.
    """
    s = Settings(groq_api_key=_FAKE, google_api_key=_FAKE, _env_file=None)
    assert s.missing_required() == []


def test_either_missing_provider_blocks() -> None:
    """Groq is not optional headroom -- it is the judge, and SPEC §8.4 forbids
    the judge sharing a family with the ranker. Without it there is no
    defensible score, so a Gemini-only setup is blocked, not degraded."""
    assert Settings(google_api_key=_FAKE, _env_file=None).missing_required() == ["groq"]
    assert Settings(groq_api_key=_FAKE, _env_file=None).missing_required() == ["gemini"]


def test_run_tier_defaults_to_dev() -> None:
    assert Settings(_env_file=None).run_tier == "dev"


def test_gemini_key_accepts_either_env_name(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", _FAKE)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    s = Settings(_env_file=None)
    assert s.google_api_key is not None
    assert s.google_api_key.get_secret_value() == _FAKE
