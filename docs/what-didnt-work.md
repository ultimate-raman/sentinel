# What didn't work

Every abandoned approach, written down the day it was abandoned: symptom →
diagnosis → resolution. Nothing here is embarrassing; the file exists because
this information is worth more than the working code and evaporates fastest.

---

## Defaulting missing token usage to zero — 2026-09-01

**Symptom.** `test_failed_call_without_usage_is_unknown_not_free` records a simulated
provider error without calling `usage()`. The saved input count, output count and cost are
`(0, 0, 0.0)`; the test expects unknown values and fails.

**Diagnosis.** `CallRecord` starts both counts at zero, and `_append` computes a cost
whenever a price-table entry exists. The existing failed-call test supplies counts before
raising an error, so it checks error recording but not missing usage.

**Proposed correction, not yet applied.** Represent missing counts as `None` (JSON `null`),
skip cost calculation when counts are absent, and teach the cost report to label incomplete
totals. This changes the public record fields and needs the human's explicit approval under
AGENTS.md §4. No historical ledger rows have been changed; their zeros alone cannot establish
whether usage was reported. The new test intentionally remains failing at this checkpoint.

---

## Building the toolchain PATH by string-substituting `$LOCALAPPDATA`

**Symptom.** `scripts/env.sh` added the winget package directories to `PATH`, the
directories provably existed (`ls` listed them), and `command -v uv` still
reported nothing. Only `k6` and `java` — the two tools under `C:\Program Files`
— resolved.

**Diagnosis.** Two bugs stacked. The bash substitution meant to convert
backslashes to forward slashes was not firing, so `$LOCALAPPDATA` kept its
Windows separators. That alone was survivable, since Git Bash resolves mixed
separators for `ls` and `[ -d ]` — which is exactly why the directory test passed
and hid the real problem. The real problem is that `PATH` is colon-separated, so
a drive-lettered entry splits in two at its own colon, and neither half is a
directory. The tools under `C:\Program Files` worked only because they had been
hardcoded in POSIX form.

**Resolution.** `cygpath -u` for every Windows path entering `PATH`. The lesson
generalises: on this platform a path that *tests* fine can still be unusable in a
colon-separated list, so verify with `command -v`, not with `[ -d ]`.

---

## `winget install --id Grafana.k6`

**Symptom.** `No package found matching input criteria`, while every other tool
in the same loop installed.

**Diagnosis.** The publisher prefix is `GrafanaLabs`, not `Grafana`. Guessed from
the product name rather than looked up.

**Resolution.** `winget search k6` first, then install by the exact id
(`GrafanaLabs.k6`). Thirty seconds of searching beats a plausible guess for any
package id.

---

## Assuming a fresh `winget install` means the tool is usable in the current shell

**Symptom.** winget reported all four of JDK 21, kind, Helm, and uv as already
installed with no upgrade available, yet the session could not run any of them —
which read like a broken install.

**Diagnosis.** Not broken at all. winget writes the toolchain into the
*persisted* user PATH; a process started before the install carries its inherited
environment for its whole life, and every shell it spawns inherits the stale copy
in turn.

**Resolution.** `scripts/env.sh`, sourced per session, rather than waiting for a
restart. Worth remembering the general shape: "the installer succeeded but the
tool is missing" almost always means environment staleness, not a bad install.

---

## Writing these tracking documents through a shell heredoc

**Symptom.** A single `cat <<'EOF'` block containing both this file and the
learning log died with `unexpected EOF while looking for matching quote`, and
wrote neither file — a silent all-or-nothing failure.

**Diagnosis.** Prose with nested quotes, backticks, and em dashes is hostile to
shell quoting, and the failure mode is a parse error before any command runs, so
partial progress is not even visible.

**Resolution.** Long prose files get written directly, not piped through a shell.
Heredocs stay for code and config, where the content is already shell-safe.

---

## Editing Python source via `python - <<'PY'` string replacements containing `\n`

**Symptom.** Three separate times, a scripted edit that inserted Python code containing
`"\n"` inside a string literal produced a file with a **real newline inside the literal**:

```python
    print("
  " + "=" * 66)          # SyntaxError: unterminated string literal
```

The first occurrence silently did nothing (the replacement simply failed to match, so
`make status` printed no handoff block and looked merely unimplemented). The second and
third broke the file outright.

**Diagnosis.** Escaping has to survive two layers — the heredoc and the Python string
literal — and `\n` versus `\\n` inverts depending on whether the replacement string is
raw, which is easy to get wrong and gives no warning when you do. Worse, the *failure
modes differ*: a mismatched search string fails silently, while a mangled replacement
fails loudly. The silent one cost the most time, because it looked like a feature that
had not been written rather than an edit that had not applied.

