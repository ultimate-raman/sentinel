#!/usr/bin/env python3
"""commit-msg hook: every commit says which ladder step it belongs to.

`scripts/progress.py` derives project progress from commit subjects, which is
what stops the progress view from going stale. That derivation is only as good
as the convention it reads, so the convention is enforced here rather than
documented and hoped for.

A subject must start with one of:

  * a **real step ID** from `docs/GRANDPLAN.md` — `F3:`, `P1.6:`, `P5.5b:`
  * `ADR-NNN:` for a decision record
  * a housekeeping prefix — `docs:`, `chore:`, `test:`, `fix:`, `refactor:`,
    `meta:`, `wip:`

Step IDs are validated **against the ladder**, not against a pattern. A typo
like `P1.16:` where no such step exists is rejected, because the alternative is
a commit that never ticks anything and a progress view quietly missing a step —
exactly the silent-staleness failure this whole mechanism exists to prevent.

Stdlib only: runs under bare `python` from the hook, no venv.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "docs" / "GRANDPLAN.md"

STEP_RE = re.compile(r"^\*\*([A-Z0-9.]+) · ", re.M)
HOUSEKEEPING = ("docs", "chore", "test", "fix", "refactor", "meta", "wip")
# git's own generated subjects, and rebase helpers
EXEMPT_PREFIXES = ("Merge ", "Revert ", "fixup!", "squash!", "amend!")


def valid_step_ids() -> set[str]:
    if not PLAN.exists():
        return set()
    return set(STEP_RE.findall(PLAN.read_text(encoding="utf-8")))


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: check_commit_msg.py <commit-msg-file>", file=sys.stderr)
        return 1

    raw = Path(argv[0]).read_text(encoding="utf-8")
    lines = [ln for ln in raw.splitlines() if not ln.lstrip().startswith("#")]
    subject = next((ln.strip() for ln in lines if ln.strip()), "")

    if not subject:
        print("Empty commit message.", file=sys.stderr)
        return 1
    if subject.startswith(EXEMPT_PREFIXES):
        return 0

    m = re.match(r"^([A-Za-z0-9.\-]+)\s*:", subject)
    if m:
        prefix = m.group(1)
        if prefix in valid_step_ids():
            return 0
        if prefix.lower() in HOUSEKEEPING:
            return 0
        if re.fullmatch(r"ADR-\d{3}", prefix):
            return 0

        # A step-shaped prefix that is not a real step is the dangerous case:
        # it looks conventional and ticks nothing.
        if re.fullmatch(r"[FP][0-9.]*[a-z]?", prefix):
            print(
                f"'{prefix}' looks like a step ID but is not in docs/GRANDPLAN.md.\n"
                f"A commit prefixed with a non-existent step never ticks anything, and\n"
                f"the progress view goes quietly wrong. Check the ID against the ladder.",
                file=sys.stderr,
            )
            return 1

    steps = sorted(valid_step_ids())
    print(
        "Commit subject must name the ladder step it belongs to.\n\n"
        f"  got: {subject[:70]}\n\n"
        "Use one of:\n"
        "  <STEP-ID>: <subject>   e.g. 'P1.6: metrics instrumentation'\n"
        "  ADR-NNN: <subject>     e.g. 'ADR-004: judge separation'\n"
        f"  <{'|'.join(HOUSEKEEPING)}>: <subject>\n\n"
        f"Progress is derived from these prefixes (scripts/progress.py), which is what\n"
        f"keeps PROGRESS.md from falling behind the code. {len(steps)} step IDs are valid;\n"
        "see docs/GRANDPLAN.md or run: make progress",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
