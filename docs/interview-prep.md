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

---

## The schema is the prompt

**Q. You're using Pydantic for structured output. What's the non-obvious part?**

> That the schema isn't validation you run afterwards — it's the grammar the model is forced to decode into. So the question for every constraint is whether it *reaches the provider*, not whether Pydantic enforces it.
>
> Our evidence objects cap `observation` at 400 characters. If that cap only fired on the response, we'd have already paid for the tokens we're rejecting — four investigators fan out in parallel into an additive reducer, so context growth is unbounded by construction and the cap is the only thing forcing summarization. So the tests assert `maxLength: 400` is present in the emitted JSON Schema, not just that a long string raises.
>
> Same reasoning made root-cause class a closed 13-member enum. As a string, a model inventing a plausible-sounding class gives you a confident, unfalsifiable wrong answer. As an enum it's a parse error you can count — the hallucination rate falls out of the conformance run for free.

**If they push on Literal vs Enum.**
They don't serialize the same. A `Literal` inlines as `enum` in the property; a Python `StrEnum` emits a `$ref` into `$defs`. `$ref` resolution is the thinner, more variable path across providers. So we used `Literal` for the small fixed sets with no behaviour attached, and kept the enum only where the vocabulary is genuinely shared with the fault catalog and the scorer — and if one schema fails conformance on a weaker provider, that's the first thing we'd look at.

**The mistake worth telling them about.**

> I put a note to the next engineer in a model's docstring — where the fields came from, which spec section. Then I actually printed the schema, and there it was as the `description`. Pydantic promotes docstrings into the emitted schema, so that note was 38% of that schema's payload, billed on every call, being read by the model as documentation. And it was the one schema our provider-routing decision was gated on, so it would have quietly skewed the number we were about to make a decision from.
>
> Rule now: docstrings are model-facing, `#` comments are agent-facing, and a test fails the build if a description exceeds 120 characters or mentions a spec section. The broader lesson is that green tests told me the schema was *correct*; only printing it told me what was *in* it.

**If they ask "does the schema actually stop the model, or just ask nicely?"**

> Neither, cleanly — and that gap is worth knowing rather than glossing over. Providers only
> hard-enforce a subset of JSON Schema keywords. `maxLength: 400` in the schema is more like a
> sign on the door than a wall: it tells the model the rule and shapes its output, but it's
> Pydantic's own check on the response that actually guarantees the cap holds. So the honest
> claim is "advisory going in, enforced coming back" — and measuring exactly where each
> provider's advisory-vs-enforced line sits is a chunk of what the Phase 0 conformance spike is
> for, instead of just assuming the schema is a contract.
