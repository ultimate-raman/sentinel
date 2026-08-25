"""`make check-keys` -- report credential presence without printing values.

Sentinel needs exactly two credentials (ADR-007): Gemini for the whole main
path, Groq for the judge. Either one missing blocks everything, so this command
fails on either.

There is no `--final` mode any more. The scored run uses these same two APIs
with billing enabled, and a key does not reveal whether its account is on a paid
tier -- so a "can I run the final suite?" check could only return a guess
dressed up as a fact. Keys left over from before ADR-007 are listed as unused
rather than ignored, because a credential the user believes is doing something
and is not is worth one line of output.

    make check-keys
"""

from __future__ import annotations

import sys

from sentinel.common.config import (
    OPTIONAL_PROVIDERS,
    REQUIRED_PROVIDERS,
    UNUSED_PROVIDERS,
    get_settings,
)

_GREEN = "\033[32m"
_RED = "\033[31m"
_DIM = "\033[2m"
_BOLD = "\033[1m"
_RESET = "\033[0m"

_NOTES = {
    "gemini": "aistudio.google.com — free tier; same API when billed",
    "groq": "console.groq.com — free tier; same API when billed",
    "cerebras": "unused since ADR-007",
    "openai": "unused since ADR-007",
    "anthropic": "unused since ADR-007",
    "wandb": "not needed before Phase 6",
    "huggingface": "not needed before Phase 6",
}


def _row(provider: str, present: bool, *, required: bool) -> None:
    if present:
        mark = f"{_GREEN}set{_RESET}"
    elif required:
        mark = f"{_RED}MISSING{_RESET}"
    else:
        mark = f"{_DIM}unset{_RESET}"
    print(f"  {provider:<12} {mark:<20} {_DIM}{_NOTES[provider]}{_RESET}")


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    status = settings.provider_status()

    print(f"{_BOLD}Required{_RESET} — Gemini runs the main path, Groq judges (§8.4)")
    for p in REQUIRED_PROVIDERS:
        _row(p, status[p], required=True)

    print(f"\n{_BOLD}Not used{_RESET} — present keys are ignored")
    for p in UNUSED_PROVIDERS:
        _row(p, status[p], required=False)

    print(f"\n{_BOLD}Phase 6{_RESET} — optional")
    for p in OPTIONAL_PROVIDERS:
        _row(p, status[p], required=False)

    missing = settings.missing_required()

    print()
    if missing:
        print(
            f"{_RED}Blocked:{_RESET} {', '.join(missing)} unset "
            f"(both of {', '.join(REQUIRED_PROVIDERS)} are required)."
        )
        print("Copy .env.example to .env and fill it in. .env is gitignored.")
        return 1

    print(f"{_GREEN}Ready.{_RESET} run_tier={settings.run_tier}")
    if settings.run_tier == "dev":
        print(
            f"{_DIM}Free tier unless billing is enabled on the accounts themselves — "
            f"which this cannot see. Set SENTINEL_RUN_TIER=final for a scored run.{_RESET}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
