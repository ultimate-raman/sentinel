#!/usr/bin/env bash
# Sentinel dev environment — Git Bash on Windows (see docs/decisions/ADR-002.md).
#
# Source this, do not execute it:   source scripts/env.sh
#
# Two jobs:
#   1. Put the winget-installed toolchain on PATH. winget writes these into the
#      persisted user PATH, but any shell started before the install inherits a
#      stale environment — including the shell Claude Code runs tools in.
#   2. Pin JAVA_HOME to JDK 21 for this project only. The machine-level JAVA_HOME
#      is JDK 21, but a user-level JAVA_HOME points at jdk-17 and wins. Rather
#      than change a global that other projects may depend on, Sentinel pins its
#      own. Quarkus 3.x and the virtual-thread experiments both require 21.

# cygpath is required: $LOCALAPPDATA is a Windows path, and a raw "C:\..."
# entry in PATH splits on its own drive-letter colon.
_winget_pkgs="$(cygpath -u "$LOCALAPPDATA")/Microsoft/WinGet/Packages"

_sentinel_prepend() {
  [ -d "$1" ] || return 0
  case ":$PATH:" in
    *":$1:"*) ;;
    *) PATH="$1:$PATH" ;;
  esac
}

_sentinel_prepend "$_winget_pkgs/astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe"
_sentinel_prepend "$_winget_pkgs/Kubernetes.kind_Microsoft.Winget.Source_8wekyb3d8bbwe"
_sentinel_prepend "$_winget_pkgs/Helm.Helm_Microsoft.Winget.Source_8wekyb3d8bbwe/windows-amd64"
_sentinel_prepend "/c/Program Files/k6"
_sentinel_prepend "/c/Program Files (x86)/GnuWin32/bin"
_sentinel_prepend "$_winget_pkgs/ezwinports.make_Microsoft.Winget.Source_8wekyb3d8bbwe/bin"

export JAVA_HOME="/c/Program Files/Eclipse Adoptium/jdk-21.0.12.101-hotspot"
_sentinel_prepend "$JAVA_HOME/bin"

export PATH
unset -f _sentinel_prepend
unset _winget_pkgs
