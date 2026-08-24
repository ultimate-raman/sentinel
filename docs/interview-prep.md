# Interview prep notes

Learnings from *building* the project, written up as answers. Distinct from
[`interview-defense.md`](interview-defense.md), which is the spec's §16 and covers the
Sentinel system itself.

**House style: short.** Question, answer in a few sentences, the artifact that proves it,
the honest limitation. If an entry needs more than a screen, it belongs in `docs/` and this
gets a pointer.

---

## 1. Keeping multiple AI coding agents in sync

**Q. You built this across two AI coding harnesses. What stops them contradicting each other?**

The repo is the memory; chat is disposable. Any session may be a different tool with zero
prior context, and ending mid-step is normal, not exceptional. So every convention that
mattered got replaced with a check:

| Convention that failed | Mechanism that replaced it |
|---|---|
| Keep per-tool instruction files in sync by hand | One authored `AGENTS.md`; `CLAUDE.md` generated; pre-commit fails on drift |
| Tick a progress list at session end | Progress derived from git; a commit-msg hook enforces step IDs and validates them against the plan |
| Remember to write a handoff before quitting | `make checkpoint` fails while any field still says TODO |
| Re-read the docs to find where you were | `make status` prints the current step and the open handoff, derived live |

The interface is three commands: `status`, `checkpoint`, `verify`.

**Proof:** `AGENTS.md`; `scripts/{sync_agent_docs,check_commit_msg,progress,checkpoint}.py`;
12 pre-commit hooks. The drift check was validated by corrupting `CLAUDE.md` and watching it
fail; the staleness check caught a handoff block 3 commits behind HEAD on its first run.

**Concede:** derived is not infallible. Uncommitted work is invisible, `--no-verify` bypasses
the commit-msg hook, and rewritten history changes what is derivable. `make status` warns on
the first. Blockers and the learning log stay human judgement — not derivable, so not
enforceable.

**The line worth remembering:** *"remember to X" is a bug report.* Four times this project
answered it by making X mechanical — the price-table `UNKNOWN` path, the `run_tier` stamp,
the generated wrapper, the checkpoint gate.

---

## 2. Trusting AI tools about AI tools

**Q. The tooling changes monthly. How do you avoid building on something false?**

I committed "Claude Code reads `AGENTS.md` natively" as fact. It came from a blog summary.
Primary docs say the opposite — *"Claude Code reads `CLAUDE.md`, not `AGENTS.md`"* — and
prescribe the import bridge I had, by luck, already built. Cost: a wrong claim living in the
repo's own contract file.

Rule since: for anything version-dependent, cite primary docs or mark it unverified. Free-tier
quotas and model prices get the same treatment — recorded with a date, re-checked at the step
that depends on them, never trusted from memory.

**Concede:** this slows things down, and I only adopted it after being wrong once.
