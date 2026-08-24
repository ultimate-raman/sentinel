# What didn't work

Every abandoned approach, written down the day it was abandoned: symptom →
diagnosis → resolution. Nothing here is embarrassing; the file exists because
this information is worth more than the working code and evaporates fastest.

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