**Resolution.** Scripted find-and-replace is fine for plain config, but any Python
containing escape sequences gets edited with a direct file edit instead. The wider rule
is the useful one: **prefer the tool that fails loudly.** A silent no-op edit is the most
expensive kind of bug, because nothing points at it.

---

## Building the repo skeleton from the plan's *references* to the spec instead of the spec

**Symptom.** F1 and F3 were built while `docs/SPEC.md` was not in the repository, by
harvesting every path and `make` target that `GRANDPLAN.md` happened to mention. When the
spec was finally added, the tree and the Makefile both diverged from §3 and §17: six MCP
directories were named `mcp/k8s` rather than `mcp/k8s_server`, `faults/catalog` had been
created as `faults/manifests`, `knowledge/` had a single `corpus/` instead of `runbooks/`
and `postmortems/`, and `app/`, `finetune/`, `eval/ablations/` and `baselines/results/` were
missing entirely. Seven `make` targets in §17 — `mcp-up`, `generate-corpus`, `ingest`,
`memory-clear`, `features-extract`, `api`, `web` — had no stub.

**Diagnosis.** A derived document only cites what it needs for its own argument. GRANDPLAN
names `faults/schema.py` because a step builds it, and never names `app/web/` because no
step in the ladder touches it until Phase 6. Reconstructing a layout from citations
therefore produces something that looks complete and is silently missing whatever the
deriving author had no reason to mention. Nothing errored; the tree simply drifted.

**Resolution.** `docs/SPEC.md` committed as the read-only source document, and the drift
reconciled in both directions — directories renamed to §3, missing ones created, and the
§17 target list diffed against the Makefile *programmatically* rather than by eye. The
check is worth keeping as a habit: parse the spec, parse the Makefile, print the set
difference. Reading two lists side by side is exactly the task humans are worst at.

**The general lesson**, and it applies well beyond a directory tree: when a plan derives
from a source, put the source in the repo before building from the plan. Otherwise the
first artifact is built against a lossy summary, and the loss is invisible.

---

## Docstrings as scratch space — P0.2, 2026-08-25

**Symptom.** `TriageResult`'s docstring was written as a note to the next agent, explaining
that its fields were derived from the §6.2 topology box rather than quoted from §6.4, and
pointing at GRANDPLAN §2. Running the step's own proof (`uv run python -m agent.schemas`)
printed that note back inside the emitted JSON Schema as `"description"`. Measured: 404 of
`TriageResult`'s 1036 schema bytes — 38% — were internal build commentary.

**Diagnosis.** Pydantic promotes a class docstring into the emitted schema. At an ordinary
code boundary a docstring is free; at an LLM boundary the schema *is the prompt*, so a
docstring is billed on every call and read by the model as documentation. The failure was
silent in both directions — the tests passed, the schema was valid, and nothing would have
surfaced it except printing the artifact and looking at it. Worse than the cost: this is the
schema §2.4 gates the routing table on, so noise in its description would have perturbed the
P0.4 conformance numbers with no trace of why.

**Resolution.** Agent-facing prose moved to `#` comments, which are not emitted; docstrings
rewritten as one model-facing sentence each. `TriageResult` 1036 → 678 bytes. The rule is
enforced by `test_docstrings_are_model_facing_not_agent_facing`, which fails on any emitted
description over 120 chars or containing `SPEC.md`, `GRANDPLAN`, `§`, `P0.`, `TODO` or
`DERIVED` — a rule with no test would have rotted the first time someone jotted a note.

**The general lesson.** When an artifact is generated *from* your source code and sent
somewhere, run the generator and read the output before believing the tests. Green tests
proved the schema was correct; only printing it showed what was in it.

---

## Editing repo files with Python on Windows — P0.2, 2026-08-25

**Symptom.** Long prose edits to `GRANDPLAN.md`, `STATUS.md` and `agent-handoff.md` were made
with a small Python script using `pathlib.Path.write_text()`. Every edit was correct. But
`git diff --stat` reported **933 insertions and 911 deletions** on `GRANDPLAN.md` for what was
a 22-line addition, and 199 changed lines on the append-only handoff file. `git diff
--ignore-all-space` showed the truth: 22 insertions, 0 deletions.

**Diagnosis.** This repo is LF throughout, with no `.gitattributes` and `core.autocrlf=false`.
Python's text mode on Windows translates `\n` to `\r\n` on *write*, regardless of what the
file had before. So every line of every file touched that way was rewritten. Nothing errored,
the content was right, tests passed, and `make verify` was green — the only visible symptom
was a diff stat that nobody is required to look at. The real cost is `git blame`: a file whose
every line changed in one commit has lost its authorship history, and on `agent-handoff.md`
that directly violates the append-only rule in AGENTS.md §4.

