#!/usr/bin/env python3
"""Derive project progress from git history, so it cannot fall behind.

**The problem this solves.** `PROGRESS.md` and `docs/STATUS.md` are hand-maintained,
and a hand-maintained file goes stale the first time anyone -- human or agent --
finishes a session without running the checklist. That has already happened in
this repo. Any answer to "where did I get to?" that depends on someone having
remembered to write it down is not an answer you can rely on after a month away
or a change of tool.

Git history does not have that problem. Every step's work lands in a commit whose
subject is prefixed with the step ID (`P1.6: metrics instrumentation`), which a
commit-msg hook enforces (`scripts/check_commit_msg.py`). So the set of completed
steps is *derivable*, and this script derives it.

    python scripts/progress.py --status   # live session-start summary
    python scripts/progress.py            # regenerate PROGRESS.md from git
    python scripts/progress.py --check    # is the committed snapshot current?

`--status` reads only git and GRANDPLAN.md, so it is correct even if every
hand-written document in the repo is stale.

**What this does NOT claim.** "Derived" is not the same as "cannot be wrong".
Three things defeat it, and `--status` warns about the one it can see:

  1. **Uncommitted work is invisible.** The most common case by far -- hence the
     loud dirty-tree warning.
  2. **`git commit --no-verify`** skips the commit-msg hook, so a subject can
     land without a step ID and tick nothing.
  3. **Rewritten history** (rebase, amend, force-push) changes what is derivable.

And a tick means the step was *committed*, which the project defines as requiring
its Proof line to have passed. The script cannot verify the proof actually ran --
it reports what was claimed, attributably, with a SHA. That is strictly more than
an unticked checkbox tells you, and it is honest about which of the two it is.

Stdlib only: this runs under bare `python` from hooks and Make, with no venv.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from checkpoint import latest_open, step_details

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "docs" / "GRANDPLAN.md"
PROGRESS = ROOT / "PROGRESS.md"
HANDOFF = ROOT / "docs" / "agent-handoff.md"

PHASE_RE = re.compile(r"^## (Phase [^\n]+)$", re.M)
STEP_RE = re.compile(r"^\*\*([A-Z0-9.]+) · ([^*]+)\*\*$", re.M)


def git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def load_steps() -> list[tuple[str, str, str]]:
    """Return [(phase, step_id, title)] in ladder order."""
    text = PLAN.read_text(encoding="utf-8")
    events: list[tuple[int, str, object]] = []
    for m in PHASE_RE.finditer(text):
        events.append((m.start(), "phase", m.group(1)))
    for m in STEP_RE.finditer(text):
        events.append((m.start(), "step", (m.group(1), m.group(2).strip())))
    events.sort(key=lambda e: e[0])

    out: list[tuple[str, str, str]] = []
    phase = "(unphased)"
    for _, kind, payload in events:
        if kind == "phase":
            phase = payload  # type: ignore[assignment]
        else:
            sid, title = payload  # type: ignore[misc]
            out.append((phase, sid, title))
    return out


def completed_steps() -> dict[str, tuple[str, str]]:
    """Map step_id -> (short_sha, subject) for every step with a commit."""
    log = git("log", "--format=%h\x1f%s")
    done: dict[str, tuple[str, str]] = {}
    for line in log.splitlines():
        if "\x1f" not in line:
            continue
        sha, subject = line.split("\x1f", 1)
        m = re.match(r"^([A-Z][A-Z0-9.]*)\s*:", subject)
        if m:
            done.setdefault(m.group(1), (sha, subject))
    return done


def render_progress(steps, done) -> str:
    lines = [
        "# PROGRESS",
        "",
        "> **Generated — do not hand-edit.** Regenerate with `make progress`.",
        ">",
        "> Steps are ticked from **git history**, not by hand: a step counts as done when a",
        "> commit subject is prefixed with its ID, which `scripts/check_commit_msg.py`",
        "> enforces. That is why this file does not drift from the code the way a",
        "> hand-ticked list does.",
        ">",
        "> It is *derived*, not infallible. Uncommitted work is invisible, `--no-verify`",
        "> bypasses the commit-msg hook, and rewritten history changes what is derivable.",
        "> `make status` warns on a dirty tree for exactly this reason.",
        ">",
        "> A tick means the step was committed — and the project defines a step as done only",
        "> when its Proof line has passed. It records what was claimed, with a SHA to check.",
        "",
    ]
    phase = None
    for ph, sid, title in steps:
        if ph != phase:
            phase, _ = ph, lines.append("")
            lines += [f"## {ph}", ""]
        if sid in done:
            sha, _ = done[sid]
            lines.append(f"- [x] **{sid}** — {title}  `{sha}`")
        else:
            lines.append(f"- [ ] **{sid}** — {title}")

    n_done = sum(1 for _, sid, _ in steps if sid in done)
    lines += ["", "---", "", f"{n_done} of {len(steps)} steps have a commit."]
    return "\n".join(lines) + "\n"


def print_status(steps, done) -> None:
    by_phase: dict[str, list[str]] = {}
    for ph, sid, _ in steps:
        by_phase.setdefault(ph, []).append(sid)

    print("=" * 68)
    print("  SENTINEL — derived from git, not from any hand-written file")
    print("=" * 68)

    n_done = sum(1 for _, sid, _ in steps if sid in done)
    print(f"\n  {n_done} of {len(steps)} steps committed\n")

    for ph, sids in by_phase.items():
        d = sum(1 for s in sids if s in done)
        bar = "#" * d + "." * (len(sids) - d)
        state = "done" if d == len(sids) else ("not started" if d == 0 else "in progress")
        print(f"  {ph[:40]:<42} [{bar:<22}] {d}/{len(sids)} {state}")

    nxt = [(sid, t) for _, sid, t in steps if sid not in done]
    if nxt:
        print("\n  Next uncommitted steps:")
        for sid, title in nxt[:3]:
            print(f"    {sid:<7} {title}")

    print("\n  Recent commits:")
    for line in git("log", "--format=  %h  %ad  %s", "--date=short", "-8").splitlines():
        print(line)

    tag = git("describe", "--tags", "--abbrev=0")
    print(f"\n  Branch:   {git('rev-parse', '--abbrev-ref', 'HEAD')}")
    print(f"  Last tag: {tag or '(none yet)'}")

    dirty = git("status", "--porcelain")
    if dirty:
        print(f"\n  !! WORKING TREE DIRTY — {len(dirty.splitlines())} file(s) uncommitted.")
        print("     This view is derived from COMMITS, so none of the work below is")
        print("     reflected in it. Do not start something new on a tree left dirty by")
        print("     an unfinished run — continue it, or report it.")
        for line in dirty.splitlines()[:10]:
            print(f"       {line}")
    else:
        print("  Working tree: clean")
    print_current_step(steps, done)
    print_handoff()
    print("  Read next: docs/STATUS.md (blockers, open questions, human-gated items)")
    print()


def print_current_step(steps, done) -> None:
    """Print the current step in full -- and only that one.

    An agent should not have to read a 67 KB ladder to learn what it is doing.
    The current step is the one named by the OPEN handoff block if there is one,
    otherwise the first step with no commit.
    """
    current = None
    block = latest_open()
    if block:
        m = re.search(r"\]\s*([A-Z0-9.]+)\s*—", block.splitlines()[0])
        if m:
            current = m.group(1)
    if current is None:
        current = next((sid for _, sid, _ in steps if sid not in done), None)
    if current is None:
        return

    title, build, proof = step_details(current)
    print("\n  " + "=" * 66)
    print(f"  CURRENT STEP — {current}: {title}")
    print("  " + "=" * 66)
    for label, body in (("Build", build), ("Proof", proof)):
        print(f"    {label}:")
        words, line = body.split(), "     "
        for w in words:
            if len(line) + len(w) > 76:
                print(line)
                line = "     "
            line += " " + w
        if line.strip():
            print(line)
    print("  " + "=" * 66)


def print_handoff() -> None:
    """Show the open mid-step resume block, if there is one.

    Git says which *steps* are done. This says what was happening **inside** the
    one in progress -- which is what a session resumed after a quota reset, in a
    different tool, with no prior chat, actually needs first.
    """
    if not HANDOFF.exists():
        return
    text = HANDOFF.read_text(encoding="utf-8")
    blocks = [b for b in re.split(r"^(?=## \[)", text, flags=re.M) if b.startswith("## [")]
    open_block = next(
        (b for b in blocks if re.search(r"\b(OPEN|BLOCKED)\s*$", b.splitlines()[0])), None
    )
    if open_block is None:
        print("\n  No OPEN handoff block — nothing was left mid-step.\n")
        return

    lines = open_block.strip().splitlines()
    print("\n  " + "-" * 66)
    print("  IN PROGRESS — from docs/agent-handoff.md")
    print(f"  {lines[0].lstrip('# ')}")
    print("  " + "-" * 66)
    for key in ("Next step", "Verify command", "Last error / blocker", "In scope"):
        for ln in lines:
            if ln.startswith(f"- **{key}:**"):
                body = ln.split(":**", 1)[1].strip()
                print(f"    {key + ':':<23}{body[:130]}")
                break

    # A block written before later commits landed may describe a world that no
    # longer exists. Cheap to detect, and the failure is otherwise silent.
    m = re.search(r"HEAD at checkpoint:\*\*\s*`([0-9a-f]+)`", open_block)
    if m:
        recorded, head = m.group(1), git("rev-parse", "--short", "HEAD")
        if head and not head.startswith(recorded) and not recorded.startswith(head):
            behind = git("rev-list", "--count", f"{recorded}..HEAD") or "?"
            print(
                f"\n    !! STALE: block was written at {recorded}, HEAD is now {head}"
                f" ({behind} commit(s) later)."
            )
            print("       Re-read it against the current tree before trusting the next step.")
    print("  " + "-" * 66 + "\n")


def main(argv: list[str]) -> int:
    steps = load_steps()
    done = completed_steps()

    if "--status" in argv:
        print_status(steps, done)
        return 0

    expected = render_progress(steps, done)
    actual = PROGRESS.read_text(encoding="utf-8") if PROGRESS.exists() else None

    if "--check" in argv:
        if actual != expected:
            print(
                "PROGRESS.md is stale relative to git history.\nRegenerate with: make progress",
                file=sys.stderr,
            )
            return 1
        print("PROGRESS.md matches git history.")
        return 0

    PROGRESS.write_text(expected, encoding="utf-8", newline="\n")
    n_done = sum(1 for _, sid, _ in steps if sid in done)
    print(f"PROGRESS.md regenerated — {n_done}/{len(steps)} steps committed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
