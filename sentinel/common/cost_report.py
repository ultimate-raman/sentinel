"""`make cost-report` -- render costs.jsonl as a per-node, per-model table.

Two views, because they answer different questions:
  by node   -- where the budget goes, which is what the routing ablation needs
  by model  -- what each provider costs, which is what the ceiling needs
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

from sentinel.common.config import get_settings
from sentinel.common.ledger import read


def _fmt_usd(v: float) -> str:
    return f"${v:,.4f}"


def _table(title: str, rows: list[tuple[str, int, int, int, float]], total_usd: float) -> None:
    print(f"\n{title}")
    print(f"  {'key':<28} {'calls':>6} {'in':>10} {'out':>10} {'usd':>12} {'%':>6}")
    print(f"  {'-' * 28} {'-' * 6} {'-' * 10} {'-' * 10} {'-' * 12} {'-' * 6}")
    for key, calls, tin, tout, usd in sorted(rows, key=lambda r: -r[4]):
        share = (usd / total_usd * 100) if total_usd else 0.0
        print(f"  {key:<28} {calls:>6} {tin:>10,} {tout:>10,} {_fmt_usd(usd):>12} {share:>5.1f}%")


def main(path: Path | None = None) -> int:
    rows = read(path)
    if not rows:
        print("costs.jsonl is empty -- no LLM calls recorded yet.")
        return 0

    by_node: dict[str, list] = defaultdict(lambda: [0, 0, 0, 0.0])
    by_model: dict[str, list] = defaultdict(lambda: [0, 0, 0, 0.0])
    unpriced = 0
    failed = 0
    retries = 0
    total_usd = 0.0

    for r in rows:
        usd = r.get("usd")
        if usd is None:
            unpriced += 1
            usd = 0.0
        if not r.get("parse_ok", True):
            failed += 1
        retries += r.get("retries", 0)
        total_usd += usd

        for bucket, key in ((by_node, r["node"]), (by_model, f"{r['provider']}:{r['model']}")):
            agg = bucket[key]
            agg[0] += 1
            agg[1] += r.get("prompt_tokens", 0)
            agg[2] += r.get("completion_tokens", 0)
            agg[3] += usd

    _table(
        "By node (routing attribution)",
        [(k, *v) for k, v in by_node.items()],
        total_usd,
    )
    _table(
        "By model",
        [(k, *v) for k, v in by_model.items()],
        total_usd,
    )

    ceiling = get_settings().budget_usd_ceiling
    pct = (total_usd / ceiling * 100) if ceiling else 0.0
    print(
        f"\n  {len(rows)} calls   total {_fmt_usd(total_usd)}   "
        f"ceiling {_fmt_usd(ceiling)}   {pct:.1f}% used"
    )
    if failed or retries:
        print(f"  {failed} call(s) failed, {retries} retry/retries -- billed all the same")
    if unpriced:
        print(
            f"\n  \033[31mWARNING: {unpriced} call(s) have no price-table entry and count as "
            f"$0.\033[0m\n  The real total is HIGHER than shown. Add the model to "
            f"sentinel/common/prices.py."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
