"""The ledger must be correct before it is ever trusted for a budget decision."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sentinel.common.ledger import CallRecord, read, record

REQUIRED_FIELDS = {
    "ts",
    "run_tier",
    "provider",
    "model",
    "node",
    "trace_id",
    "prompt_tokens",
    "completion_tokens",
    "usd",
    "price_source",
    "latency_ms",
    "parse_ok",
    "retries",
    "error",
}


def _fake_call(path: Path, **kw) -> dict:
    defaults = dict(provider="anthropic", model="claude-opus-5", node="triage", trace_id="t-1")
    defaults.update(kw)
    with record(path=path, **defaults) as call:
        call.usage(prompt_tokens=1000, completion_tokens=500)
    return read(path)[-1]


def test_line_is_well_formed(tmp_path: Path) -> None:
    line = _fake_call(tmp_path / "costs.jsonl")
    assert set(line) == REQUIRED_FIELDS
    assert line["node"] == "triage"
    assert line["trace_id"] == "t-1"
    assert line["latency_ms"] >= 0


def test_usd_is_computed_from_the_price_table(tmp_path: Path) -> None:
    line = _fake_call(tmp_path / "costs.jsonl")
    # claude-opus-5: $5/1M in, $25/1M out -> 1000*5e-6 + 500*25e-6
    assert line["usd"] == pytest.approx(0.005 + 0.0125)
    assert "anthropic" in line["price_source"]


def test_run_tier_is_stamped_on_every_line(tmp_path: Path) -> None:
    """Dev and final runs use different models. A ledger that cannot tell them
    apart silently averages two different configurations together (ADR-007)."""
    line = _fake_call(tmp_path / "costs.jsonl")
    assert line["run_tier"] == "dev"


def test_free_tier_is_priced_zero_explicitly_not_by_omission(tmp_path: Path) -> None:
    """$0 must mean 'verified free', never 'nobody checked'."""
    line = _fake_call(tmp_path / "costs.jsonl", provider="gemini-free", model="gemini-3.6-flash")
    assert line["usd"] == 0.0
    assert line["price_source"] != "UNKNOWN"
    assert "free tier" in line["price_source"]


def test_the_same_model_costs_money_on_the_paid_tier(tmp_path: Path) -> None:
    """The one hazard ADR-007 introduces: an identical model id, two prices.

    Sentinel's two APIs each have a free and a paid tier on the same endpoint,
    and a key cannot reveal which is in force. So billing state is carried in
    the *provider* string -- `gemini-free` vs `gemini` -- and getting that wrong
    silently reports a real bill as $0. This test is the tripwire for that.
    """
    free = _fake_call(tmp_path / "free.jsonl", provider="gemini-free", model="gemini-3.6-flash")
    paid = _fake_call(tmp_path / "paid.jsonl", provider="gemini", model="gemini-3.6-flash")
    assert free["usd"] == 0.0
    assert paid["usd"] > 0.0


def test_unknown_model_is_unpriced_not_free(tmp_path: Path) -> None:
    """The failure this guards against is a silent $0 that hides real spend."""
    line = _fake_call(tmp_path / "costs.jsonl", model="some-model-not-in-the-table")
    assert line["usd"] is None
    assert line["price_source"] == "UNKNOWN"


def test_failed_call_is_still_recorded(tmp_path: Path) -> None:
    """A call that raises has already burned tokens. It must appear in the ledger."""
    path = tmp_path / "costs.jsonl"
    with pytest.raises(RuntimeError):  # noqa: SIM117
        with record(provider="openai", model="gpt-5", node="synthesis", path=path) as call:
            call.usage(prompt_tokens=200, completion_tokens=0)
            raise RuntimeError("provider timed out")

    line = read(path)[-1]
    assert line["parse_ok"] is False
    assert line["error"] == "RuntimeError"
    assert line["prompt_tokens"] == 200


def test_failed_call_without_usage_is_unknown_not_free(tmp_path: Path) -> None:
    """Missing provider counts must not become a measured zero-token call."""
    path = tmp_path / "costs.jsonl"
    failure = RuntimeError("provider failed before reporting usage")
    with pytest.raises(RuntimeError) as caught:  # noqa: SIM117
        with record(provider="groq", model="llama-3.3-70b-versatile", node="judge", path=path):
            raise failure

    assert caught.value is failure
    rows = read(path)
    assert len(rows) == 1
    line = rows[0]
    assert line["parse_ok"] is False
    assert line["error"] == "RuntimeError"
    assert (line["prompt_tokens"], line["completion_tokens"], line["usd"]) == (None, None, None)


def test_appends_rather_than_overwrites(tmp_path: Path) -> None:
    path = tmp_path / "costs.jsonl"
    for node in ("triage", "investigate", "synthesis"):
        _fake_call(path, node=node)
    assert [r["node"] for r in read(path)] == ["triage", "investigate", "synthesis"]


def test_trace_id_is_generated_when_absent(tmp_path: Path) -> None:
    line = _fake_call(tmp_path / "costs.jsonl", trace_id=None)
    assert line["trace_id"]


def test_corrupt_ledger_is_surfaced_not_skipped(tmp_path: Path) -> None:
    path = tmp_path / "costs.jsonl"
    _fake_call(path)
    with path.open("a", encoding="utf-8") as fh:
        fh.write("{not json\n")
    with pytest.raises(ValueError, match="corrupt"):
        read(path)


def test_node_is_required() -> None:
    with pytest.raises(TypeError):
        CallRecord(provider="anthropic", model="claude-opus-5")  # type: ignore[call-arg]


def test_json_line_is_single_line(tmp_path: Path) -> None:
    path = tmp_path / "costs.jsonl"
    _fake_call(path)
    raw = path.read_text(encoding="utf-8")
    assert raw.count("\n") == 1
    json.loads(raw)