**Resolution.** Rewritten as bytes — `p.write_bytes(p.read_bytes().replace(b'\r\n', b'\n'))` —
and the offending commit amended before it was pushed, so the damage never entered history.
Diffs went from 933/911 to 22/0. Shell heredocs (`cat >> file <<'EOF'`) do **not** have this
problem and are the safer default for appending prose here. If Python must be used, pass
`newline="\n"` explicitly or work in binary.

**Not yet done:** a `.gitattributes` with `* text=auto eol=lf` would make this structurally
impossible rather than a thing each agent must remember. That is a repo-wide config change and
was deliberately not made under a P0.2 commit — it is a one-line task for whoever picks it up.

**The general lesson.** `make verify` checks whether the content is correct. It does not check
whether the *diff* is sane. On any commit touching a file you did not create, read
`git diff --stat` before committing: a rewrite masquerading as an edit looks identical to a
clean edit from inside the editor, and identical to a passing test suite.

---

## Two spellings of the same file — AGENTS.md §0 session, 2026-08-25

**Symptom.** Writing `AGENTS.md` §0, a scratch file was saved to the path the shell (Git Bash)
reported: `/c/Users/RAMANA~1/AppData/Local/Temp/.../scratchpad/section0.md`. A follow-up Python
script tried to read that exact string and got `FileNotFoundError` — for a file that
demonstrably existed, one command earlier, at that exact location.

**Diagnosis.** This machine runs two path dialects at once and neither one is wrong. Git Bash
is a POSIX-flavoured shell, so it maps the C: drive to `/c/...` and every `ls`, `cat`, `cd`
in that shell understands it. But the `python` on PATH is a native Windows build, and Windows
paths are `C:\Users\...` (or the forward-slash-tolerant `C:/Users/...`) — it has never heard
of `/c/`. Same file. Two names. Whichever tool you hand the wrong dialect to reports the file
as simply not existing, which reads exactly like a typo and nothing like a translation problem.

**Resolution.** Rewrote the path in Windows form (`C:/Users/...`) before handing it to Python,
and it worked immediately. General rule for this environment: **bash commands get `/c/...`
paths; anything invoked as a Python subprocess gets `C:/...` paths** — don't assume a path
that worked in one tool will work verbatim in the other.

