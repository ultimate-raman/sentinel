#!/usr/bin/env python3
"""Append a resume block to docs/agent-handoff.md. Run it when a session is dying.

**The gap this fills.** `scripts/progress.py` derives progress from commits, which
answers "which steps are done". It says nothing about what is happening *inside*
a step -- and ladder steps here are 30 minutes to 3 hours, so a
session that ends early (context limit, quota, closing the laptop) dies mid-step.
That is the normal case, not an exception.

The four things the next session actually needs, none of which git can infer:

  1. what is in progress
  2. which branch and which files
  3. what already passed or failed
  4. the exact next action, and the command that verifies it

Git facts are filled in automatically. The judgement fields are left as TODO
markers, because a checkpoint that invents its own "next step" is worse than no
checkpoint -- it reads authoritative and is guesswork.

    python scripts/checkpoint.py P1.6              # scaffold a block for a step
    python scripts/checkpoint.py P1.6 --status BLOCKED
    python scripts/checkpoint.py --show            # print the latest OPEN block
    python scripts/checkpoint.py --verify          # fail unless a block exists AND is filled

Append-only. History is never rewritten: a superseded block is closed by writing a
newer one above it, so the record of how the work actually went survives.

Stdlib only -- runs under bare `python`, no venv, so a dying session can still
manage it.
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HANDOFF = ROOT / "docs" / "agent-handoff.md"
PLAN = ROOT / "docs" / "GRANDPLAN.md"
PROGRESS = ROOT / "PROGRESS.md"

STATUSES = ("OPEN", "BLOCKED", "READY", "DONE")
IST = timezone(timedelta(hours=5, minutes=30))

HEADER = """# Agent handoff — the mid-step resume log

**Append-only. Newest block at the top. Never rewrite history.**

`make status` shows which *steps* are done, derived from git. This file covers what
git cannot know: what is happening **inside** the step in progress, and what the next
session should do first. Ladder steps run 30 minutes to 3 hours, so sessions routinely
end mid-step — a resumed session reads the top block here and continues from it.

Write a block whenever you are about to stop, especially unexpectedly:

```bash
make checkpoint STEP=P1.6      # scaffold a block, then fill the TODOs
```

**Status values:** `OPEN` (in progress) · `BLOCKED` (needs a human) ·
`READY` (verify passes, needs commit/review) · `DONE` (superseded, kept for history)

---
"""

TEMPLATE = """
## [{ts}] {step} — {title} — {status}

- **Last tool:** TODO — which agent/product, and why it stopped (quota, context, done for the day)
- **Branch:** `{branch}`
- **Goal of this step:** {goal}
- **Proof line (how this step closes):** {proof}
- **Verify command:** TODO — the exact command the next session should run
- **In scope:** TODO — the files this step is allowed to touch
- **Done so far:**
  - TODO
- **Not done:**
  - TODO
