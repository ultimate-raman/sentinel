"""`make check-keys` -- report credential presence without printing values.

Sentinel runs in two tiers (ADR-006). This command reflects that: it fails only
on a missing **free-tier** credential, because those are what gate day-to-day
development. The paid frontier pair is reported as informational until you ask
for it with `--final`, which is what the final scored suite runs.

    make check-keys          # can I develop?
    make check-keys FINAL=1  # can I run the final scored suite?
"""

from __future__ import annotations

import sys

from sentinel.common.config import (
    DEV_PROVIDERS,
    EXTRA_PROVIDERS,
    OPTIONAL_PROVIDERS,
    get_settings,
)

_GREEN = "\033[32m"
_RED = "\033[31m"
_YELLOW = "\033[33m"
_DIM = "\033[2m"
_BOLD = "\033[1m"
_RESET = "\033[0m"


def _row(provider: str, present: bool, note: str, *, required: bool) -> None:
    if present:
        mark = f"{_GREEN}set{_RESET}"
    elif required:
        mark = f"{_RED}MISSING{_RESET}"
    else:
        mark = f"{_DIM}unset{_RESET}"
    print(f"  {provider:<12} {mark:<20} {_DIM}{note}{_RESET}")


def main(argv: list[str] | None = None) -> int:
    want_final = "--final" in (argv if argv is not None else sys.argv[1:])
    settings = get_settings()
    status = settings.provider_status()

    print(f"{_BOLD}Free tier{_RESET} — required for development")
    _row("groq", status["groq"], "console.groq.com — no card", required=True)
    _row("gemini", status["gemini"], "aistudio.google.com — no card", required=True)

    print(f"\n{_BOLD}Free extras{_RESET} — optional headroom")
    for p in EXTRA_PROVIDERS:
        _row(p, status[p], "cloud.cerebras.ai — no card", required=False)

    print(f"\n{_BOLD}Paid frontier{_RESET} — final scored run only")
    _row("openai", status["openai"], "platform.openai.com", required=want_final)
    _row("anthropic", status["anthropic"], "console.anthropic.com", required=want_final)

    print(f"\n{_BOLD}Phase 6{_RESET} — optional")
    for p in OPTIONAL_PROVIDERS:
        _row(p, status[p], "not needed before Phase 6", required=False)

    missing_dev = settings.missing_dev()
    missing_final = settings.missing_final()

    print()
    if missing_dev:
        print(
            f"{_RED}Cannot develop:{_RESET} {', '.join(missing_dev)} unset "
            f"({len(DEV_PROVIDERS)} free providers are required)."
        )
        print("Copy .env.example to .env and fill it in. .env is gitignored.")
        return 1

    print(f"{_GREEN}Development ready.{_RESET} run_tier={settings.run_tier}")

    if want_final and missing_final:
        print(f"{_RED}Cannot run the final scored suite:{_RESET} {', '.join(missing_final)} unset.")
        return 1
    if missing_final:
        print(
            f"{_YELLOW}Final scored run not yet possible{_RESET} "
            f"({', '.join(missing_final)} unset) — expected during development."
        )
    else:
        print(f"{_GREEN}Final scored run available.{_RESET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
