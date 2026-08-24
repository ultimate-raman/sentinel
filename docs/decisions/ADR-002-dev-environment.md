# ADR-002: Build on Git Bash with Windows-native binaries, not WSL2

**Status:** accepted
**Date:** 2026-08-24
**Step:** F0

## Context

Sentinel targets Linux containers on Kubernetes but is built on a Windows 11
workstation. The grand plan flagged this as a decision that must be made in F0
and never revisited: kind, Helm, and the Makefile all behave more like their
upstream documentation under WSL2, and a mid-project switch costs about a day.

Measured state at decision time:

- WSL2 is enabled (`wsl --status` reports default version 2) but **no distribution
  is installed**, and no `docker-desktop` distro exists either. Taking the WSL
  route meant `wsl --install`, an elevation prompt, and probably a reboot.
- Docker Desktop 4.87.0 had been installed the same day and had never completed
  its first run.
- The repository lives at `C:\Elysium\Sentinel` on NTFS.
- The build is agent-assisted: much of the work is driven by tools that execute
  in a Git Bash or PowerShell process on the Windows side.

That last point is the one the upstream documentation does not account for.

## Decision

Build in **Git Bash with Windows-native binaries**. The repository stays on NTFS
at `C:\Elysium\Sentinel`. JDK 21, kind, Helm, uv, k6, and GNU make are installed
as Windows executables via winget; kind runs its nodes on Docker Desktop's Linux
backend, so the *cluster* is still genuine Linux even though the tooling is not.

Two supporting decisions fall out of it:

- `scripts/env.sh` is sourced at session start. winget writes the toolchain into
  the persisted user PATH, but any shell started before the install inherits a
  stale environment, and a raw `C:\...` entry in a POSIX `PATH` splits on its own
  drive-letter colon -- so the script uses `cygpath -u`.
- `JAVA_HOME` is pinned **per project**, not globally. The machine-level
  `JAVA_HOME` is JDK 21, but a user-level `JAVA_HOME` pointing at
  `C:\Software\Java\jdk-17` overrides it, and Maven would silently build on 17.
  Changing a global that other projects may depend on is the wrong fix.

## Consequences

**Easier.** Tools that edit and search the repository operate on it natively --
no `\wsl$` bridge, no `wsl.exe -e` prefix on every command, no second filesystem
to keep in sync. No elevation, no reboot, no distro to provision. File watching is
native NTFS rather than the `/mnt/c` path the plan warns is slow.

**Harder.** Shell scripts and Makefile recipes must stay Windows-safe: paths with
spaces need quoting, `cygpath` is needed wherever a Windows path meets a POSIX
one, and line endings need `core.autocrlf false` (set in F1). Any tooling that
assumes a Linux host -- future helper scripts, some Helm plugins -- may need a
shim. Anything genuinely requiring a Linux userspace has to run inside a
container rather than on the host.

**Reversal cost.** Roughly a day, and rising with each phase, which is why this is
recorded rather than left implicit.

## Alternatives rejected

**WSL2 with the repository on ext4 inside the distro.** The highest-fidelity
option: kind, Helm, and make behave exactly as their documentation assumes, and
the host filesystem matches the deployment target. Rejected because every command
in an agent-assisted session would have to cross the `wsl.exe` boundary, and every
file edit would cross the `\wsl$` bridge -- slower and flakier, on the operation
performed most often across a seven-week build. The fidelity gain is real but it
buys correctness for the *tooling*, and the tooling is not what is being
evaluated; the cluster is, and kind gives that either way.

**WSL2 with the repository on `/mnt/c`.** Looked like the compromise: files stay
visible to Windows tools, commands run in Linux. Rejected because it collects both
costs -- the grand plan explicitly warns that `/mnt/c` file-watching is slow, and
you still get Windows-to-POSIX path translation problems, now in both directions.

**Change the global `JAVA_HOME` to JDK 21.** One line, and it would make Maven
work everywhere. Rejected as out of scope: something deliberately set that user
variable to `jdk-17`, and silently repointing a machine-wide toolchain to fix one
project is the kind of change that breaks an unrelated build weeks later with no
trail back to this decision.
