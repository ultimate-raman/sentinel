"""Smoke test: proves the toolchain, not the project.

Kept permanently. When `uv run pytest` fails on a clean clone, this is the test
that says whether the problem is the environment or the code.
"""

import sys


def test_python_is_312() -> None:
    assert sys.version_info[:2] == (3, 12)