**The general lesson.** On a mixed Windows/Git-Bash box (ADR-002's whole reason for existing),
"file not found" is not always a location problem — it can be a *dialect* problem, and the fix
is a spelling change, not a search.

---

## Four providers, to avoid spending $15 — P0.3, 2026-08-25

**What was tried.** ADR-006 split the project across provider boundaries to keep development
free: Gemini + Groq + Cerebras + Ollama for all building and iteration, then OpenAI + Anthropic
for the one final scored run. It was written carefully, argued through its own alternatives
section, and accepted. It survived about a day.

**Symptom.** It did not fail — it was *abandoned mid-implementation*, one unit into
`sentinel/common/llm.py`, when the work it implied was written down plainly for the first time:
four adapters, four different schema-enforcement mechanisms, and a conformance spike (P0.4,
P0.5) whose entire deliverable was a table describing which cheap models mangle our schemas.

**Diagnosis.** Two separate errors, and the second is the one worth remembering.

The first: *characterising how cheap models fail is not a finding.* It is a well-known property
of cheap models. The spike would have consumed a meaningful slice of the project to produce
something no reviewer would credit — and all of it to avoid spending roughly $15.

The second, and the real one: **two orthogonal things had been conflated.** Multi-provider had
been justified partly on cost tiering — cheap model for triage, capable one for ranking. But
tiering does not require multiple providers at all. Flash-Lite → Flash → Pro *inside one family*
delivers the routing ablation identically. Once that justification was removed, exactly one
requirement was left that genuinely forces a second provider: SPEC §8.4's family separation for
the judge. That is methodology, not cost — and it sets the count at two, not four.

A third assumption fell with them: that "free" and "paid" must mean different *vendors*. Both
APIs now in use have a free and a paid tier on the same endpoint, so the switch is billing.

**Resolution.** [ADR-007](decisions/ADR-007-one-api-per-role.md) supersedes ADR-006. Two
providers: Gemini for the whole main path, Groq for the judge and nothing else. ADR-006 was
marked superseded with its reasoning left **unedited** — two of its arguments survived (free
tiers are rate-limited rather than priced; `run_tier` must be stamped on every record) and the
record of why the rest was wrong is worth more than a tidy document.

**The general lesson.** When a design commits you to building measurement apparatus, check what
question the apparatus answers. "Which provider handles our schemas best?" is comparison
shopping — it only has an answer if you build the thing that answers it. "Do our schemas work on
the API we chose?" is answered by a ten-minute schema edit. Same subject, wildly different cost,
and the wrong one had been sitting in an accepted ADR for a day without anyone noticing.

---

## The model ids in `prices.py` cannot be called (2026-08-26, P0.3)

**What was tried.** The first live Gemini call used `gemini-2.5-flash-lite` — chosen because it
is the cheapest row in `sentinel/common/prices.py`, which names `gemini-2.5-pro`,
`gemini-2.5-flash` and `gemini-2.5-flash-lite`.

**What happened.** `404 NOT_FOUND` — *"This model models/gemini-2.5-flash-lite is no longer
available to new users. Please update your code to use models/gemini-3.5-flash-lite."* The model
is nonetheless listed by `client.models.list()` on the same key.

**Diagnosis.** Two distinct mistakes, and only the first is Google's.

The listing endpoint returns the model catalogue; entitlement to call a model is a property of
the account, and a key issued after a model's new-user cutoff cannot call it even though it
still appears. So a listing is not a callability check, and code that selects a model by
scanning one selects from the wrong set.

The second is ours: `prices.py` was written as a price table and quietly became the project's
list of *which models exist*. Nothing verified that its rows were reachable, because until this
call nothing had ever called one. A price table whose keys nobody can invoke prices nothing.

**Widened by probing the rest.** Calling every candidate rung, rather than only the one that
failed, turned one dead model into three and produced a second finding the single failure had
hidden: **`404`, `429` and `503` mean three different things and only one is permanent.** All of
`gemini-2.5-*` returns 404 — the account may never call it. Both Pro rungs return 429 — the
model exists, this tier has no quota. `gemini-3.7-flash` returns 503 — busy. A reasonable person
reading only "the model didn't work" would have retired a family that is merely under load, and
would have concluded the Pro tier was unavailable when it is only unpaid.

**Resolution.** The adapter is fine and needed no change — `gemini-3.5-flash-lite` works, and
the 404 correctly propagated instead of being classified as a schema rejection. Left open, not
silently patched: the three `gemini-2.5-*` rows and the Flash-Lite/Flash/Pro tiering that
ADR-007 and SPEC §10 both name are written against a family this account cannot reach. That is
a spec-level question about which family the main path runs on, so it belongs to a decision and
an ADR, not to a find-and-replace inside a step about transport. Recorded in `STATUS.md`.

**The general lesson.** A constant that has never been executed is a guess with good formatting.
These had survived a `make verify` and several sweeps precisely because a price table is data,
and data is not exercised by tests that only check the code around it.

## P0.3 — shell override reached WSL instead of Git Bash — 2026-08-31

**Symptom.** Verification launched with the tool's `shell` override failed with a WSL
`execvpe(/bin/bash)` error before Python or checkpoint code ran.
**Diagnosis.** This was a command-launch failure, not a failed assertion about the Groq client;
the exact reason the override reached WSL was not investigated.
**Resolution.** Abandoned that invocation and called `C:\Program Files\Git\bin\bash.exe`
explicitly from PowerShell, then sourced `scripts/env.sh`, as at session start: the client
checks and checkpoint scaffold both ran successfully without changing the environment.

**Formatting follow-up.** The first `make verify` passed 54 tests and lint but rejected mixed
LF/CRLF line endings inserted by the patch in `llm.py`; Ruff normalized that file, and the
documentation edits were aligned with their original endings while preserving unchanged
lines, including the older handoff blocks, byte for byte.

**Recurrence during the completion unit (2026-08-31).** The shell override again reached WSL;
explicit Git Bash worked. The checkpoint scaffold then rewrote older handoff line endings,
showing hundreds of changed lines for one added block. Restored the history's original bytes
and kept only the new block; this is a file-writing issue, not a change to the recorded work.
The first restoration attempt stopped on pre-existing mixed endings in the learning log;
preserving each unchanged line individually resolved it without normalizing history.

## Interview answers became progress reports — 2026-08-31

The human rejected three answers that mixed status updates, dramatic anecdotes, and weak
evidence with too little explanation. Replaced them with cost calculation and its limits,
failure-specific retry decisions, and model pinning as experiment control; removed the
matching-503 inference. Updated AGENTS.md's notes guidance at the human's explicit request.

**Follow-up — 2026-09-01.** The schema answer first overloaded the reader with API details,
then replaced them with "supported schema rules" without naming the rules. Existing sections
also repeated or contradicted the explanation. Named required fields, data types and allowed
values, merged overlapping explanations, and strengthened the existing notes instructions:
search first, revise in place, check concrete wording and consistency before presenting.
