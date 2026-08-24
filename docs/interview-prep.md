# Interview prep notes

**Spoken answers, not documentation.** Lead with the sentence that matters. Script names and hook counts stay in your head for "prove it."

House rule: if it doesn't fit in ~30 seconds, it isn't an answer yet.

---

## Two agents, one out of quota

**Q. You built this across two AI coding tools. How do they not fight?**

> We don't sync the agents. We sync the repo. Chat dies; the next CLI starts cold.
>
> One rules file — `AGENTS.md`. Codex loads it at session start. Claude Code loads `CLAUDE.md`, a generated wrapper that imports `AGENTS.md`; a Git hook fails the commit if that wrapper drifts. Which step you're on comes from git, not a checklist. Where you stopped inside the step is a handoff file. `make checkpoint` fails until that file has step, files, verify command, and next action. If the session is already dead, you type those lines yourself.
>
> Limit hits: fill the handoff, commit, open the other tool on the same branch. Three Make commands — `status`, `checkpoint`, `verify`. `status` is where you are; `checkpoint` writes the cursor; `verify` runs tests and the drift checks.

**If they poke at the limits.**
Uncommitted work and `--no-verify` can still lie. `make status` warns on a dirty tree and when the handoff was written against an older commit than HEAD — it doesn't block, it tells you the cursor may be stale. That's why the last prompt before a limit is `checkpoint`, not more code.

**If they ask what these pieces are.**

- `AGENTS.md` — rules file. Codex loads it at session start.
- `CLAUDE.md` — wrapper that imports `AGENTS.md`. Claude Code loads it at session start.
- Handoff — markdown file. Mid-step cursor. Agents read it because the rules say start with `make status`, which prints the open block — or because you point them at the file.
- `make status` / `checkpoint` / `verify` — Make targets: named recipes in the repo `Makefile`. Any terminal can run them.
- `pre-commit` / `commit-msg` — Git hooks. Git runs them on commit.

**If they ask about skills or MCP.**
One implementation, two nameplates. Shared enforcement lives in Git hooks and Make.

**If they ask how Claude sees `AGENTS.md`.**
Primary docs: Claude Code loads `CLAUDE.md`. Ours imports `AGENTS.md`. Don't trust blog summaries of what each CLI loads.

**If they say prove it.** (don't lead with this)
`AGENTS.md`; generator + commit-msg + progress + checkpoint scripts; drift hook validated by corrupting `CLAUDE.md`; staleness check that caught a handoff three commits behind HEAD on first run.
