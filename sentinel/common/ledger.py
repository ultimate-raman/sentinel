"""The cost and call ledger -- written before the first LLM call, not after.

Every LLM call Sentinel makes goes through `record()`. One JSON line per call is
appended to `costs.jsonl`. This is not observability bolted on later; it is the
mechanism that makes the $50 budget ceiling a real constraint rather than a hope.

**Why per-node attribution and not per-run.**
A per-run total answers "what did this cost?" A per-*node* total answers "what
did the triage node cost, versus the config investigator, versus the synthesis
node?" -- and that second question is the one the Phase 4 routing ablation is
built on. Routing means sending cheap nodes to a cheap model; you cannot measure
whether that helped without knowing what each node spent. Retrofitting node
attribution after the graph exists means re-running every experiment, so the
field is mandatory from the first line written.

**Failed calls are still recorded.** A call that raises has already burned
tokens and wall-clock. The ledger writes the line in a `finally`, with
`parse_ok=False` and the exception type, so cost reports count reality.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sentinel.common.config import get_settings
from sentinel.common.prices import lookup

DEFAULT_LEDGER_PATH = Path(os.environ.get("SENTINEL_LEDGER_PATH", "costs.jsonl"))


@dataclass
class CallRecord:
    """A single LLM call, mutated by the caller inside the `record()` block."""

    provider: str
    model: str
    node: str
    trace_id: str

    prompt_tokens: int = 0
    completion_tokens: int = 0
    parse_ok: bool = True
    retries: int = 0
    error: str | None = None
    extra: dict[str, object] = field(default_factory=dict)

    def usage(self, prompt_tokens: int, completion_tokens: int) -> None:
        """Record token usage. Call this with the provider's reported counts.

        Use the provider's numbers, never a local estimate -- a tokenizer
        approximation that drifts 10% turns a $50 ceiling into a $55 one.
        """
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens


@contextmanager
def record(
    *,
    provider: str,
    model: str,
    node: str,
    trace_id: str | None = None,
    path: Path | None = None,
) -> Iterator[CallRecord]:
    """Wrap one LLM call; append one ledger line when the block exits.

        with record(provider="anthropic", model="claude-opus-5",
                    node="triage", trace_id=state.trace_id) as call:
            resp = client.messages.create(...)
            call.usage(resp.usage.input_tokens, resp.usage.output_tokens)

    `node` is required and positional-by-keyword on purpose: there is no
    default, because "unknown" node attribution is the failure this file exists
    to prevent.
    """
    call = CallRecord(
        provider=provider,
        model=model,
        node=node,
        trace_id=trace_id or str(uuid.uuid4()),
    )
    started = time.perf_counter()
    try:
        yield call
    except Exception as exc:
        call.parse_ok = False
        call.error = type(exc).__name__
        raise
    finally:
        latency_ms = round((time.perf_counter() - started) * 1000, 3)
        _append(call, latency_ms, path or DEFAULT_LEDGER_PATH)


def _append(call: CallRecord, latency_ms: float, path: Path) -> None:
    price = lookup(call.provider, call.model)
    usd = (
        round(price.usd_for(call.prompt_tokens, call.completion_tokens), 8)
        if price is not None
        else None
    )

    line = {
        "ts": datetime.now(UTC).isoformat(),
        # Which billing tier produced this call (ADR-007). Both tiers use the
        # same two APIs, but the free tier may run smaller models and different
        # rate limits, so a ledger without this field could silently average two
        # different configurations together -- and so would any accuracy number
        # derived from the same runs. Never compare across tiers without
        # splitting on it.
        "run_tier": get_settings().run_tier,
        "provider": call.provider,
        "model": call.model,
        "node": call.node,
        "trace_id": call.trace_id,
        "prompt_tokens": call.prompt_tokens,
        "completion_tokens": call.completion_tokens,
        "usd": usd,
        "price_source": price.source if price is not None else "UNKNOWN",
        "latency_ms": latency_ms,
        "parse_ok": call.parse_ok,
        "retries": call.retries,
        "error": call.error,
    }
    if call.extra:
        line["extra"] = call.extra

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, separators=(",", ":")) + "\n")


def read(path: Path | None = None) -> list[dict]:
    """Read every ledger line. Malformed lines are surfaced, never skipped."""
    p = path or DEFAULT_LEDGER_PATH
    if not p.exists():
        return []
    rows: list[dict] = []
    for n, raw in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            rows.append(json.loads(raw))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{p}:{n} is not valid JSON -- the ledger is corrupt") from exc
    return rows
