"""`make check-keys` -- report credential presence without printing values.

Prints a table of provider -> set/missing. Exits non-zero if any *required*
provider is unset, so it can gate a Makefile target.
"""

from __future__ import annotations

import sys

from sentinel.common.config import OPTIONAL_PROVIDERS, REQUIRED_PROVIDERS, get_settings

_GREEN = "\033[32m"
_RED = "\033[31m"
_DIM = "\033[2m"
_RESET = "\033[0m"


def main() -> int:
    settings = get_settings()
    status = settings.provider_status()

    print("Provider credentials")
    for provider in REQUIRED_PROVIDERS:
        mark = f"{_GREEN}set{_RESET}" if status[provider] else f"{_RED}MISSING{_RESET}"
        print(f"  {provider:<14} {mark:<20} required")
    for provider in OPTIONAL_PROVIDERS:
        mark = f"{_GREEN}set{_RESET}" if status[provider] else f"{_DIM}unset{_RESET}"
        print(f"  {provider:<14} {mark:<20} {_DIM}optional (Phase 6){_RESET}")

    missing = settings.missing_required()
    if missing:
        print(f"\n{_RED}{len(missing)} required provider(s) unset:{_RESET} {', '.join(missing)}")
        print("Copy .env.example to .env and fill it in. .env is gitignored.")
        return 1

    print(f"\n{_GREEN}All required providers configured.{_RESET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
