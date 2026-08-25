# The session contract — how it's actually followed

Reference note, not a log entry. Explains the *mechanism* behind `AGENTS.md` §1: why two AI
harnesses with zero shared memory stay in sync on this repo, and — the part that's easy to get
wrong — which pieces of that are actually enforced versus merely written down. Read once for
onboarding; `AGENTS.md` and `docs/environment.md` are authoritative if this ever disagrees with
them. A visual companion with flowcharts covering the same material is at
`docs/session-contract.html` — open it directly in a browser (needs internet on first load, for
the fonts and the diagram renderer).

**The one-liner:** chat is disposable, the repo is the memory — and only *some* of the repo's
rules are backed by a script. The rest work because whoever is reading them chooses to comply.

---

## Two different kinds of "followed"

Everything in this repo's process falls into exactly one of two buckets. Conflating them is the
mistake to avoid.

| Kind | Example | What actually stops a violation |
|---|---|---|
| **Mechanically enforced** | Commit format, secrets scanning, a handoff block left with `TODO` fields | A script exits non-zero and the action is rejected |
| **Plain trust** | §0's teaching pace, "ask before committing," "don't widen scope" | Nothing technical — the agent reading `AGENTS.md` has to actually comply |

The project's own rule for sorting a new requirement into one bucket or the other: **if it can be
checked by a machine, it becomes a hook or a `scripts/*.py` check — no exceptions.** If it can't
(judgment calls, explanation quality, pacing), it stays as prose, because dressing it up in
anything fancier wouldn't make it any more enforceable — it would just be harder to find.

## How the instructions even reach an agent

No skill, no tool, no plugin does this. It is a built-in feature of each harness, and nothing
more:

- **Claude Code** reads `CLAUDE.md` automatically, before the conversation starts. `CLAUDE.md` is
  a one-line generated wrapper that `@`-imports `AGENTS.md`, so the *content* an agent gets is
  identical either way.
- **Codex** reads `AGENTS.md` directly — it is the format that CLI was built to look for.

Both are session-start behaviors of the CLI itself, unrelated to this repo. Delivery is
automatic; **compliance is not.** Once the text is in context, an agent follows it the same way
it follows any other instruction — because it's a capable reader choosing to, not because
anything blocks it from doing otherwise.

## Why the hooks can't be replaced by "an AI tool" instead

A tempting-sounding upgrade — wrap git operations in a custom tool the agent must call, or ship
this whole contract as a Claude Code Skill — would actually be a *downgrade*, for two reasons:

1. **A git hook fires no matter what.** It intercepts at the git level, so it runs whether the
   commit came from a terminal, a GUI, a human, or any AI tool. A custom "commit tool" only fires
   if whoever's driving chooses to call it instead of running `git commit` directly — strictly
   weaker.
2. **A Skill is Claude Code-only.** The entire reason `AGENTS.md` exists instead of writing this
   once into `CLAUDE.md` is so the same rules work for Codex too, with zero per-tool
   integration. A Skill would quietly undo that.

So the hooks stay hooks — plain, boring, tool-agnostic — and the judgment-based rules stay prose,
because neither one benefits from being "more hi-fi."

## The commit-message schema

Only the **first line** of a commit is ever machine-read — never the body, never the diff.

```
<label>: <what happened>
```

| Label | Meaning | Ticks a step in `PROGRESS.md`? |
|---|---|---|
| `P0.3:` — a real step ID from `docs/GRANDPLAN.md` | This step is finished, its Proof line passed | Yes |
| `wip:` | Real progress, not finished | No |
| `ADR-NNN:` | Records *why* a hard-to-reverse decision was made a certain way — a paper trail, not a step | No |
| `docs:` `chore:` `test:` `fix:` `refactor:` `meta:` | Unrelated to any step | No |

Confirmed directly against `scripts/progress.py`'s matching pattern: `ADR-006` and `wip: P0.3
...` are both accepted by the `commit-msg` hook, and both fail the step-detection regex, so
neither ticks anything. That's deliberate — neither one is a finished step.

## The handoff note — written on the way out, only read on the way in

`docs/agent-handoff.md` is a shift-change log, not a to-do list. Direction matters:

- The session that is **stopping** writes it, and `make checkpoint`'s verify path refuses to
  report success while any field still says `TODO` — a real, mechanical block.
- The session that **starts next** only reads it. Nothing technically stops that session from
  ignoring it and starting something unrelated — `AGENTS.md` §4 states "never start a second
  step while a handoff item is OPEN" as a rule, not a second hook, because the only enforcement
  left to add would be *another* trust-based instruction, not a stronger one.

See `docs/environment.md` → **Session commands** for the exact read/write/blocks-on table for
`make status`, `make checkpoint`, `make progress`, and `make verify` — not repeated here to avoid
two copies of the same fact going stale independently.

## The one honest limit

Every hook checks that a label is *spelled correctly* — a real step ID, a complete note, no
secret-shaped text. None of them check that the work behind the label is *true*. A commit could
use the real ID of the project's last step, attach a change that does nothing, and the hook would
accept it — the ID exists in the ladder, and that's all it checks. The failure mode is one wrong
checkmark next to a real, inspectable SHA, never data loss or corruption; `PROGRESS.md` records
what was *claimed*, not what was *verified*. Trusting the Proof line was actually run stays,
deliberately, a human's job.
