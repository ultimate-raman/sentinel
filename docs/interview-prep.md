# Interview prep notes

**Spoken answers, not documentation.** Lead with the sentence that matters. Artifact lists,
script names and hook counts stay in your head for "prove it" — leading with them answers a
question nobody asked.

House rule: if it doesn't fit in ~30 seconds of speech, it isn't an answer yet.

Project-substance questions (accuracy, calibration, leakage) live in
[`interview-defense.md`](interview-defense.md). This file is what *building* it taught.

---

## Two agents, one out of quota

**Q. You built this across two AI coding tools. How do they not fight?**

> We don't sync the agents. We sync the repo. Chat dies; the next CLI starts cold.
>
> One rules file — `AGENTS.md`. Claude Code only gets a generated one-line import in
> `CLAUDE.md`, and a git hook fails the commit if that wrapper drifts. The current step
> comes from git, not a checklist. The mid-step cursor is a handoff file, gated by
> `make checkpoint`.
>
> Limit hits: fill the handoff, commit, open the other tool on the same branch. Three
> commands — `status`, `checkpoint`, `verify`.

**If they poke at the limits.** Uncommitted work and `--no-verify` can still lie. That's why
`status` warns, and why the last prompt before a limit is `checkpoint`, not more code.

**If they ask about skills or MCP.** One implementation, two nameplates. Shared enforcement
lives in git hooks and make, not in each vendor's hook API.

**If they say prove it.** `AGENTS.md`; the generator, commit-msg, progress and checkpoint
scripts; a drift hook validated by corrupting `CLAUDE.md`; a staleness check that caught a
handoff block 3 commits behind HEAD on its first run. Hold this back.

**Only if they ask how you validate tooling claims.** Don't trust secondary posts on what
each CLI loads — I shipped "Claude Code reads `AGENTS.md`" from a blog summary; the primary
docs say the opposite.