- **Last error / blocker:** TODO — or `none`
- **Next step:** TODO — one concrete action, not a plan
- **Dirty files at checkpoint:**
{dirty}
- **HEAD at checkpoint:** `{head}` {subject}
"""


def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def step_details(step_id: str) -> tuple[str, str, str]:
    """(title, build-line, proof-line) for a ladder step, so the block is self-contained."""
    if not PLAN.exists():
        return ("TODO", "TODO", "TODO")
    text = PLAN.read_text(encoding="utf-8")
    m = re.search(
        rf"^\*\*{re.escape(step_id)} · ([^*]+)\*\*\n(.*?)(?=\n\*\*|\n## |\Z)",
        text,
        re.M | re.S,
    )
    if not m:
        return ("TODO — step not found in GRANDPLAN", "TODO", "TODO")
    title = m.group(1).strip()
    body = m.group(2)

    def field(name: str) -> str:
        f = re.search(rf"^{name}: (.+?)(?=\n[A-Z][a-z]+: |\Z)", body, re.M | re.S)
        return " ".join(f.group(1).split()) if f else "TODO"

    return title, field("Build"), field("Proof")


def latest_open() -> str | None:
    if not HANDOFF.exists():
        return None
    blocks = re.split(r"^(?=## \[)", HANDOFF.read_text(encoding="utf-8"), flags=re.M)
    for b in blocks:
        if b.startswith("## [") and (
            " — OPEN" in b.splitlines()[0] or " — BLOCKED" in b.splitlines()[0]
        ):
            return b.strip()
    return None


def verify() -> int:
    """Fail unless an OPEN/BLOCKED block exists and every TODO has been filled.

    `make checkpoint` cannot write the judgement fields -- only the session that
    did the work knows the next action. What it CAN do is refuse to report success
    while the block still says TODO, which is the difference between a habit and a
    guarantee.
    """
    # Regenerate the derived progress snapshot here rather than making it a
    # separate thing to remember. The public surface is three targets --
    # status, checkpoint, verify -- and every derived file should be refreshed
    # by one of them. Imported lazily: progress imports this module.
    from progress import completed_steps, load_steps, render_progress

    steps, done = load_steps(), completed_steps()
    expected = render_progress(steps, done)
    if not PROGRESS.exists() or PROGRESS.read_text(encoding="utf-8") != expected:
        PROGRESS.write_text(expected, encoding="utf-8", newline="\n")
        print(f"PROGRESS.md refreshed from git ({sum(1 for _, s, _ in steps if s in done)} done).")

    block = latest_open()
    if block is None:
        print(
            "No OPEN or BLOCKED block in docs/agent-handoff.md.\n"
            "The next session would have nothing to resume from. Create one:\n"
            "  make checkpoint STEP=<id>",
            file=sys.stderr,
        )
        return 1

    todos = [ln.strip() for ln in block.splitlines() if "TODO" in ln]
    if todos:
        print(
            f"The handoff block is unfilled -- {len(todos)} field(s) still say TODO:\n"
            + "\n".join(f"  {t[:100]}" for t in todos)
            + "\n\nFill them in. A checkpoint left as TODO is worse than none: the next\n"
            "session reads it as authoritative and it is guesswork.",
            file=sys.stderr,
        )
        return 1

    print("Handoff block is present and filled:")
    print(f"  {block.splitlines()[0].lstrip('# ')}")
    return 0


def main(argv: list[str]) -> int:
    if "--verify" in argv:
        return verify()
    if "--show" in argv:
        block = latest_open()
        print(block if block else "No OPEN or BLOCKED handoff block.")
        return 0

    status = "OPEN"
    if "--status" in argv:
        i = argv.index("--status")
        if i + 1 >= len(argv) or argv[i + 1] not in STATUSES:
            print(f"--status must be one of {', '.join(STATUSES)}", file=sys.stderr)
            return 1
        status = argv[i + 1]
        del argv[i : i + 2]

    positional = [a for a in argv if not a.startswith("-")]
    if not positional:
        print(
            "usage: checkpoint.py <STEP-ID> [--status OPEN|BLOCKED|READY|DONE]\n"
            "       checkpoint.py --show\n\n"
            "The step ID anchors the block to the ladder, e.g. P1.6.",
            file=sys.stderr,
        )
        return 1

    step = positional[0]
    title, goal, proof = step_details(step)

    dirty_raw = git("status", "--porcelain")
    dirty = (
        "\n".join(f"  - `{ln.strip()}`" for ln in dirty_raw.splitlines())
        if dirty_raw
        else "  - (clean — work is committed)"
    )

    block = TEMPLATE.format(
        ts=datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"),
        step=step,
        title=title,
        status=status,
        branch=git("rev-parse", "--abbrev-ref", "HEAD") or "unknown",
        goal=goal,
        proof=proof,
        dirty=dirty,
        head=git("rev-parse", "--short", "HEAD") or "none",
        subject=git("log", "-1", "--format=%s") or "",
    )

    if HANDOFF.exists():
        existing = HANDOFF.read_text(encoding="utf-8")
        head, sep, rest = existing.partition("\n---\n")
        body = (
            (head + sep + "\n" + block.strip() + "\n\n" + rest.lstrip())
            if sep
            else (existing.rstrip() + "\n\n" + block.strip() + "\n")
        )
    else:
        HANDOFF.parent.mkdir(parents=True, exist_ok=True)
        body = HEADER + "\n" + block.strip() + "\n"

    HANDOFF.write_text(body, encoding="utf-8", newline="\n")
    print(f"Appended {status} block for {step} to docs/agent-handoff.md")
    print("Now fill in every TODO — especially 'Next step' and 'Verify command'.")
    print("A checkpoint with TODOs left in it is worse than none: it reads authoritative.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
