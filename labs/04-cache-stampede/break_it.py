#!/usr/bin/env python3
"""Break the catalog the way Lab 04 describes: the stampede
lock is gone, so every reader goes straight to the database.

Run from the repo root:

    python labs/04-cache-stampede/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-lock",
        "shelflife/reads.py",
        '    acquired = cache.set(lock, b"1", nx=True, ex=config.LOCK_TTL_SECONDS)',
        '    acquired = True  # no lock: every reader goes straight to the database',
    ),
]


def apply(direction: str, root: Path, names: list[str] | None = None) -> None:
    apply_replacements(root, REPLACEMENTS, direction, names)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=repo_root())
    parser.add_argument("--names", nargs="*", default=None)
    args = parser.parse_args()
    apply("break", args.root, args.names)


if __name__ == "__main__":
    main()
